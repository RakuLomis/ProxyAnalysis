"""Certify pilot, reusable train90 coordinates and new production source."""
from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,INHERIT,POLICY,read_ref


def initialize(clock):
    clock.guard();closed=read_ref(INHERIT)
    c.require(closed['passed'] and closed['status']=='pilot_complete_awaiting_formal_budget'
        and closed['activity_seconds']==POLICY['inherited_activity_seconds'] and not closed['production_started'], 'exact completed pilot inheritance')
    read_ref(closed['audit']);read_ref(closed['independent_control'])
    for key in ('report','report_builder','control_source'):
        ref=closed[key];c.require(c.file_hash(ROOT/ref['path'],clock.guard)==ref['sha256'],'unchanged closed pilot source/report')
    pilot=read_ref(closed['pilot']);oldp0=read_ref(pilot['p0'])
    c.require(pilot['passed'] and pilot['physical_disposable_A_updates']==9 and pilot['physical_disposable_B_updates']==12
        and pilot['test_numeric_reads']==0 and not pilot['production_started'],'complete qualified engineering, not production weights')
    for ref in (*pilot['real'].values(),pilot['timing']):c.require(read_ref(ref)['passed'],'all fixed pilot gates passed')
    coordinates=read_ref(pilot['coordinates']);role=read_ref(oldp0['files']['role'])
    codec,scale,bn=(read_ref(coordinates['files'][key]) for key in ('codec','stat_scale','statistics'))
    ids=sorted(role['expected_train_ids'])
    c.require(coordinates['passed'] and codec['train_post_ids']==scale['train_post_ids']==bn['train_post_ids']==ids
        and len(ids)==90 and bn['inner_repeat'] is None and bn['codec_sha256']==c.digest(codec)
        and coordinates['test_numeric_reads']==coordinates['pre_coordinate_fit_reads']==0,'reuse exact post-only final90 coordinates')
    oldsource=read_ref(oldp0['files']['source_manifest']);paths=set()
    for row in oldsource['files']:
        for key in ('live','archived'):
            ref=row[key];c.require(c.file_hash(ROOT/ref['path'],clock.guard)==ref['sha256'],'all prior source bytes preserved')
        paths.add(ROOT/row['live']['path'])
    paths.add(ROOT/closed['control_source']['path']);paths.update(Path(__file__).parent.glob('*.py'))
    files=[]
    for path in sorted(paths):
        clock.guard();live=c.desc(path);target=OUT/'p0/source-snapshot'/live['path']
        c.fs(target.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(target).open('xb') as stream:stream.write(c.fs(path).read_bytes())
        archive=c.desc(target);c.require(live['sha256']==archive['sha256'],'exact full source snapshot')
        files.append(dict(live=live,archived=archive))
    semantic=dict(files=[v['live'] for v in files],upstream_revision=c.REVISION,
        training_role='outer-final90',pooling_policy=POLICY['pooling_policy'],program='A100+JS-B300+JP-B300')
    source=c.put(OUT/'p0/source-manifest.json',dict(passed=True,files=files,semantic=semantic,
        source_sha256=c.digest(semantic),frozen_before_training=True))
    resources=c.desc(OUT/'control/resource-contract.json');c.require(read_ref(resources)==POLICY,'approved 3h/2.4h full budget')
    contract=c.put(OUT/'contract.json',dict(schema='PTT-Q4-F1-O1-full-contract-v1',resources=resources,
        prior=INHERIT,source_manifest=source,role=oldp0['files']['role'],coordinates=pilot['coordinates'],
        references=oldp0['files']['references'],inventory=oldp0['files']['inventory'],
        plan=c.desc(ROOT/'plan/ProxyTracer-PTT-Q4-F1-O1-fixed-fusion-outer-validation-plan-20261116.md'),
        recovery=c.desc(ROOT/'plan/ProxyTracer-PTT-Q4-F1-O1-full-recovery-contract-20261116.md'),
        production_A_assets=1,production_B_models=2,production_A_updates=100,production_B_updates=600,
        all_models_before_test=True,all_predictions_before_scoring=True,test_pre_allowed=False,
        original_stop=oldp0['files']['original_stop']))
    from .scheduler import synthetic_replay
    synthetic=c.put(OUT/'synthetic/control.json',synthetic_replay())
    clock.event('O1_full_P0_complete',metadata_only=True,coordinates_reused=True,production_weights_reused=0,test_numeric_reads=0)
    clock.seal_events()
    return c.put(OUT/'p0/complete.json',dict(passed=True,metadata_only=True,activity_seconds=clock.activity(),
        files=dict(source_manifest=source,resources=resources,contract=contract,synthetic=synthetic,
            inventory=oldp0['files']['inventory'],role=oldp0['files']['role'],coordinates=pilot['coordinates'],
            references=oldp0['files']['references'],caches=oldp0['files']['caches'],original_stop=oldp0['files']['original_stop'])))
