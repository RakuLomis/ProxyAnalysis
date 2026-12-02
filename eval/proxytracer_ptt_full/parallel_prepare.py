"""Finite CPU parsing of exact fitting members; independent captures only."""
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
import argparse
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from . import common as c

_book=None
_cap=None


def initialize(book,cap):
    global _book,_cap
    _book,_cap=book,cap


def one(task):
    row,side,scope,inner,split=task
    from .cache import extract_authorized
    clock=c.Clock();clock.events=[]
    try:
        _,certificate=extract_authorized(_book,row,side,_cap,clock,scope_id=scope,inner_repeat=inner,split=split)
        return dict(passed=True,certificate=certificate,events=clock.events)
    except BaseException as error:
        return dict(passed=False,session_id=row['session_id'],side=side,error=str(error),
                    traceback=traceback.format_exc(),events=clock.events)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--validation-post',action='store_true')
    args=parser.parse_args()
    c.require(1<=args.workers<=6,'bounded independent CPU workers')
    clock=c.Clock();clock.guard()
    from .visit_data import Reader
    book=c.read(c.OUT/'p0/inventory.json')
    scope='S2-DOM-pooled-1';inner=2
    reader=Reader(book,scope,inner,'Full-P',clock)
    split='validation' if args.validation_post else 'train'
    members=reader.validation if args.validation_post else reader.train
    sides=('post',) if args.validation_post else ('post','pre')
    jobs=[(row,side,scope,inner,split) for row in members for side in sides]
    started=time.perf_counter();results=[];errors=[]
    with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize,initargs=(book,reader.capability)) as executor:
        futures=[executor.submit(one,task) for task in jobs]
        for future in as_completed(futures):
            result=future.result()
            for event in result['events']:
                fields={k:v for k,v in event.items() if k not in ('sequence','operation','activity_seconds')}
                fields['worker_activity_seconds']=event['activity_seconds']
                clock.event(event['operation'],**fields)
            if result['passed']:results.append(result['certificate'])
            else:errors.append(result)
            clock.seal_events()
            clock.progress('P2-pooled-fields-parallel',completed=len(results),errors=len(errors),
                           expected=len(jobs),workers=args.workers)
            if errors:
                c.put(c.OUT/'control/stop-request.json',dict(reason='source preparation failure; preserve all qualified packages'))
                for pending in futures:pending.cancel()
                break
            clock.guard()
    if errors:
        clock.closing=True
        c.put(c.OUT/'stops/pooled-source-stop.json',dict(passed=False,errors=errors,completed=len(results),
                  activity_seconds=clock.activity(),full_experiment_started=False))
        raise RuntimeError(errors[0]['error'])
    c.require(len(results)==len(jobs),'every exact permitted side prepared')
    name='validation-post-fields-complete.json' if args.validation_post else 'pooled-fields-complete.json'
    c.put(c.OUT/'engineering'/name,dict(passed=True,scope=scope,inner_repeat=inner,split=split,
              member_ids=[r['session_id'] for r in members],sides=len(jobs),results=results,
              workers=args.workers,seconds=time.perf_counter()-started,activity_seconds=clock.activity(),
              validation_pre_reads=0,test_pre_reads=0))
    clock.seal_events()


if __name__=='__main__':main()
