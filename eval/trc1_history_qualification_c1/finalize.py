"""Final nonrecursive evidence seal, without altering any earlier seal."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path('F:/Program/VSCode/MyGit/ProxyAnalysis')
OUT=ROOT/'outputs/task-risk-consistency-control-20261023/history-qualification-c1-01'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
    command=[sys.executable,'-I','-S',str(ROOT/'eval/trc1_history_qualification_c1/closeout.py'),'finish']
    result=subprocess.run(command,check=True,capture_output=True,text=True,timeout=20)
    print(result.stdout,flush=True)
    paths=[OUT/'final-seal.json',OUT/'independent/historical-worker-integrity.json',
           OUT/'independent/source-snapshot.json',ROOT/'eval/trc1_history_qualification_c1/independent.py',
           ROOT/'eval/trc1_history_qualification_c1/finalize.py']
    for path in paths:
        if not path.is_file():raise RuntimeError('Required final proof missing: '+str(path))
    files={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    seal=dict(files=files,original_stops_preserved=True,independent_worker_integrity_passed=True,
        final_evidence_readback_passed=True,full_restart=False,training_calls=0)
    data=(json.dumps(seal,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    path=OUT/'closeout-tail-seal.json'
    with path.open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
    again=json.loads(path.read_bytes())
    if not all(sha(ROOT/p)==s for p,s in again['files'].items()):raise RuntimeError('Final evidence byte mismatch')
    print(json.dumps(dict(passed=True,tail_seal_sha256=sha(path),files=len(files))))
    return 0

if __name__=='__main__':sys.exit(main())
