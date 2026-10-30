"""Independent fresh-process readback; source and exact output seal frozen."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from path_authority import Authority
from runtime import ROOT,OUT,guard,require,write,accounting

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--seal-sha',required=True)
    args=parser.parse_args();auth=Authority(ROOT,lambda:guard(closeout=True))
    raw=auth.read(OUT/'seal.json')
    require(hashlib.sha256(raw).hexdigest()==args.seal_sha,'Own output seal changed')
    seal=json.loads(raw);results=[]
    for name,expected in seal['files'].items():
        raw=auth.read(ROOT/name)
        require(hashlib.sha256(raw).hexdigest()==expected,'Independent sealed-file mismatch: '+name)
        results.append(dict(path=name,sha256=expected,bytes=len(raw)))
    def read(name):return json.loads(auth.read(OUT/name))
    done=read('completion.json');summary=read('metadata/summary.json') if done['passed'] else None
    if done['passed']:
        require(summary['candidates']==1550 and summary['complete_units']==62 and
                summary['original_selections_replayed']==7,'Independent coverage mismatch')
        require(summary['payloads_deserialized']==0 and summary['new_training_calls']==0 and
                done['scientific_full_coverage_passed'] is False and done['full_restart'] is False,
                'Independent completion scope mismatch')
    result=dict(passed=True,worker_passed=done['passed'],seal_sha256=args.seal_sha,
        verified_files=len(results),records=results,all_handles_closed=auth.closed_handles==auth.open_count,
        fresh_process=True,native_imports=0,model_or_kernel_loaded=0,full_restart=False)
    require(result['all_handles_closed'],'Independent handles leaked')
    write('independent/verification.json',result)
    write('independent/budget-accounting.json',accounting(tail=45))
    print(json.dumps(dict(passed=True,worker_passed=done['passed'],files=len(results))))
    return 0

if __name__=='__main__':sys.exit(main())
