"""Metadata-only NR1 inheritance keeper and independent source freeze.

The registered finite continuation is one original B30 prefix followed by the
same A6 retain/replay.  This bootstrap does not load a tensor, decode a traffic
vector, construct a model, change a numerical setting, or resume an optimizer.
All new files belong to NR1 even though the legacy read authority retains its
original c.OUT binding.
"""
from pathlib import Path

from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,PRIOR_OUT,OUT,INHERIT,POLICY,read_ref

COORDINATES=dict(path='outputs/proxytracer-ptt-full/q4-f1/run-01/coordinates/complete.json',
    sha256='8e1543d12c9c007ca802819583e57807eb2f71a4ab7e88f7edab03bafd317269')
SYNTHETIC=dict(path='outputs/proxytracer-ptt-full/q4-f1/run-01/engineering/run-01/synthetic/complete.json',
    sha256='b1e4faebe8837be577f6a6a274b7a76eda5e7ea0468e4849d54a684f2b1f7682')
EXECUTION=dict(path='outputs/proxytracer-ptt-full/q4-f1/run-01/closeout/execution-stopped.json',
    sha256='02c6c283ff1196db92cc7f2f86ff691348299c25cacadd51bcd65b65997a2ca4')


def _put_same(path,value):
    path=Path(path).absolute()
    c.require(path.is_relative_to(OUT),'NR1 bootstrap writes only its own new namespace')
    if c.fs(path).exists():
        c.require(c.read(path)==value,'partial/reused NR1 metadata is exactly compatible')
        return c.desc(path)
    return c.put(path,value)


def _paths(prior_manifest):
    paths={ROOT/ref['path'] for ref in prior_manifest['semantic']['files']}
    paths.update(Path(__file__).parent.glob('*.py'))
    return sorted(paths)


def freeze_sources(prior_ref,home,guard=lambda:None):
    """Copy verified prior live bytes and all stable new NR Python sources."""
    prior=read_ref(prior_ref)
    c.require(prior['passed'] and prior['frozen_before_training']
              and prior['source_sha256']==c.digest(prior['semantic']),
              'exact original executed source manifest')
    old_by_path={row['path']:row for row in prior['semantic']['files']}
    old_seen=set()
    for entry in prior['files']:
        guard();live,archive=entry['live'],entry['archived']
        c.require(live==old_by_path[live['path']] and live['path'] not in old_seen
                  and live['sha256']==archive['sha256'],'original unique live/archive source identity')
        c.require(c.file_hash(ROOT/live['path'],guard)==live['sha256']
                  and c.file_hash(ROOT/archive['path'],guard)==archive['sha256'],
                  'original executed sources and archives remain unchanged')
        old_seen.add(live['path'])
    c.require(old_seen==set(old_by_path),'complete original executed source roster')
    files=[]
    for path in _paths(prior):
        guard();live=c.desc(path)
        target=Path(home)/'source-snapshot'/live['path']
        c.require(target.absolute().is_relative_to(OUT),'NR1 source archive owns its namespace')
        c.fs(target.parent).mkdir(parents=True,exist_ok=True)
        raw=c.fs(path).read_bytes()
        if c.fs(target).exists():
            c.require(c.fs(target).read_bytes()==raw,'previous partial NR1 archive is byte-compatible')
        else:
            with c.fs(target).open('xb') as stream:stream.write(raw)
        archived=c.desc(target)
        c.require(live['sha256']==archived['sha256'],'new NR1 copy has independent exact byte hash')
        files.append(dict(live=live,archived=archived))
    semantic=dict(files=[entry['live'] for entry in files],upstream_revision=c.REVISION,
                  original_source_sha256=prior['source_sha256'])
    value=dict(passed=True,semantic=semantic,source_sha256=c.digest(semantic),files=files,
        prior_source=prior_ref,frozen_before_training=True,frozen_before_NR1_numeric=True,
        old_live_source_pairs=len(old_seen),new_namespace='NR1 only',source_settings_changed=False)
    return _put_same(Path(home)/'source-manifest.json',value)


def assert_sources(reference,guard=lambda:None):
    value=read_ref(reference)
    c.require(value['passed'] and value['source_sha256']==c.digest(value['semantic']),
              'unchanged NR1 source manifest')
    prior=read_ref(value['prior_source'])
    expected={path.relative_to(ROOT).as_posix() for path in _paths(prior)}
    c.require(expected=={entry['live']['path'] for entry in value['files']},
              'all executed NR1 files remain on the frozen roster')
    for entry in value['files']:
        for member in (entry['live'],entry['archived']):
            guard();c.require(c.file_hash(ROOT/member['path'],guard)==member['sha256'],
                              'NR1 live and archived sources remain exact')
    return True


def initialize(clock):
    clock.guard()
    c.require(c.OUT==PRIOR_OUT,'only original read-authority namespace is bound; new Clock owns NR1 writes')
    home=OUT/'p0';done=home/'complete.json'
    if c.fs(done).exists():
        existing=c.read(done)
        c.require(existing['passed'] and existing['metadata_only'],'qualified prior NR1 bootstrap')
        for member in existing['files'].values():read_ref(member)
        assert_sources(existing['files']['source_manifest'],clock.guard)
        preservation=read_ref(existing['files']['preservation'])
        for member in preservation['artifacts'].values():
            c.require(c.file_hash(ROOT/member['path'],clock.guard)==member['sha256'],
                      'preserved original artifact remains unchanged at bootstrap reuse')
        return c.desc(done)

    previous=read_ref(INHERIT)
    c.require(previous['passed'] and previous['activity_seconds']==POLICY['inherited_activity_seconds']==1824.346673
              and previous['status']=='stop_analyzed_numeric_acceptance_pending'
              and not previous['production_started'] and not previous['pilot_engineering_passed'],
              'latest closed original stop analysis is inherited without changing its decision')
    original_stop=read_ref(previous['original_stop'])
    c.require(original_stop['status']=='stopped' and original_stop['error_type']=='AssertionError'
              and not original_stop['production_started'],'original numerical stop stays stopped')
    c.require(c.file_hash(ROOT/previous['report']['path'],clock.guard)==previous['report']['sha256'],
              'original sealed report remains unchanged')
    execution=read_ref(EXECUTION)
    c.require(execution['status']=='stopped' and execution['returncode']==1
              and not execution['production_started'],'original process closeout is preserved')

    old_p0_ref=c.desc(PRIOR_OUT/'p0/complete.json');old_p0=read_ref(old_p0_ref)
    c.require(old_p0['passed'] and old_p0['metadata_only'],'original P0 remains accepted')
    for member in old_p0['files'].values():read_ref(member)
    book=read_ref(old_p0['files']['inventory']);roles=read_ref(old_p0['files']['roles'])
    c.require(len(book['visits'])==480 and set(roles['roles'])=={'2','3','4'},'unchanged fixed source inventory')
    coordinates=read_ref(COORDINATES)
    c.require(coordinates['passed'] and coordinates['new_LR_fits']==0
              and coordinates['old_predictions_not_rescored'] and coordinates['outer_test_reads']==0,
              'three previously accepted post-only scale certifications')
    for inner in (2,3,4):
        clock.guard();row=coordinates['roles'][str(inner)];scale=read_ref(row['scale'])
        c.require(row['passed'] and row['bitwise_equal'] and row['mu_max_abs']==row['scale_max_abs']==0
                  and not row['model_inference_performed'] and row['training_pre_reads']==row['heldout_reads']==0,
                  'original scale agreement remains accepted; no new vector decode')
        c.require(scale['train_post_ids']==sorted(roles['roles'][str(inner)]['expected_train_ids'])
                  and row['linear_reference']==roles['roles'][str(inner)]['linear_reference'],
                  'same exact training members and frozen LR coordinate authority')
        read_ref(row['linear_reference'])
        c.require(c.file_hash(ROOT/row['linear_model']['path'],clock.guard)==row['linear_model']['sha256'],
                  'coordinate-reference model bytes unchanged, not loaded')
    synthetic=read_ref(SYNTHETIC)
    c.require(synthetic['passed'] and synthetic['synthetic_only'] and synthetic['real_numeric_reads']==0
              and synthetic['A']['passed'] and synthetic['B']['passed'] and not synthetic['production_endpoint'],
              'completed original synthetic acceptance is preserved, not repeated')
    c.require(c.file_hash(ROOT/synthetic['checkpoint']['path'],clock.guard)==synthetic['checkpoint']['sha256'],
              'synthetic checkpoint bytes unchanged, not deserialized')
    scheduler_ref=c.desc(PRIOR_OUT/'engineering/scheduler-synthetic.json');scheduler=read_ref(scheduler_ref)
    c.require(scheduler['passed'] and scheduler['optimizer_updates']==scheduler['real_data_reads']==0,
              'original source-free scheduler acceptance remains intact')

    preserved=dict(inheritance=INHERIT,original_stop=previous['original_stop'],original_report=previous['report'],
        original_execution=EXECUTION,original_p0=old_p0_ref,coordinates=COORDINATES,
        synthetic=SYNTHETIC,scheduler_synthetic=scheduler_ref,original_sources=previous['source_manifest'])
    preservation=_put_same(home/'preservation.json',dict(passed=True,artifacts=preserved,
        original_stop_decision_unchanged=True,old_results_rewritten=False,
        coordinate_tensor_loads=0,raw_packet_reads=0,raw_STAT178_vector_decodes=0))
    resources=_put_same(OUT/'control/resource-contract.json',POLICY)
    contract=_put_same(OUT/'contract.json',dict(schema='PTT-Q4-F1-NR1-diagnostic-contract-v1',
        resources=resources,inheritance=INHERIT,preservation=preservation,finite_sequence=POLICY['sequence'],
        maximum_registered_sequences=1,maximum_disposable_optimizer_updates=4,
        original_tolerances=dict(atol=1e-4,rtol=1e-4),new_training_candidates=0,
        production_started=False,permission_and_model_loss_settings_changed=False,
        original_synthetic_repeated=False,original_coordinate_certification_repeated=False))
    sources=freeze_sources(previous['source_manifest'],home,clock.guard)
    event=clock.event('NR1_P0_inheritance_and_source_freeze',metadata_only=True,
        inherited_activity_seconds=1824.346673,original_stop=previous['original_stop'],
        sources=sources,original_report_preserved=True,new_numeric_sequences=0)
    clock.seal_events()
    return _put_same(done,dict(passed=True,metadata_only=True,numerical_jobs_started=0,
        original_stop_preserved=True,old_outputs_rewritten=False,activity_seconds=clock.activity(),
        inherited_activity_seconds=1824.346673,maximum_registered_sequences=1,
        files=dict(resources=resources,inventory=old_p0['files']['inventory'],roles=old_p0['files']['roles'],
            coordinates=COORDINATES,synthetic=SYNTHETIC,scheduler_synthetic=scheduler_ref,
            old_stop=previous['original_stop'],old_execution=EXECUTION,preservation=preservation,
            source_manifest=sources,contract=contract)))
