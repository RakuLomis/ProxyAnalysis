"""Freeze complete Q3 execution sources after development, before real fits."""
from pathlib import Path
import ast
from .runtime import activate
from eval.proxytracer_ptt_full import common as c


def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--revision')
    args=parser.parse_args()
    clock=activate();clock.guard_engineering()
    if args.revision:
        c.require(args.revision=='r1','finite registered source handoff revision')
    home=c.OUT/'p0' if args.revision is None else c.OUT/'p0/revisions'/args.revision
    sources=sorted((c.ROOT/'eval/proxytracer_ptt_q3').glob('*.py'))
    sources+=sorted((c.ROOT/'eval/proxytracer_ptt_full').glob('*.py'))
    sources+=sorted((c.ROOT/'eval/proxytracer_ptt_q2').glob('*.py'))
    sources+=sorted((c.ROOT/'eval/proxytracer_ptt_q1').glob('*.py'))
    sources += [c.UPSTREAM/name for name in ('models/FieldEmbedding.py','models/ProtocolTreeGAttention_le.py',
        'models/SparseProtocolTreeGAttention.py','utils/pyg_batch_utils.py','Data/fields_embedding_configs_v1.yaml')]
    sources += [c.ROOT/name for name in ('eval/proxytracer_baseline/selection.py',
                 'eval/proxytracer_baseline/common.py','eval/proxytracer_stage1/splits.py')]
    archives=[]
    for p in sources:
        if p.suffix=='.py':ast.parse(c.fs(p).read_text(encoding='utf8'),filename=str(p))
        path=home/'source-snapshot'/p.relative_to(c.ROOT)
        c.fs(path.parent).mkdir(parents=True,exist_ok=True)
        raw=c.fs(p).read_bytes()
        with c.fs(path).open('xb') as f:f.write(raw)
        live,archived=c.desc(p),c.desc(path);c.require(live['sha256']==archived['sha256'],'frozen bytes')
        archives.append(dict(live=live,archived=archived))
    bootstrap=c.read(c.OUT/'p0/bootstrap-complete.json')
    refs=[entry['live'] for entry in archives]
    refs+=list(bootstrap['files'].values())
    source=c.put(home/'source-lock.json',dict(passed=True,files=refs,archives=archives,
        frozen_before_real_fits=True,upstream_revision=c.REVISION,activity_seconds=clock.activity()))
    p0=c.put(home/'complete.json',dict(passed=True,files=dict(inventory=bootstrap['files']['inventory'],
        contract=bootstrap['files']['contract'],sources=source,baseline=bootstrap['files']['baseline'],
        resources=bootstrap['files']['resources']),metadata_only=True,source_locked=True,
        real_model_fits=0,pre_reads=0,test_post_reads=0,activity_seconds=clock.activity()))
    if args.revision:
        previous=c.desc(c.OUT/'p0/complete.json')
        c.put(c.OUT/'control/active-p0.json',dict(p0=p0,prior=previous,
            reason='Q3 startup import-path and sealed-set recovery interface revision; old source/stop preserved'))
    clock.event('q3_source_freeze',p0=p0,source=source);clock.seal_events()
    print(p0)


if __name__=='__main__':main()
