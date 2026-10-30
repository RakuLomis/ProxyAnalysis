"""Read-only provenance and frozen-prediction equality checks for the summary.

No models, raw traffic, H features/pre, target-U training values, training,
inference, scoring or bootstrap are consumed or executed.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
from pathlib import Path

STAGES={
    'OSC1':'origin-scatter-calibration-osc1',
    'SPB1':'same-parent-bridge-spb1',
    'MPB1':'mean-aligned-mixture-mpb1',
    'MPB1-H1':'mean-aligned-mixture-mpb1-h1',
}

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))

def run(root,output,compare_predictions=False):
    root=Path(root).resolve();output=Path(output).resolve()
    assert output.is_relative_to(root),'owned summary output'
    result=dict(passed=True,stages={},source_files={},new_training=False,new_inference=False,
        new_scoring=False,new_bootstrap=False,raw_H_reads=0,H_pre_reads=0,target_U_training_numeric_reads=0)
    for stage,folder in STAGES.items():
        base=root/'outputs'/folder/'run-01/full';parent_path=base/'complete.json';parent=read(parent_path)
        assert parent['passed'] is True and parent.get('status','complete')=='complete'
        result['source_files'][parent_path.relative_to(root).as_posix()]=digest(parent_path)
        stat_path=base/'statistics/complete.json';stat_key=stat_path.relative_to(root).as_posix()
        assert stat_key in parent['files'] and digest(stat_path)==parent['files'][stat_key]
        stats=read(stat_path);assert stats['passed']
        result['source_files'][stat_key]=digest(stat_path)
        item=dict(parent_complete_sha256=digest(parent_path),canonical_activity_seconds=parent.get('activity_seconds'),tables={})
        for name in ('overall-metrics.csv','primary-family.csv','mechanism-family.csv','C-cost.csv',
                     'error-flip-summary.csv','deployment-metrics.csv','business-metrics.csv'):
            path=base/'statistics'/name;key=path.relative_to(root).as_posix()
            if key not in stats['files']:continue
            assert digest(path)==stats['files'][key],('changed derived table',key)
            result['source_files'][key]=digest(path)
            with path.open(encoding='utf-8-sig',newline='') as stream:
                rows=list(csv.DictReader(stream))
            if name in ('overall-metrics.csv','primary-family.csv','mechanism-family.csv','C-cost.csv'):
                item['tables'][name]=rows
            else:item['tables'][name]=dict(rows=len(rows),sha256=digest(path))
        result['stages'][stage]=item
    if compare_predictions:
        # Only our own already sealed classifier outputs, not any H input.
        import pandas as pd
        base=root/'outputs/mean-aligned-mixture-mpb1-h1/run-01/full'
        marker=base/'predictions-complete.json';parent=read(base/'complete.json')
        key=marker.relative_to(root).as_posix();assert digest(marker)==parent['files'][key]
        receipt=read(marker);assert receipt['passed'] and receipt['rows']==10080 and receipt['labels_read'] is False
        result['source_files'][key]=digest(marker)
        parts=[]
        for key in receipt['prediction_files']:
            path=root/key;assert digest(path)==receipt['files'][key]
            result['source_files'][key]=digest(path)
            parts.append(pd.read_parquet(path,columns=['role_id','arm','visit_id','prediction']))
        frame=pd.concat(parts,ignore_index=True);assert len(frame)==10080
        comparisons=[]
        for a,b in [('S-4','S-legacy'),('L-P-4','L-P-legacy')]:
            left=frame[frame.arm.eq(a)].set_index(['role_id','visit_id']).prediction.sort_index()
            right=frame[frame.arm.eq(b)].set_index(['role_id','visit_id']).prediction.sort_index()
            assert left.index.equals(right.index) and len(left)==1440
            comparisons.append(dict(candidate=a,reference=b,paired_role_visits=1440,
                changed_predictions=int(left.ne(right).sum()),scope='saved prediction equality only'))
        result['H1_matched_controls_prediction_equality']=comparisons
        result['frozen_prediction_output_projection']=['role_id','arm','visit_id','prediction']
    output.parent.mkdir(parents=True,exist_ok=True)
    assert not output.exists(),'do not overwrite an existing summary evidence file'
    output.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,output=str(output),verified_derived_files=len(result['source_files']),
        prediction_equality=result.get('H1_matched_controls_prediction_equality')),ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',required=True);parser.add_argument('--output',required=True)
    parser.add_argument('--check-h1-prediction-aliases',action='store_true');args=parser.parse_args()
    run(args.root,args.output,args.check_h1_prediction_aliases)
