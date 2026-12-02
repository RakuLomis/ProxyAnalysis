"""Metadata inheritance and source freeze; no numerical observations decoded."""
from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,OLD_OUT,INHERIT,POLICY,read_ref


def initialize(clock):
    clock.guard();previous=read_ref(INHERIT)
    c.require(previous['passed'] and previous['activity_seconds']==3322.48394
        and not previous['production_started'],'completed NR1 inheritance')
    checked_report=previous['report']
    c.require(c.file_hash(ROOT/checked_report['path'],clock.guard)==checked_report['sha256'],'unchanged NR1 report')
    nr1=read_ref(previous['diagnostic_complete']);oldp0=read_ref(nr1['p0'])
    for key in ('old_stop','old_execution','preservation','coordinates','synthetic'):
        read_ref(oldp0['files'][key])
    oldmanifest_ref=oldp0['files']['source_manifest'];oldmanifest=read_ref(oldmanifest_ref)
    for row in oldmanifest['files']:
        for ref in (row['live'],row['archived']):
            c.require(c.file_hash(ROOT/ref['path'],clock.guard)==ref['sha256'],'original executed source and archive unchanged')
    paths={ROOT/row['live']['path'] for row in oldmanifest['files']}
    paths.update(Path(__file__).parent.glob('*.py'))
    files=[]
    for path in sorted(paths):
        clock.guard();live=c.desc(path);target=OUT/'p0/source-snapshot'/live['path']
        c.fs(target.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(target).open('xb') as f:f.write(c.fs(path).read_bytes())
        archive=c.desc(target);c.require(live['sha256']==archive['sha256'],'new source copy exact')
        files.append(dict(live=live,archived=archive))
    semantic=dict(files=[r['live'] for r in files],upstream_revision=c.REVISION,
        pooling_policy=POLICY['pooling_policy'])
    source=c.put(OUT/'p0/source-manifest.json',dict(passed=True,files=files,semantic=semantic,
        source_sha256=c.digest(semantic),frozen_before_training=True,prior_source=oldmanifest_ref))
    resources=c.put(OUT/'control/resource-contract.json',POLICY) if not c.fs(OUT/'control/resource-contract.json').exists() else c.desc(OUT/'control/resource-contract.json')
    c.require(read_ref(resources)==POLICY,'same approved 105-minute resources')
    contract=c.put(OUT/'contract.json',dict(schema='PTT-Q4-F1-NR2-contract-v1',inheritance=INHERIT,
        resources=resources,source_manifest=source,plan=c.desc(ROOT/'plan/ProxyTracer-PTT-Q4-F1-NR2-stable-pooling-repair-plan-20261116.md'),
        settings_unchanged=['model','loss','data permissions','weights','AdamW','clip5','original tolerances'],
        numeric_change='FP32 original packet products; ordered FP64 accumulation; final FP32',
        real_repetitions=3,maximum_disposable_updates=25,production_authorized=False))
    clock.event('NR2_metadata_inheritance_complete',original_stop_preserved=True,production_started=False)
    clock.seal_events()
    return c.put(OUT/'p0/complete.json',dict(passed=True,metadata_only=True,activity_seconds=clock.activity(),
        files=dict(source_manifest=source,resources=resources,contract=contract,
            inventory=oldp0['files']['inventory'],roles=oldp0['files']['roles'],
            coordinates=oldp0['files']['coordinates'],original_stop=oldp0['files']['old_stop'],
            NR1_report=checked_report)))


def assert_sources(reference,guard=lambda:None):
    value=read_ref(reference)
    for row in value['files']:
        for ref in (row['live'],row['archived']):
            guard();c.require(c.file_hash(ROOT/ref['path'],guard)==ref['sha256'],'NR2 executed source unchanged')
    roster={p.relative_to(ROOT).as_posix() for p in Path(__file__).parent.glob('*.py')}
    declared={r['live']['path'] for r in value['files'] if r['live']['path'].startswith('eval/proxytracer_ptt_q4_f1_nr2/')}
    c.require(roster==declared,'no post-freeze executable additions')

