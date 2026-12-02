"""New consumer source snapshots; historical code stays unchanged."""
from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT


def source_manifest(home,guard=lambda:None):
    home=Path(home)
    c.require(home.absolute().is_relative_to(OUT),'Q4-F1 source snapshot owner')
    paths=[]
    for package in ('proxytracer_ptt_q4_f1','proxytracer_ptt_q4','proxytracer_ptt_q3',
                    'proxytracer_ptt_full','proxytracer_ptt_bn1','proxytracer_ptt_bn1_p3'):
        paths.extend((ROOT/'eval'/package).glob('*.py'))
    paths.extend(ROOT/'eval'/p for p in ('proxytracer_stage1/splits.py',
        'proxytracer_baseline/features.py','proxytracer_baseline/linear.py',
        'proxytracer_stage1/post_data.py','proxytracer_ptt_q1/scoring.py'))
    paths.extend(c.UPSTREAM/p for p in ('models/FieldEmbedding.py','models/ProtocolTreeGAttention_le.py',
        'models/SparseProtocolTreeGAttention.py','utils/pyg_batch_utils.py','Data/fields_embedding_configs_v1.yaml'))
    files=[]
    for path in sorted(set(paths)):
        guard();live=c.desc(path);target=home/'source-snapshot'/live['path']
        c.fs(target.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(target).open('xb') as f:f.write(c.fs(path).read_bytes())
        archived=c.desc(target);c.require(live['sha256']==archived['sha256'],'exact frozen consumer bytes')
        files.append(dict(live=live,archived=archived))
    semantic=dict(files=[r['live'] for r in files],upstream_revision=c.REVISION)
    value=dict(passed=True,files=files,semantic=semantic,source_sha256=c.digest(semantic),frozen_before_training=True)
    return value,c.put(home/'source-manifest.json',value)


def assert_sources(value,guard=lambda:None):
    c.require(value['source_sha256']==c.digest(value['semantic']),'same source roster')
    for row in value['files']:
        for reference in (row['live'],row['archived']):
            guard();c.require(c.file_hash(ROOT/reference['path'],guard)==reference['sha256'],'source bytes unchanged')
    return True
