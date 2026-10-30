"""Uniform, live-deadline adapter around the unchanged historical probe."""
import argparse
import json
from pathlib import Path
import sys
import time
import contracts as c

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--output',required=True)
    p.add_argument('--run-id',required=True);p.add_argument('--worker-id',required=True)
    p.add_argument('--registration',required=True);a=p.parse_args()
    reg=json.loads(Path(a.registration).read_text(encoding='utf-8-sig'));budget=c.Budget(reg)
    stage=budget.stage(5.)
    # Directory precondition is fulfilled by parent AND checked by this adapter.
    output=c.ensure_empty_directory(Path(a.root),Path(a.output))
    import legacy_probe
    raw=legacy_probe.run_probe(Path(a.root),output,stage.guard)
    value=c.normalize_probe_result(raw)
    value.update(version='startup-uniform-probe-v1',run_id=a.run_id,worker_id=a.worker_id,
        errors=[] if value['passed'] else [value.get('error',value.get('records',[]))],
        synthetic_only=True,actual_metadata_capability_probe=True,stage_elapsed_seconds=stage.elapsed())
    c.write_new(output/'result.json',value)
    print(json.dumps(value,ensure_ascii=True),flush=True)
    return 0 if value['passed'] else 2
if __name__=='__main__':sys.exit(main())

