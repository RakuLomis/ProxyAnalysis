"""Synthetic-only B1 continuation selection, membership and budget checks."""

from math import exp
from pathlib import Path
from unittest.mock import patch

from . import common as c, full, test_data


def _refused(fn):
    try:
        fn()
    except (RuntimeError, ValueError, TypeError, KeyError):
        return True
    return False


def fake_book():
    protocols=('shadowsocks','vless','trojan','vmess')
    by_id={}
    for protocol in protocols:
        for u in range(30):
            for repetition in range(1,5):
                sid=f'{protocol}-u{u:02}-r{repetition}'
                by_id[sid]=dict(session_id=sid,protocol=protocol,content_id=f'u{u:02}',
                               domain=f'd{u%5}',repetition=repetition)
    scopes={}
    for task in ('URL','DOM'):
        for deployment in (*protocols,'pooled'):
            for fold in range(1,5):
                rid=f'{task}-{deployment}-{fold}'
                visits=[r for r in by_id.values() if deployment == 'pooled' or r['protocol'] == deployment]
                scopes[rid]=dict(id=rid,task=task,deployment=deployment,label='url' if task == 'URL' else 'domain',
                    classes=[f'u{i:02}' for i in range(30)] if task == 'URL' else [f'd{i}' for i in range(5)],
                    train=[r['session_id'] for r in visits if r['repetition'] != fold],
                    test=[r['session_id'] for r in visits if r['repetition'] == fold],
                    inner_repeats=[r for r in range(1,5) if r != fold])
    return dict(passed=True,by_id=by_id,scopes=scopes)


def run():
    from eval.pcst_connection_crps_audit.runtime import numeric_runtime
    _,runtime=numeric_runtime()
    book=fake_book()
    rows_cache={}

    def metadata(ref,why=None):
        rid,inner=ref
        scope=book['scopes'][rid]
        if ref not in rows_cache:
            key='content_id' if scope['label'] == 'url' else 'domain'
            rows=[]
            for sid in scope['train']:
                visit=book['by_id'][sid]
                if visit['repetition'] != inner:
                    continue
                index=scope['classes'].index(visit[key])
                logits=[0. if i == index else -5. for i in range(len(scope['classes']))]
                total=sum(exp(v) for v in logits)
                rows.append(dict(session_id=sid,inner_repeat=inner,logits=logits,
                                 probabilities=[exp(v)/total for v in logits]))
            rows_cache[ref]=rows
        rows=rows_cache[ref]
        return dict(snapshots={str(step):dict(rows=rows) for step in (120,360,720,1200,2400)},
                    validation_rows=rows)

    neural=[];linear=[]
    for rid,scope in book['scopes'].items():
        for inner in scope['inner_repeats']:
            for rep,arms in full.REP_ARMS.items():
                for arm in arms:
                    for recipe in c.RECIPES:
                        neural.append(dict(role_id=rid,inner_repeat=inner,representation=rep,arm=arm,
                                           recipe_id=recipe['id'],metadata=(rid,inner)))
                for i,regularization in enumerate(c.LR_LAMBDAS):
                    linear.append(dict(role_id=rid,inner_repeat=inner,representation=rep,arm='Post-LR',
                                       recipe_id=f'L{i}',metadata=(rid,inner)))
    with patch.object(c,'read',side_effect=metadata):
        selected=full.choose_all(book,neural,linear)
        c.require(all(r['recipe_id'] == 'C2' and r['step'] == 120 and r['macro_F1'] == 1.
                      and r['updates'] == (120 if r['arm'] == 'Post-SUP' else 1320)
                      for r in selected['neural']), 'identical complete OOF ties respect gamma/steps/lr policy')
        c.require(all(r['recipe_id'] == 'L4' and r['lambda_x'] == .1 for r in selected['linear']),
                  'same accepted LR tie policy over all inner OOF')
        c.require(_refused(lambda: full.choose_all(book,neural[:-1],linear))
                  and _refused(lambda: full.choose_all(book,neural,linear[:-1])), 'missing fit cannot be silently selected')
    c.require(len(full._expected_final(book)) == len(test_data._expected(book)) == 680,
              'same full model Cartesian product')
    with patch.object(c,'read',return_value=dict(passed=True,stage='B1-A-all-models-complete',
            endpoints=[],all_test_post_reads=0,all_test_label_reads=0)):
        c.require(_refused(lambda: test_data.read_post(book,next(iter(book['scopes'])),'STAT178',{})),
                  'incomplete model barrier rejected before real post source')
    previous=c._clock
    now=[1000.]
    try:
        with patch.object(full.time,'monotonic',side_effect=lambda:now[0]), patch.object(Path,'exists',return_value=False):
            clock=full.FullClock(c.OUT/'synthetic-only',300.,4000.,3200.,1000.)
            c.require(clock.activity() == 300., 'inherited activity not waiting wall time')
            with patch.object(clock,'progress'):
                c.require(_refused(lambda:clock.admit(3000.,'synthetic')), 'forecast gate preserves registered limit')
            now[0]=4401.
            c.require(_refused(clock.guard),'reserved closeout triggers before hard cap')
            clock.closing=True;clock.guard()
            now[0]=4700.
            c.require(_refused(clock.guard),'actual hard cap enforced')
            now[0]=1000.
            with patch.object(Path,'exists',return_value=True):
                c.require(_refused(clock.guard),'explicit control stop respected')
    finally:
        c._clock=previous
    return dict(passed=True,synthetic_only=True,metadata_fixtures=True,neural_inner=3600,linear_inner=1200,
                neural_choices=200,LR_choices=80,candidate_library=4000,final_models=680,
                exact_OOF_selection=True,missing_fit_rejected=True,model_barrier_rejected=True,
                budget_inheritance=True,forecast_stop=True,reserve_stop=True,hard_stop=True,explicit_stop=True,
                real_numeric_reads=0,models_loaded=0,models_fitted=0,runtime=runtime)


if __name__ == '__main__':
    print(run())
