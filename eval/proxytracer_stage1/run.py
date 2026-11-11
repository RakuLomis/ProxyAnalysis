"""Stage 1 post-only benchmark, with separate admission and scoring barriers."""

import argparse
from collections import Counter
from hashlib import file_digest
from io import BytesIO
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import os
import time
import traceback

from . import splits


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'outputs/proxytracer-stage1/run-01'
PLAN = ROOT/'plan/ProxyTracer-stage1-seen-label-recognition-plan-20261110.md'
STAGE1 = ('S1', 'S2')


def sha(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def descriptor(path):
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=sha(path))


def checked(desc):
    rel = Path(desc['path'])
    splits.require(not rel.is_absolute() and '..' not in rel.parts, 'unsafe receipt path')
    path = ROOT/rel
    splits.require(sha(path) == desc['sha256'], f'changed sealed file: {rel.as_posix()}')
    return path


def atomic(path, data, *, new=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    if new and path.exists():
        raise FileExistsError(path)
    with NamedTemporaryFile(dir=path.parent, suffix='.tmp', delete=False) as stream:
        temp = Path(stream.name)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        for attempt in range(8):
            try:
                os.replace(temp, path)
                return
            except PermissionError:
                if attempt == 7:
                    raise
                time.sleep(.025*(attempt+1))
    finally:
        temp.unlink(missing_ok=True)


def put(path, value, *, new=True):
    atomic(path, (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8'),
           new=new)
    return descriptor(path)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def prepare(out):
    from . import inventory

    start = time.monotonic()
    data = inventory.build()
    scopes = splits.build(data['visits'])
    cohort = put(out/'p0/inventory.json', data)
    roster = put(out/'p0/scopes.json', scopes)
    summary = dict(experiment='ProxyTracer-Stage1', stage='P0-metadata-complete', passed=True,
                   plan=descriptor(PLAN), inventory=cohort, scopes=roster, seconds=time.monotonic()-start,
                   visits=len(data['visits']), candidate_url_labels=30, domain_labels=5,
                   endpoint_counts=dict(Counter(s['stage'] for s in scopes)),
                   numeric_pre_reads=0, model_fits=0)
    put(out/'p0/complete.json', summary)
    print(json.dumps(summary, ensure_ascii=False), flush=True)


def prepare_identity(out):
    from . import identity

    p0 = read(out/'p0/complete.json')
    data = read(checked(p0['inventory']))
    if not (out/'p0/identity.json').exists():
        proof = identity.audit(data, out/'p0/identity-children')
        put(out/'p0/identity.json', proof)
    raw = out/'p0/identity.json'
    proof = read(raw)
    accepted = out/'p0/identity-complete.json'
    if not accepted.exists():
        origin = ROOT/('outputs/extend-calibration-20260930/run-01/extraction-03/'
                       'isolation-followup-01/origin-review.json')
        ref = dict(path=origin.relative_to(ROOT).as_posix(),
                   sha256='c5d86dd05c18d0901ae8bc8fe57cd629b76c4e61390fa0bc89534c865acb1236')
        reviews = {(r['session_id'], r['path_hash']): r for r in read(checked(ref)) if r['side'] == 'post'}
        matched = []
        for sid, hashes in proof['tcp_paths_without_observed_syn'].items():
            for h in hashes:
                r = reviews.get((sid, h))
                splits.require(r and r['independent_origin_present'] and r['created_dial_events']
                               and all(d['type'] == 'tcp_proxy_dial' and d['source_session'] == sid
                                       and d['path_hash'] == h and d['carrier_relation'] == 'created'
                                       for d in r['created_dial_events']),
                               'unresolved post connection identity requires independent review')
                matched.append(dict(session_id=sid, path_hash=h))
        put(accepted, dict(passed=proof['passed'], raw_identity=descriptor(raw), origin_review=ref,
                           no_syn_paths_bound_to_independent_origin=matched, pre_raw_captures_opened=0))
    seal = read(accepted)
    checked(seal['raw_identity'])
    checked(seal['origin_review'])
    return seal


def _packages(out, scopes, features, by_id):
    inventory = {}
    for scope in scopes:
        home = out/'packages'/scope['id']
        labels, mass = splits.weights([by_id[s] for s in scope['train']], scope['classes'], scope['label'])
        key = 'content_id' if scope['label'] == 'url' else 'domain'
        train = put(home/'train.json', dict(ids=scope['train'], post=[features[s] for s in scope['train']],
                                           class_id=labels, mass=mass))
        post = put(home/'test-post.json', dict(ids=scope['test'], post=[features[s] for s in scope['test']]))
        label = put(home/'score-labels.json', dict(ids=scope['test'], label=[by_id[s][key] for s in scope['test']]))
        inventory[scope['id']] = dict(train=train, post=post, label=label)
    return inventory


def _train(out, scope, train, torch, model):
    pack = read(checked(train))
    splits.require(set(pack) == {'ids', 'post', 'class_id', 'mass'} and pack['ids'] == scope['train'],
                   'only scoped post training package')
    d = dict(device='cuda:0')
    features = torch.as_tensor(pack['post'], dtype=torch.float64, **d)
    state, audit = model.fit(features, torch.as_tensor(pack['class_id'], dtype=torch.long, **d),
                             torch.as_tensor(pack['mass'], dtype=torch.float64, **d), len(scope['classes']))
    path = out/'models'/(scope['id']+'.pt')
    stream = BytesIO()
    torch.save(state, stream)
    atomic(path, stream.getvalue())
    model_ref = descriptor(path)
    replay = torch.load(checked(model_ref), map_location='cuda:0', weights_only=True)
    splits.require(state.keys() == replay.keys() and all(torch.equal(state[k], replay[k]) for k in state),
                   'serialized numeric state does not replay')
    return dict(id=scope['id'], model=model_ref, train_package=train, train_rows=len(pack['ids']),
                classes=scope['classes'], audit=audit)


def _infer(scope, endpoint, post, torch, model):
    splits.require(scope['id'] == endpoint['id'] and endpoint['classes'] == scope['classes'],
                   'wrong frozen endpoint')
    state = torch.load(checked(endpoint['model']), map_location='cuda:0', weights_only=True)
    pack = read(checked(post))
    splits.require(set(pack) == {'ids', 'post'} and pack['ids'] == scope['test'],
                   'label-free test post package required')
    d = torch.as_tensor(pack['post'], device='cuda:0', dtype=torch.float64)
    with torch.inference_mode():
        logits = model.predict(state, d)
        probabilities = logits.softmax(dim=-1).tolist()
    return [dict(scope=scope['id'], session_id=sid, probabilities=row)
            for sid, row in zip(scope['test'], probabilities, strict=True)]


def run(out, stages):
    from eval.pcst_connection_crps_audit.runtime import numeric_runtime

    proof = prepare_identity(out)
    splits.require(proof['passed'], 'repeat/content identity gate has unresolved conflicts')
    p0 = read(out/'p0/complete.json')
    data = read(checked(p0['inventory']))
    scopes = read(checked(p0['scopes']))
    scopes = [s for s in scopes if s['stage'] in stages]
    runhome = out/('closed-set' if stages == STAGE1 else 'url-held-out')
    runhome.mkdir(exist_ok=False)
    status = runhome/'progress.json'
    stage = 'engineering'
    begin = time.perf_counter()
    try:
        torch, runtime = numeric_runtime()
        from . import model, post_data, score, tests_model

        synthetic = tests_model.engineering()
        source_files = [descriptor(p) for p in sorted(Path(__file__).parent.glob('*.py'))]
        identity_ref = descriptor(out/'p0/identity-complete.json')
        by_id = {r['session_id']: r for r in data['visits']}
        put(runhome/'contract.json', dict(passed=True, stages=stages, identity=identity_ref,
             p0=descriptor(out/'p0/complete.json'), code=source_files, runtime=runtime,
             observation='W6 indexed visit-window post events', model='Post-LR', test_pre_allowed=False,
             full_scope_ids=[s['id'] for s in scopes], synthetic=synthetic))
        stage = 'post-feature-assembly'
        feature_started = time.perf_counter()
        features, feature_audit = post_data.features(data['visits'])
        splits.require(set(features) == set(by_id), 'feature roster must match P0')
        put(runhome/'post-features.json', dict(passed=True, audit=feature_audit, rows=features))
        feature_seconds = time.perf_counter()-feature_started
        packages = _packages(runhome, scopes, features, by_id)
        pack_ref = put(runhome/'packages-complete.json', packages)

        stage = 'training'
        endpoints = []
        if stages == STAGE1:
            pilot_ids = {'S1-URL-shadowsocks-1', 'S1-DOM-shadowsocks-1'}
            pilot_scopes = [s for s in scopes if s['id'] in pilot_ids]
            splits.require(len(pilot_scopes) == 2, 'exact fixed SS first-fold pilot')
            start = time.perf_counter()
            endpoints = [_train(runhome, s, packages[s['id']]['train'], torch, model) for s in pilot_scopes]
            put(runhome/'pilot-complete.json', dict(passed=True, scope_ids=sorted(pilot_ids),
                training_seconds=time.perf_counter()-start, post_feature_seconds=feature_seconds,
                evaluated_test_rows=0, reference_endpoints=endpoints))
        done = {e['id'] for e in endpoints}
        for s in scopes:
            if s['id'] not in done:
                endpoints.append(_train(runhome, s, packages[s['id']]['train'], torch, model))
            put(status, dict(stage=stage, completed=len(endpoints), total=len(scopes)), new=False)
        for item in source_files:
            checked(item)
        seal = put(runhome/'models-complete.json', dict(passed=True, rows=endpoints,
                   contract=descriptor(runhome/'contract.json'), packages=pack_ref, test_labels_in_inference=False))
        endpoint_map = {e['id']: e for e in read(checked(seal))['rows']}
        splits.require(set(endpoint_map) == {s['id'] for s in scopes}, 'complete trained model roster required')

        stage = 'inference'
        rows = [r for s in scopes for r in _infer(s, endpoint_map[s['id']], packages[s['id']]['post'], torch, model)]
        prediction = put(runhome/'predictions.json', rows)
        put(runhome/'predictions-complete.json', dict(passed=True, models=seal, predictions=prediction,
            rows=len(rows), labels_read=False))

        stage = 'scoring'
        for s in scopes:
            label = read(checked(packages[s['id']]['label']))
            key = 'content_id' if s['label'] == 'url' else 'domain'
            splits.require(label['ids'] == s['test'] and label['label'] == [by_id[x][key] for x in s['test']],
                           'sealed truth is aligned to the certified test cohort')
        table = score.summarize(scopes, data['visits'], read(checked(prediction)))
        summary = put(runhome/'statistics.json', table)
        report = score.report(stages, table, feature_audit, len(endpoints))
        path = runhome/'report.md'
        atomic(path, report.encode('utf-8'))
        complete = put(runhome/'complete.json', dict(passed=True, stages=stages, models=seal,
            predictions=prediction, statistics=summary, report=descriptor(path), endpoints=len(endpoints),
            prediction_rows=len(rows), elapsed_seconds=time.perf_counter()-begin, test_pre_reads=0))
        put(status, dict(stage='complete', complete=complete), new=False)
        print(json.dumps(complete, ensure_ascii=False), flush=True)
    except BaseException as exc:
        put(runhome/'stop.json', dict(passed=False, stage=stage, error=str(exc), trace=traceback.format_exc()))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('p0', 'identity', 'closed-set', 'url-held-out'))
    args = parser.parse_args()
    if args.phase == 'p0':
        prepare(OUT)
    elif args.phase == 'identity':
        print(json.dumps(prepare_identity(OUT), ensure_ascii=False), flush=True)
    else:
        run(OUT, STAGE1 if args.phase == 'closed-set' else ('S3',))


if __name__ == '__main__':
    main()
