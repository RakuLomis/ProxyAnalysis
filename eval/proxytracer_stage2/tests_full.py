"""Synthetic clock, selection and continuation admission checks."""

from collections import Counter
from copy import deepcopy
from unittest.mock import patch

from . import common as c, full


def _refused(operation):
    try:
        operation()
    except RuntimeError:
        return True
    return False


def engineering():
    previous = c._clock
    try:
        with patch.object(full.time, 'monotonic', return_value=110.), patch.object(full.Path, 'exists',
                return_value=False), patch.object(full.first, 'put') as saving:
            clock = full.FullClock(c.OUT/'synthetic-unused', 500., 1200., 800., 100.)
            c.require(clock.activity() == 510., 'clock includes authentication but no idle interval')
            clock.progress('test', remaining=3)
            payload = saving.call_args.args[1]
            c.require(payload['activity_seconds'] == 510. and payload['cumulative_limit'] == 1200.
                      and payload['closeout_reserve'] == 300, 'clock reports same cumulative policy')
            with patch.object(full.time, 'monotonic', return_value=500.):
                c.require(_refused(clock.guard), 'training stops at hard limit minus closeout reserve')
                clock.closing = True
                clock.guard()
            with patch.object(full.time, 'monotonic', return_value=800.):
                c.require(_refused(clock.guard), 'closeout stops at cumulative hard cap')
            clock.closing = False
            with patch.object(full.Path, 'exists', return_value=True):
                c.require(_refused(clock.guard), 'explicit control stop is honored')

        scopes = {'r': dict(inner_repeats=[2, 3, 4])}
        rows = [dict(role_id='r', arm=arm, recipe=recipe['id'], inner=inner, validation_CE=float(i))
                for arm in c.ARMS for i, recipe in enumerate(c.RECIPES) for inner in (2, 3, 4)]
        selected = full._choices(dict(scopes=scopes), rows)
        c.require(all(choice['id'] == 'C0' for choice in selected['r'].values()),
                  'choices use the three current legal validation rounds')
        c.require(_refused(lambda: full._choices(dict(scopes=scopes), rows[:-1])),
                  'missing original candidate cannot be silently selected')
        counts = Counter({(60, 5): 10, (360, 30): 2})
        c.require(full._cost(counts, {(60, 5): 2., (360, 30): 5.}) == 2445.,
                  'exact future jobs weighted by their own full-length shape costs')
        fake_home = c.OUT/'synthetic-pilot'
        uid = 'r-inner3-Post-SUP-C0'
        model = dict(path=(fake_home/'models'/(uid+'.pt')).relative_to(c.ROOT).as_posix(), sha256='fake')
        meta = dict(path=(fake_home/'models'/(uid+'.json')).relative_to(c.ROOT).as_posix(), sha256='fake')
        context = dict(role_id='r', inner=3, arm='Post-SUP', recipe='C0')
        endpoint = dict(context, uid=uid, model=model, metadata=meta, validation_CE=1.)
        phase = dict(steps=1000, clean_initial_data=1., clean_final_data=.9,
                     initial_regularization=0., final_regularization=.1, max_gradient_norm=.2,
                     seconds=1., parameter_change=dict(weights=.1))
        audit = dict(passed=True, arm='Post-SUP', seed=c.SELECT_SEED, classes=5, dimensions=6,
                     rows=2, steps_per_phase=1000, execution='graph', independent_models=1,
                     lr=c.RECIPES[0]['lr'], gamma=c.RECIPES[0]['gamma'],
                     adam_state_reset=True, phases=[phase, phase])
        side = dict(passed=True, model=model, context=context, train_ids=['a', 'b'],
                    warm_audit=dict(accepted=True), audit=audit)
        fake_book = dict(scopes={'r': dict(inner_repeats=[2, 3, 4], train=['a', 'b', 'c'], classes=list(range(5)))},
                         by_id={'a': dict(repetition=1), 'b': dict(repetition=2), 'c': dict(repetition=3)})
        with patch.object(c, 'read', return_value=side), patch.object(c, 'checked'):
            full._verify_endpoint(endpoint, fake_book, inner=True, pilot_home=fake_home)
            for field, bad in [('execution', 'eager'), ('independent_models', 2)]:
                changed = deepcopy(side)
                changed['audit'][field] = bad
                with patch.object(c, 'read', return_value=changed):
                    c.require(_refused(lambda: full._verify_endpoint(endpoint, fake_book,
                              inner=True, pilot_home=fake_home)), 'different numeric execution rejected')
        return dict(passed=True, synthetic_only=True, tensor_loads=0, training_fits=0,
                    inherited_clock=True, reserve_stop=True, hard_stop=True, requested_stop=True,
                    missing_candidate_rejected=True, full_shape_cost_replay=True,
                    eager_reuse_rejected=True, independent_model_mismatch_rejected=True)
    finally:
        c._clock = previous
