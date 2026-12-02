"""Stdlib metadata-only bootstrap; numerical traffic/model reading is separate."""
from pathlib import Path
import hashlib,json,os

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/proxytracer-ptt-full/q3/run-01'


def ref(path):
    path=Path(path)
    return dict(path=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def checked(value):
    path=ROOT/value['path'];assert path.resolve().is_relative_to(ROOT.resolve()) and ref(path)==value
    return json.loads(path.read_text(encoding='utf-8-sig'))
def put(path,value):
    path=Path(path);assert path.is_relative_to(OUT);path.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    assert path.read_bytes()==raw
    return ref(path)


def initialize():
    q1_ref=dict(path='outputs/proxytracer-ptt-full/q1/run-01/closeout/complete.json',
        sha256='4a75efb530e634c7a9b3d1dced15b31744c8d8a531a7472f85f22693cec08ded')
    q2_ref=dict(path='outputs/proxytracer-ptt-full/q2/run-01/closeout/complete.json',
        sha256='b8e308f202e8fece2a60731cf897a8da7fceefbd0ce3339cdd58ef548fbcef3c')
    old={}
    for name,source in [('Q1',q1_ref),('Q2',q2_ref)]:
        value=checked(source);assert value['passed'] and value['status']=='complete'
        modules={key:cell['complete'] for key,cell in value['modules'].items()}
        for member in modules.values():checked(member)
        old[name]=dict(closeout=source,modules=modules)
    old_ref=put(OUT/'p0/old-results.json',old)
    q2p0_ref=dict(path='outputs/proxytracer-ptt-full/q2/run-01/p0/complete.json',
        sha256='0101d1bb2075de4a594a31ff14f090da1c540f39cfc5779700cb5cad1d3916db')
    q2p0=checked(q2p0_ref);book=checked(q2p0['files']['inventory'])
    assert len(book['visits'])==480 and len(book['scopes'])==40
    byid={r['session_id']:r for r in book['visits']}
    for scope_id in ['S1-DOM-vless-1','S1-URL-vless-1']:
        scope=next(s for s in book['scopes'] if s['id']==scope_id)
        assert len(scope['train'])==90 and len(scope['test'])==30 and not set(scope['train'])&set(scope['test'])
        assert {byid[s]['repetition'] for s in scope['train']}=={2,3,4}
        assert {byid[s]['repetition'] for s in scope['test']}=={1}
    inventory=put(OUT/'p0/inventory.json',book)
    baseline=put(OUT/'p0/baseline-source.json',checked(q2p0['files']['baseline']))
    resource=put(OUT/'control/resource-contract.json',dict(schema='PTT-Q3-resources-v1',
        authorization='User approved Q3 plan implementation on 2026-11-14',
        new_activity_start='2026-11-14T15:57:00+08:00',hard_seconds=21600,reserve_seconds=900,
        forecast_warning_seconds=17280,inherited_activity_seconds=21694,engineering_hard_seconds=3600,
        DOM_hard_seconds=21600,URL_hard_seconds=21600,diagnostic_hard_seconds=1800,
        prior_closeout=q2_ref,old_unused_seconds_reopened=False))
    contract=put(OUT/'contract.json',dict(experiment='PTT-Q3',
        plan=ref(ROOT/'plan/ProxyTracer-PTT-Q3-visit-readout-foundation-plan-20261114.md'),
        scopes=['S1-DOM-vless-1','S1-URL-vless-1'],modules=['DOM','URL'],
        methods={'SV':dict(arm='Full-SUP',epochs=[40,100,200],A=False),
                 'PV':dict(arm='Full-P',epochs=[20,50,100],A='authenticated Q2 A100 initialization')},
        original_cells={'SL':'Q1','PL':'Q2'},recipes=['U1-rate','Conservative-rate'],
        inner_repeats=[2,3,4],selection_seed=20261112,final_seed=20261113,
        new_B_fits=28,maximum_new_B_updates=9000,maximum_supplement_A_updates=100,
        input_contract_unchanged=True,readout='aggregator(pool_packet_representations)',
        output_schema='PTT-Q3-visit-head',B_pre_reads_allowed=False,test_pre_allowed=False,
        optional_A_pre='only explicit InitializationReader for final U1 missing A100',
        tests_before_all_task_models_sealed=False,labels_before_all_task_predictions_sealed=False,
        resources=resource,old_results=old_ref,baseline=baseline))
    return put(OUT/'p0/bootstrap-complete.json',dict(passed=True,metadata_only=True,
        files=dict(inventory=inventory,baseline=baseline,old_results=old_ref,resources=resource,contract=contract),
        numerical_reads=0,model_updates=0))


if __name__=='__main__':print(initialize())
