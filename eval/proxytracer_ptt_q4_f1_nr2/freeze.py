from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,read_ref


def source_manifest(home,guard=lambda:None):
    home=Path(home);c.require(home.absolute().is_relative_to(OUT),'NR2 source owner')
    prior=read_ref(c.read(OUT/'p0/complete.json')['files']['source_manifest'])
    files=[]
    for row in prior['files']:
        guard();live=row['live'];target=home/'source-snapshot'/live['path']
        c.require(c.file_hash(ROOT/live['path'],guard)==live['sha256'],'same frozen executed source')
        c.fs(target.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(target).open('xb') as f:f.write(c.fs(ROOT/live['path']).read_bytes())
        files.append(dict(live=live,archived=c.desc(target)))
    semantic=dict(files=[r['live'] for r in files],upstream_revision=c.REVISION,
        pooling_policy='ordered-parent-segment-fp64-accumulate-v1')
    result=dict(passed=True,files=files,semantic=semantic,source_sha256=c.digest(semantic),frozen_before_training=True)
    return result,c.put(home/'source-manifest.json',result)


def assert_sources(value,guard=lambda:None):
    for row in value['files']:
        for r in (row['live'],row['archived']):
            guard();c.require(c.file_hash(ROOT/r['path'],guard)==r['sha256'],'unchanged NR2 source archive')
    return True
