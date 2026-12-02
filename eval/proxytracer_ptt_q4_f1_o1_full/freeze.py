from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,read_ref


def assert_sources(value,guard=lambda:None):
    for row in value['files']:
        for ref in (row['live'],row['archived']):
            guard();c.require(c.file_hash(ROOT/ref['path'],guard)==ref['sha256'],'unchanged O1 full executed source')
    expected={v['live']['path'] for v in value['files'] if v['live']['path'].startswith('eval/proxytracer_ptt_q4_f1_o1_full/')}
    actual={p.relative_to(ROOT).as_posix() for p in Path(__file__).parent.glob('*.py')}
    c.require(expected==actual,'no additions after full O1 source freeze')
    return True


def source_manifest(home,guard=lambda:None):
    home=Path(home);c.require(home.absolute().is_relative_to(OUT),'full O1 source owner')
    p0=c.read(OUT/'p0/complete.json');root=read_ref(p0['files']['source_manifest']);files=[]
    for row in root['files']:
        guard();live=row['live'];c.require(c.file_hash(ROOT/live['path'],guard)==live['sha256'],'same frozen producer')
        target=home/'source-snapshot'/live['path'];c.fs(target.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(target).open('xb') as f:f.write(c.fs(ROOT/live['path']).read_bytes())
        files.append(dict(live=live,archived=c.desc(target)))
    value=dict(passed=True,files=files,semantic=root['semantic'],source_sha256=root['source_sha256'],frozen_before_training=True)
    return value,c.put(home/'source-manifest.json',value)
