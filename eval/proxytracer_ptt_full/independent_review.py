"""Read back immutable pilot packages/endpoints, without query access or fitting."""
from collections import Counter
from pathlib import Path
import ast
from . import common as c, contract


def main():
    clock=c.Clock();clock.guard()
    torch,runtime=c.numeric_runtime()
    book=c.read(c.OUT/'p0/inventory.json')
    byid={r['session_id']:r for r in book['visits']}
    summaries=[]
    for path in sorted((c.OUT/'cache').glob('*/*/complete.json')):
        clock.guard();saved=c.read(path)
        c.require(saved['passed'] and saved['compatibility']['contract']==c.digest(contract.definition()),'v2 compatible cache')
        for member in saved['files'].values():
            c.require(c.file_hash(c.ROOT/member['path'],clock.guard)==member['sha256'],'cached artifact independent hash')
        selected=c.read(c.ROOT/saved['files']['selected']['path'])
        c.require(selected['session_id']==saved['session_id'] and selected['side']==saved['side'],'one side namespace')
        c.require(byid[saved['session_id']]['repetition'] in (3,4),'only legal inner fitting visits')
        rows=selected['records']
        c.require(len(rows)==saved['selected_packets'] and len({r['ordinal'] for r in rows})==len(rows),
                  'unique sampled physical packets')
        c.require(len({r['conn_key'] for r in rows})==saved['connections'],'all connections retained')
        for row in rows:
            c.require(set(row['values'])<=set(contract.FIELDS),'no identity/raw byte input fields')
            if row['values']['ip.proto']==17:
                c.require(set(row['values'])<=set(contract.EXPERT_FIELDS['ip']),'UDP strictly IP-only')
        summary=c.read(c.ROOT/saved['files']['summary']['path'])
        c.require(summary['matched_W_ordinals']==summary['original_W_rows'],'all original W observed before sampling')
        summaries.append(saved)
    scientific_endpoints=0;engineering_endpoints=[]
    for path in sorted((c.OUT/'engineering/real-roles').glob('*/*/complete.json')):
        clock.guard();saved=c.read(path)
        c.require(saved['engineering_override'] and saved['production_complete'] is False,
                  'engineering never promoted to a scientific endpoint')
        c.require(saved['validation_reads']==saved['outer_test_reads']==saved['validation_pre_reads']==saved['outer_test_pre_reads']==0,
                  'no held-out numerical reads')
        scope=next(s for s in book['scopes'] if s['id']==saved['scope_id'])
        expected=[sid for sid in scope['train'] if byid[sid]['repetition']!=saved['inner_repeat']]
        c.require(saved['train_ids']==expected,'exact fitting members')
        for member in saved['snapshots'].values():
            c.require(c.file_hash(c.ROOT/member['path'],clock.guard)==member['sha256'],'opaque endpoint hash')
            payload=torch.load(c.fs(c.ROOT/member['path']),map_location='cpu',weights_only=True)
            c.require(payload['pure_post_inference'] and not payload['contains_pre_values']
                      and not payload['contains_transport'] and payload['engineering_override'],'post-only engineering artifact')
            c.require(payload['codec']['train_post_ids']==sorted(expected),'post-only preprocessing scope')
            c.require(not any(key.startswith(('projector.','residual.','transport.')) for key in payload['model']),
                      'training-only heads absent from inference state')
            c.require(all(torch.isfinite(value).all() for value in payload['model'].values()),'finite state tensors')
        engineering_endpoints.append(c.desc(path))
    source=[]
    for path in sorted((c.ROOT/'eval/proxytracer_ptt_full').glob('*.py')):
        ast.parse(c.fs(path).read_text(encoding='utf-8'),filename=str(path));source.append(c.desc(path))
    files=dict(code=c.put(c.OUT/'engineering/source-lock.json',dict(upstream=c.REVISION,files=source,
                    contract=c.desc(c.OUT/'p0/experiment-contract.json'))))
    result=dict(passed=True,cache_sides=len(summaries),physical_visits=len({r['session_id'] for r in summaries}),
        cached_source_bytes=sum(r['input']['bytes'] for r in summaries),
        engineering_real_endpoints=len(engineering_endpoints),scientific_endpoints=scientific_endpoints,
        raw_scope=dict(Counter(byid[r['session_id']]['protocol'] for r in summaries)),
        codec_inference_checks=True,model_tensors_audited_on_cpu=True,model_inference_on_cpu=False,
        forbidden_test_pre_reads=0,validation_pre_reads=0,heldout_predictions=0,
        references=engineering_endpoints,files=files,runtime=runtime,activity_seconds=clock.activity())
    c.put(c.OUT/'engineering/independent-readback.json',result)
    print(result['cache_sides'],result['engineering_real_endpoints'],'accepted engineering readback')


if __name__=='__main__':main()
