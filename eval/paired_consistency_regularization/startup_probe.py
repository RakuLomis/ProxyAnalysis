"""Tiny subprocess lifecycle probe; synthetic metadata only."""
from common import *

def main():
    mode=sys.argv[1]
    require(mode in {'success','failure','budget'},'Probe mode')
    path=OUT/'pilot/startup'/mode/'receipt.json'
    start=time.perf_counter(); status='complete' if mode=='success' else 'stopped'
    try:
        if mode=='failure': raise RuntimeError('synthetic expected exception')
        if mode=='budget': raise TimeoutError('synthetic expected budget exit')
    except (RuntimeError,TimeoutError) as exc:
        write(path,dict(mode=mode,status=status,error=str(exc),seconds=time.perf_counter()-start,
              reads=[],synthetic=True,closed=True))
        require(read(path)['closed'],'Probe readback')
        return 2 if mode=='failure' else 3
    write(path,dict(mode=mode,status=status,seconds=time.perf_counter()-start,reads=[],synthetic=True,closed=True))
    require(read(path)['closed'],'Probe readback')
    return 0

if __name__=='__main__': sys.exit(main())
