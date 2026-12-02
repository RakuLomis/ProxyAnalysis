"""Bounded engineering entry point; complete scientific experiment not authorized here."""
from pathlib import Path
import argparse
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from . import common as c, contract, inventory


def p0(clock):
    path=c.OUT/'p0/complete.json'
    if c.fs(path).exists():
        complete=c.read(path)
        for member in complete['files'].values():
            c.require(c.file_hash(c.ROOT/member['path'],clock.guard)==member['sha256'],'P0 artifact unchanged')
        c.require(complete['contract_sha256']==c.digest(contract.definition()),'same scientific contract')
        return c.read(c.ROOT/complete['files']['inventory']['path'])
    book=inventory.build(clock)
    pilot=inventory.pilot_members(book)
    files=dict(inventory=c.put(c.OUT/'p0/inventory.json',book),
               contract=c.put(c.OUT/'p0/experiment-contract.json',contract.definition()),
               pilot=c.put(c.OUT/'p0/pilot-members.json',pilot))
    source_files=[Path(__file__),Path(c.__file__),Path(contract.__file__),Path(inventory.__file__)]
    files['sources']=c.put(c.OUT/'p0/source-manifest.json',dict(upstream=c.REVISION,
                        files=[c.desc(p) for p in source_files],time_anchor=c.START))
    c.put(path,dict(passed=True,files=files,visits=480,roles=40,pilot_visits=len(pilot['visits']),
                   contract_sha256=c.digest(contract.definition()),raw_capture_reads=0,
                   test_pre_reads=0,activity_seconds=clock.activity()))
    return book


def p1(clock,book,limit=None):
    from .cache import extract_authorized
    from .schedules import ReadCapability
    pilot=c.read(c.OUT/'p0/pilot-members.json')
    scope=next(s for s in book['scopes'] if s['id']==pilot['scope_id'])
    by_id={r['session_id']:r for r in book['visits']}
    training=[sid for sid in scope['train'] if by_id[sid]['repetition']!=pilot['inner_repeat']]
    validation=[sid for sid in scope['train'] if by_id[sid]['repetition']==pilot['inner_repeat']]
    cap=ReadCapability('Full-P',tuple(training),tuple(validation),tuple(scope['test']))
    completed=[]
    for row in pilot['visits'][:limit]:
        for side in ('post','pre'):
            clock.guard(); clock.progress('P1-native-fields',session_id=row['session_id'],side=side,completed=len(completed))
            _,saved=extract_authorized(book,row,side,cap,clock)
            completed.append(saved)
            c.require(saved['passed'],'native extraction gate; inspect saved summary')
            clock.seal_events()
    if limit is None or limit>=len(pilot['visits']):
        c.put(c.OUT/'p1/complete.json',dict(passed=True,visits=len(pilot['visits']),sides=len(completed),
              results=completed,activity_seconds=clock.activity(),test_pre_reads=0,validation_pre_reads=0))
    return completed


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',choices=['p0','p1'],required=True)
    parser.add_argument('--limit',type=int)
    args=parser.parse_args(); clock=c.Clock()
    try:
        clock.guard();book=p0(clock)
        if args.stage=='p1':p1(clock,book,args.limit)
        clock.progress('engineering-'+args.stage+'-completed',full_experiment_started=False)
    except BaseException as error:
        clock.closing=True
        attempt=c.OUT/'stops'/('stop-'+__import__('datetime').datetime.now().strftime('%Y%m%dT%H%M%S')+'.json')
        c.put(attempt,dict(passed=False,stage=args.stage,error_type=type(error).__name__,error=str(error),
                          traceback=traceback.format_exc(),activity_seconds=clock.activity(),
                          old_results_unchanged=True,full_experiment_started=False))
        clock.progress('stopped',reason=str(error),stop=c.desc(attempt))
        raise
    finally:
        clock.closing=True;clock.seal_events()


if __name__=='__main__': main()
