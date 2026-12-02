"""Q2 immutable metadata bootstrap; no tensor, pre, or prediction decoding."""
from pathlib import Path
import hashlib,json,os

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/proxytracer-ptt-full/q2/run-01'
PRIOR=ROOT/'outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1'
SCOPES=('S1-DOM-vless-1','S1-URL-vless-1')


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(4*1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def ref(path):
    return dict(path=Path(path).relative_to(ROOT).as_posix(),sha256=sha(path))


def checked(reference):
    p=ROOT/reference['path']
    assert p.resolve().is_relative_to(ROOT.resolve()) and sha(p)==reference['sha256'],reference
    return json.loads(p.read_text(encoding='utf-8-sig'))


def put(path,value):
    path=Path(path);assert path.is_relative_to(OUT)
    path.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    assert path.read_bytes()==raw
    return ref(path)


def initialize():
    close_ref=dict(path=(PRIOR/'engineering/partial-closeout-r1.json').relative_to(ROOT).as_posix(),
        sha256='882a3d1c4b55538748729ab20c63b75e9af17a99a8b1ee375f24083eb4a04031')
    prior=checked(close_ref);assert prior['activity_seconds']==6045 and not prior['full_experiment_started']
    for member in prior['files'].values():checked(member)
    assert sha(ROOT/prior['report']['path'])==prior['report']['sha256']
    inv_ref=dict(path=(PRIOR/'p0/inventory.json').relative_to(ROOT).as_posix(),
        sha256='8eb6fd1e130686298bc69b090cd4c131b1461b5b338057463af528586f541c03')
    book=checked(inv_ref)
    for member in book['certificates'].values():checked(member)
    for path,digest in book['sources'].items():assert sha(ROOT/path)==digest,path
    byid={r['session_id']:r for r in book['visits']}
    scopes=[s for s in book['scopes'] if s['id'] in SCOPES]
    assert len(scopes)==2 and len(byid)==480
    for s in scopes:
        assert len(s['train'])==90 and len(s['test'])==30 and not set(s['train'])&set(s['test'])
        assert {byid[x]['repetition'] for x in s['train']}=={2,3,4}
        assert {byid[x]['repetition'] for x in s['test']}=={1}
        assert all(byid[x]['protocol']=='vless' for x in s['train']+s['test'])
    resource=put(OUT/'control/resource-contract.json',dict(schema='PTT-Q2-resources-v1',
        authorization='User approved Q2 plan implementation, 2026-11-13',
        new_activity_start='2026-11-13T23:20:00+08:00',hard_seconds=21600,reserve_seconds=900,
        forecast_warning_seconds=17280,inherited_activity_seconds=12353,
        engineering_hard_seconds=3600,DOM_hard_seconds=21600,URL_hard_seconds=21600,
        prior_closeout=close_ref,old_unused_seconds_reopened=False))
    inventory=put(OUT/'p0/inventory.json',book)
    baseline_ref=dict(path='outputs/proxytracer-baseline/run-01/stat/full/a01/complete.json',
        sha256='3519ca41362aab107cf0f7e29d4dfd689d17e1d5c5979252aa2e86903be864ab')
    baseline=checked(baseline_ref);assert baseline['passed']
    pred_seal=checked(baseline['evaluation']['predictions'])
    assert pred_seal['models']==baseline['models'] and pred_seal['rows']==32640
    assert sha(ROOT/pred_seal['predictions']['path'])==pred_seal['predictions']['sha256']
    checked(baseline['models'])
    pilot=checked(baseline['pilot']);old_p0=checked(pilot['P0']);old_book=checked(old_p0['inventory'])
    old_scopes=old_book['scopes'] if isinstance(old_book['scopes'],dict) else {s['id']:s for s in old_book['scopes']}
    for s in scopes:
        previous=old_scopes[s['id']]
        for field in ('classes','train','test'):assert previous[field]==s[field],(s['id'],field)
    baseline_source=put(OUT/'p0/baseline-source.json',dict(passed=True,complete=baseline_ref,
        prediction_seal=baseline['evaluation']['predictions'],predictions=pred_seal['predictions'],
        models=baseline['models'],inventory=old_p0['inventory'],
        representation='STAT178',arm='Post-LR',seed=None,scopes=list(SCOPES),
        prediction_values_decoded=False,paired_scope_members_and_classes_verified=True))
    q1_ref=dict(path='outputs/proxytracer-ptt-full/q1/run-01/closeout/complete.json',sha256='4a75efb530e634c7a9b3d1dced15b31744c8d8a531a7472f85f22693cec08ded')
    q1=checked(q1_ref);assert q1['passed'] and q1['combined_activity_seconds']==12353
    q1_source=put(OUT/'p0/q1-source.json',dict(passed=True,closeout=q1_ref,modules={k:v['complete'] for k,v in q1['modules'].items()},post_only_comparator=True,values_used_for_training=False))
    contract=put(OUT/'contract.json',dict(experiment='PTT-Q2',approved_plan=ref(ROOT/'plan/ProxyTracer-PTT-Q2-paired-short-cycle-plan-20261113.md'),
        scopes=list(SCOPES),order=['DOM','URL'],arm='Full-P',selection_seed=20261112,
        final_seed=20261113,inner_repeats=[2,3,4],stage_b_epochs=[20,50,100],
        recipe_ids=['U1-rate','Conservative-rate'],models=14,maximum_updates=3800,
        stage_a=True,stage_a_epochs=100,pre_allowed=True,test_pre_allowed=False,stage_a_reuse_only_compatible=True,global_720_experiment_started=False,
        module_test_barrier=True,resources=resource,prior_closeout=close_ref,q1=q1_source,
        raw_inventory_origin=inv_ref,baseline=baseline_source,old_stops_and_audit_gaps_preserved=True))
    return put(OUT/'p0/bootstrap-complete.json',dict(passed=True,files=dict(inventory=inventory,
        resources=resource,contract=contract,baseline=baseline_source,q1=q1_source),
        metadata_only=True,model_runs=0,pre_reads=0,new_test_post_reads=0))


if __name__=='__main__':print(initialize())
