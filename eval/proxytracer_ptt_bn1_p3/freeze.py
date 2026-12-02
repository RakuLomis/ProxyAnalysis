"""Exact immutable consumer source records for each P3 producer."""
from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT


def source_manifest(home,guard=lambda:None):
    home=Path(home);c.require(home.absolute().is_relative_to(OUT),'P3 source owner')
    paths=[]
    for pkg in ('proxytracer_ptt_bn1_p3','proxytracer_ptt_bn1','proxytracer_ptt_full','proxytracer_ptt_q3','proxytracer_ptt_q4'):
        paths.extend((ROOT/'eval'/pkg).glob('*.py'))
    paths.extend(ROOT/'eval'/x for x in ('proxytracer_stage1/splits.py','proxytracer_ptt_q1/scoring.py',
        'proxytracer_baseline/selection.py'))
    paths.extend(c.UPSTREAM/x for x in ('models/FieldEmbedding.py','models/ProtocolTreeGAttention_le.py',
        'models/SparseProtocolTreeGAttention.py','utils/pyg_batch_utils.py','Data/fields_embedding_configs_v1.yaml'))
    files=[]
    for path in sorted(set(paths)):
        guard();live=c.desc(path);target=home/'source-snapshot'/live['path'];c.fs(target.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(target).open('xb') as f:f.write(c.fs(path).read_bytes())
        archived=c.desc(target);c.require(live['sha256']==archived['sha256'],'P3 exact source copy')
        files.append(dict(live=live,archived=archived))
    semantic=dict(files=[x['live'] for x in files],upstream_revision=c.REVISION)
    value=dict(passed=True,files=files,semantic=semantic,source_sha256=c.digest(semantic),frozen_before_training=True)
    return value,c.put(home/'source-manifest.json',value)


def assert_sources(value,guard=lambda:None):
    for row in value['files']:
        for reference in (row['live'],row['archived']):
            guard();c.require(c.file_hash(ROOT/reference['path'],guard)==reference['sha256'],'P3 frozen sources unchanged')
    return True
