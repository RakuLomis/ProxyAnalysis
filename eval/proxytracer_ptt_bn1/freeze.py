"""Freeze exactly the BN1 consumer and reused PTT source before numerical work."""
from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,read_ref


def lock(clock):
    path=OUT/'p1/source-manifest.json'
    if c.fs(path).exists():
        ref=c.desc(path);check(ref,clock.guard);return ref
    paths=[]
    for name in ('proxytracer_ptt_bn1','proxytracer_ptt_q3','proxytracer_ptt_q4','proxytracer_ptt_full'):
        paths.extend((ROOT/'eval'/name).glob('*.py'))
    paths.extend(ROOT/'eval'/p for p in ('proxytracer_stage1/splits.py','proxytracer_ptt_q2/scoring.py',
        'proxytracer_ptt_q1/scoring.py','proxytracer_baseline/selection.py'))
    paths.extend(c.UPSTREAM/p for p in ('models/FieldEmbedding.py','models/ProtocolTreeGAttention_le.py',
        'models/SparseProtocolTreeGAttention.py','utils/pyg_batch_utils.py','Data/fields_embedding_configs_v1.yaml'))
    files=[]
    for source in sorted(set(paths)):
        clock.guard();live=c.desc(source);target=OUT/'p1/source-snapshot'/live['path']
        c.fs(target.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(target).open('xb') as stream:stream.write(c.fs(source).read_bytes())
        archived=c.desc(target);c.require(live['sha256']==archived['sha256'],'exact BN1 source snapshot')
        files.append(dict(live=live,archived=archived))
    return c.put(path,dict(passed=True,frozen_before_numerical_work=True,files=files,
        semantic_sha256=c.digest([x['live'] for x in files]),upstream_revision=c.REVISION))


def check(reference,guard=lambda:None):
    value=read_ref(reference)
    for row in value['files']:
        for member in (row['live'],row['archived']):
            guard();c.require(c.file_hash(ROOT/member['path'],guard)==member['sha256'],'BN1 numerical source unchanged')
    return True
