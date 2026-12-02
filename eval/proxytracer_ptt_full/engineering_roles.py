"""Four exact training roles, one-step CUDA handoffs; never scientific fits."""
from pathlib import Path
import gc
import sys
import time
import subprocess
import threading
from datetime import datetime

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from . import common as c


def expectation(reader, recipe, seed, clock):
    """Assemble requested execution identity independently, before fitting."""
    import pandas,pyarrow,torch
    from . import contract,graphs
    from .pipeline import SSL_ARMS
    codec=reader.prepare_raw(reader.arm in c.PAIRED)
    paths=sorted(Path(__file__).parent.glob('*.py'))
    paths += [c.UPSTREAM/name for name in ('models/FieldEmbedding.py','models/ProtocolTreeGAttention_le.py',
                 'models/SparseProtocolTreeGAttention.py','utils/pyg_batch_utils.py')]
    semantic=dict(upstream_revision=c.REVISION,files=[c.desc(p) for p in paths],
                  runtime=dict(torch=torch.__version__,cuda=torch.version.cuda,pandas=pandas.__version__,pyarrow=pyarrow.__version__))
    raw={}
    for row in reader.train:
        for side in (('post','pre') if reader.arm in c.PAIRED else ('post',)):
            clock.guard();sid=row['session_id'];path=c.OUT/'cache'/sid/side/'complete.json'
            ref=c.desc(path);value=c.read(path,ref['sha256'])
            for kind,member in (('complete',ref),('summary',value['files']['summary']),('selected',value['files']['selected'])):
                raw[f'{sid}.{side}.{kind}']=member
    graph={name:{key:val.tolist() if torch.is_tensor(val) else val for key,val in info.items()}
           for name,info in graphs.build_graphs().items()}
    return dict(scope_id=reader.scope['id'],inner_repeat=reader.inner_repeat,arm=reader.arm,
        train_ids=[r['session_id'] for r in reader.train],recipe=recipe,seed=seed,
        phase_a_epochs=1 if reader.arm in SSL_ARMS else 0,phase_b_epochs=[1],step_limits={'A':1,'B':1},
        engineering_override=True,microbatch=2048,execution='two_pass',schema_sha256=c.digest(contract.definition()),
        source_sha256=c.digest(semantic),raw_cache_refs=raw,codec_sha256=c.digest(codec),graph_sha256=c.digest(graph))


def main():
    clock=c.Clock();clock.guard()
    torch,runtime=c.numeric_runtime()
    from .visit_data import Reader
    from .pipeline import RECIPES
    from .fit import fit_pipeline
    from .endpoint import verify_endpoint
    book=c.read(c.OUT/'p0/inventory.json')
    recipe=RECIPES[0]
    results=[];samples=[];halt=threading.Event()
    def monitor():
        while not halt.is_set():
            try:
                result=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw',
                    '--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=3)
                samples.append(dict(time=time.time(),values=result.stdout.strip(),returncode=result.returncode))
            except Exception as error:samples.append(dict(time=time.time(),error=str(error)))
            halt.wait(1)
    observer=threading.Thread(target=monitor,daemon=True);observer.start()
    try:
        for mode,protocol in (('S1','shadowsocks'),('S2','pooled')):
            for task in ('DOM','URL'):
                scope=f'{mode}-{task}-{protocol}-1'
                for arm in c.ARMS:
                    clock.guard();home=c.OUT/'engineering/real-roles'/scope/arm
                    c.require(not c.fs(home).exists(),'unknown engineering folder requires explicit recovery')
                    reader=Reader(book,scope,2,arm,clock)
                    expected=expectation(reader,recipe,20261112,clock)
                    request=c.put(c.OUT/'engineering/requests'/scope/(arm+'.json'),dict(expected=expected,locked_before_fit=True))
                    result=fit_pipeline(reader,recipe,20261112,phase_a_epochs=1,phase_b_epochs=(1,),
                        engineering_override=True,step_limits={'A':1,'B':1},microbatch=2048,home=home)
                    checked=verify_endpoint(result['complete_ref'],expected,purpose='engineering',
                        closeout_ref=result['closeout_ref'],guard=clock.guard)
                    c.require(checked['passed'] and checked['closeout_authenticated'],'independent endpoint handoff')
                    receipt=c.put(c.OUT/'engineering/receipts'/scope/(arm+'.json'),
                                  dict(request=request,verification=checked,complete=result['complete_ref'],closeout=result['closeout_ref']))
                    results.append(dict(scope=scope,arm=arm,complete=result['complete_ref'],closeout=result['closeout_ref'],
                                       request=request,receipt=receipt,timings=result['timings'],seconds=result['seconds'],stages=result['stages']))
                    c.put(c.OUT/'engineering/roles-checkpoint.json',dict(passed=True,results=results,expected=24),replace=True)
                    clock.seal_events();print(scope,arm,'accepted',round(result['seconds'],2),flush=True)
                    del reader,result;gc.collect();torch.cuda.empty_cache()
        c.put(c.OUT/'engineering/roles-complete.json',dict(passed=True,pipelines=24,results=results,runtime=runtime,
            production_complete=False,outer_test_reads=0,validation_reads=0,activity_seconds=clock.activity()))
    except BaseException as error:
        clock.closing=True
        c.put(c.OUT/'stops'/('engineering-roles-'+datetime.now().strftime('%Y%m%dT%H%M%S')+'.json'),
              dict(reason=str(error),accepted=len(results),activity_seconds=clock.activity(),full_experiment_started=False))
        raise
    finally:
        halt.set();observer.join(5);clock.closing=True;clock.seal_events()
        c.put(c.OUT/'engineering/gpu-roles-samples.json',dict(samples=samples,activity_seconds=clock.activity()))


if __name__=='__main__':main()
