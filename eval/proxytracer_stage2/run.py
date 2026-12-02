"""P0--P2 execution of the fixed ProxyTracer model-performance pilot."""

from collections import defaultdict
from io import BytesIO
import argparse
import json
from math import ceil
import os
from pathlib import Path
import subprocess
import threading
import time
import traceback

from eval.proxytracer_stage1 import run as first
from . import common as c


HOME = c.OUT/'pilot/a01'
PILOT_IDS = ('S1-URL-shadowsocks-1', 'S1-DOM-shadowsocks-1')


class GPU:
    def __init__(self):
        self.rows, self.errors = [], []
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.sample, daemon=True)

    def sample(self):
        while not self.stop.is_set():
            try:
                options = dict(capture_output=True, text=True, timeout=3)
                if os.name == 'nt':
                    options['creationflags'] = subprocess.CREATE_NO_WINDOW
                r = subprocess.run(['nvidia-smi', '--query-gpu=utilization.gpu,memory.used',
                                    '--format=csv,noheader,nounits'], **options)
                c.require(r.returncode == 0, 'GPU telemetry query')
                use, memory = map(float, r.stdout.splitlines()[0].split(','))
                self.rows.append(dict(utilization_percent=use, used_MiB=memory))
            except Exception as exc:
                self.errors.append(str(exc))
            self.stop.wait(1)

    def finish(self, torch):
        self.stop.set()
        self.thread.join(timeout=5)
        return dict(samples=len(self.rows), query_errors=self.errors,
                    mean_utilization_percent=sum(r['utilization_percent'] for r in self.rows)/max(len(self.rows), 1),
                    max_utilization_percent=max((r['utilization_percent'] for r in self.rows), default=0),
                    max_observed_memory_MiB=max((r['used_MiB'] for r in self.rows), default=0),
                    peak_allocated_MiB=torch.cuda.max_memory_allocated()/2**20,
                    peak_reserved_MiB=torch.cuda.max_memory_reserved()/2**20)


def _freeze(home):
    refs = []
    for path in sorted(Path(__file__).parent.glob('*.py')):
        copy = home/'source-snapshot'/path.name
        first.atomic(copy, path.read_bytes())
        refs.append(dict(live=c.desc(path), archived=c.desc(copy)))
    return c.put(home/'source.json', refs)


def preflight():
    from . import data

    clock = c.Clock(HOME)
    try:
        HOME.mkdir(parents=True, exist_ok=False)
        book = data.inventory()
        refs = c.put(HOME/'inventory.json', book)
        scopes = book['scopes']
        c.require(len(scopes) == 40 and set(PILOT_IDS) <= set(scopes), 'exact known-label pilot roster')
        contract = dict(passed=True, experiment='ProxyTracer-Stage2', stage='P0-complete',
                        plan=c.desc(c.PLAN), inventory=refs, approved_pilot_ids=PILOT_IDS,
                        selection_seed=c.SELECT_SEED, final_seeds=c.FINAL_SEEDS,
                        arms=c.ARMS, recipes=c.RECIPES, cap=c.PILOT_CAP, reserve=c.RESERVE,
                        start_utc=c.START, complete_scopes=40, pilot_scopes=2,
                        test_pre_allowed=False, outer_test_scoring_allowed=False,
                        activity_seconds=clock.activity())
        c.put(HOME/'P0-complete.json', contract)
        clock.progress('P0-complete', roles=40)
        print(json.dumps(contract, ensure_ascii=False), flush=True)
    except BaseException as exc:
        clock.closing = True
        c.put(HOME/'stop-P0.json', dict(error=str(exc), trace=traceback.format_exc(),
                                       activity_seconds=clock.activity()))
        raise


def _tensor_digest(state):
    import hashlib

    h = hashlib.sha256()
    for name, value in sorted(state.items()):
        h.update(name.encode())
        h.update(value.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def _dataset(book, rid, inner, reader, pair_reader, cache, torch):
    key = rid, inner
    if key in cache:
        return cache[key]
    from eval.proxytracer_stage1 import model as linear

    post = reader.prepare(rid, inner_repeat=inner, require_pre=False)
    pair = pair_reader.prepare(rid, inner_repeat=inner, require_pre=True)
    c.require(post['train_ids'] == pair['train_ids'] and
              torch.equal(post['x_post'], pair['x_post']) and torch.equal(post['y'], pair['y']) and
              torch.equal(post['mass'], pair['mass']), 'same permitted post and class mass for all four arms')
    state, audit = linear.fit(post['x_post'], post['y'], post['mass'], len(post['classes']))
    xpost = ((post['x_post']-state['mu'])/state['scale']).float()
    a = pair['pre']
    amu, ascale = a.mean(0), a.std(0, unbiased=False)
    ascale = torch.where(ascale <= 1e-12, 1., ascale)
    xpre = ((a-amu)/ascale).float()
    negative = post['content_codes'][:, None] != post['content_codes'][None, :]
    c.require(negative.any(1).all() and not negative.diagonal().any(),
              'other URL negatives and explicit matching positive')
    value = dict(post=post, pair=pair, warm=state, warm_audit=audit, xpost=xpost, xpre=xpre,
                 pre_mu=amu, pre_scale=ascale, negative=negative)
    cache[key] = value
    return value


def _job(dataset, arm, recipe, seed, uid):
    import torch

    post = dataset['post']
    n = len(post['x_post'])
    return dict(uid=uid, arm=arm, seed=seed, lr=recipe['lr'], gamma=recipe['gamma'],
                xpost=dataset['xpost'],
                xaux=dataset['xpre'] if arm in ('ProxyTracer-P', 'ProxyTracer-G') else dataset['xpost'],
                y=post['y'], mass=post['mass'].float(), pre_mass=post['pretrain_mass'].float(),
                negative=dataset['negative'],
                donor_index=(post['donor_index'] if arm == 'ProxyTracer-G'
                             else torch.arange(n, device='cuda:0')),
                warm_weight=dataset['warm']['weight'].float(), warm_bias=dataset['warm']['bias'].float())


def _save(home, uid, result, dataset, context):
    import torch

    model = dict(inference=result['state'], pretrain=result['pretrain_state'],
                 mu=dataset['warm']['mu'], scale=dataset['warm']['scale'],
                 pre_mu=dataset['pre_mu'], pre_scale=dataset['pre_scale'])
    path = home/'models'/(uid+'.pt')
    stream = BytesIO()
    torch.save(model, stream)
    first.atomic(path, stream.getvalue())
    ref = c.desc(path)
    replay = torch.load(c.checked(ref), map_location='cuda:0', weights_only=True)
    c.require(_tensor_digest(replay['inference']) == _tensor_digest(result['state']),
              'inference endpoint serialization')
    mark = c.put(home/'models'/(uid+'.json'), dict(passed=True, model=ref, audit=result['audit'],
        context=context, train_ids=dataset['post']['train_ids'], warm_audit=dataset['warm_audit']))
    return dict(model=ref, metadata=mark, uid=uid, **context)


def _buckets(jobs, concurrency):
    by_shape = defaultdict(list)
    for job in jobs:
        by_shape[len(job['xpost']), len(job['warm_bias'])].append(job)
    for values in by_shape.values():
        for pos in range(0, len(values), concurrency):
            yield values[pos:pos+concurrency]


def _access_audit(book):
    events = c._events
    c.require([row['sequence'] for row in events] == list(range(1, len(events)+1)),
              'ordered stage2 access journal')
    counts = defaultdict(int)
    for event in events:
        if event['operation'] != 'Stage2_numeric_training_projection':
            continue
        rid, inner, sid = event['scope_id'], event['inner_repeat'], event['session_id']
        c.require(rid in PILOT_IDS and event['side'] in ('pre', 'post'), 'fixed pilot event scope')
        scope = book['scopes'][rid]
        r = book['by_id'][sid]
        c.require(sid in scope['train'] and sid not in scope['test'], 'closed outer test in pilot reads')
        if event['purpose'] == 'validation':
            c.require(event['side'] == 'post' and inner == r['repetition'],
                      'legal same-inner validation post only')
        else:
            c.require(event['purpose'] == 'train' and (inner is None or r['repetition'] != inner),
                      'authorized current fit members')
        if event['side'] == 'pre':
            c.require(event['arm'] in ('ProxyTracer-P', 'ProxyTracer-G'), 'pre capability for paired resources')
        counts[event['side']+'_'+event['purpose']] += 1
    return dict(passed=True, event_counts=dict(counts), outer_test_numeric_reads=0,
                validation_pre_reads=0, basis='scoped reader events, negative tests and model job interfaces')


def _report(summary):
    initial, final = [], []
    lines = [
        '# ProxyTracer 第二阶段 P0—P2 工程报告', '',
        f"累计活动 {summary['activity_seconds']/60:.2f} 分钟。固定 SS 第1轮留出的 URL30、"
        f"域名5 两个角色完成 {summary['inner_endpoints']} 条内层候选管线和 "
        f"{summary['final_models']} 个正式候选。每条管线使用两个1000步阶段。", '',
        '阶段一40个已知标签角色和同一物理访问台账已认证。新增pre读取按当前内层或外层训练成员开放，'
        'post对照训练任务只接收post。模型选择只使用合法内层真实post CE，外层测试尚未评分。', '',
        f"执行政策为 {summary['synthetic']['selected_concurrency']} 模型、"
        f"{summary['synthetic']['selected_execution']}。接受条件包含实际1000步的参数和logits重放。", '',
        '| 角色 | 臂 | 选择配方 | 内层 CE |',
        '| --- | --- | --- | ---: |',
    ]
    for rid, choices in summary['choices'].items():
        for arm, recipe in choices.items():
            lines.append(f"| {rid} | {arm} | {recipe['id']} | {recipe['CE']:.5f} |")
    lines.extend(['', '| 臂 | 后训练初始 CE 均值 | 后训练终态 CE 均值 |',
                  '| --- | ---: | ---: |'])
    for arm in c.ARMS:
        endpoints = [r for r in summary['final_endpoints'] if r['arm'] == arm]
        phases = [c.read(r['metadata'])['audit']['phases'][1] for r in endpoints]
        a = sum(p['clean_initial_data'] for p in phases)/len(phases)
        b = sum(p['clean_final_data'] for p in phases)/len(phases)
        initial.append(a)
        final.append(b)
        lines.append(f'| {arm} | {a:.6f} | {b:.6f} |')
    gpu = summary['gpu']
    lines.extend(['', f"GPU平均利用率 {gpu['mean_utilization_percent']:.2f}%，峰值 "
                  f"{gpu['max_utilization_percent']:.0f}%，PyTorch峰值分配 "
                  f"{gpu['peak_allocated_MiB']:.1f} MiB。", '',
                  f"按已测形状成本，完整轮剩余保守预计 {summary['estimated_remaining_seconds']/3600:.2f} 小时，"
                  f"预计累计 {summary['estimated_cumulative_seconds']/3600:.2f} 小时。"
                  '该估计包括大行数桶外推以及I/O、最终评分与调度预留。完整轮预算在本报告后登记。', '',
                  '工程先导结果用于核验代码和成本。三组预训练方法及充分post监督的外层分类效力，'
                  '由全模型和预测封存后的完整矩阵评价。', '',
                  f"- [完整先导收据](../../outputs/proxytracer-stage2/run-01/pilot/a01/complete.json)",
                  f"- [合成及CUDA执行验收](../../outputs/proxytracer-stage2/run-01/pilot/a01/P1-complete.json)",
                  f"- [训练读取日志](../../outputs/proxytracer-stage2/run-01/pilot/a01/access-log.json)"])
    return '\n'.join(lines)+'\n'


def pilot():
    from eval.pcst_connection_crps_audit.runtime import numeric_runtime

    clock = c.Clock(HOME)
    stage = 'P1-runtime'
    gpu = None
    try:
        p0 = first.read(HOME/'P0-complete.json')
        c.require(p0['plan'] == c.desc(c.PLAN) and p0['cap'] == c.PILOT_CAP, 'same authorized pilot contract')
        book = c.read(p0['inventory'])
        torch, runtime = numeric_runtime()
        from . import data, engineering, trainer, network, tests_data

        code = _freeze(HOME)
        gpu = GPU()
        gpu.thread.start()
        data_tests = tests_data.engineering()
        synthetic = engineering.run(guard=c.guard)
        c.require(data_tests['passed'] and synthetic['passed'], 'CUDA independent-model, graph and loss acceptance')
        c.put(HOME/'P1-complete.json', dict(passed=True, source=code, runtime=runtime,
                                         result=synthetic, permissions=data_tests))
        execution = synthetic['selected_execution']
        concurrency = synthetic['selected_concurrency']
        c.require(execution in ('eager', 'graph') and concurrency in (1, 8, 16, 32),
                  'one accepted measured numerical execution policy')
        post_reader = data.Reader(book, arm='Post-PT')
        pair_reader = data.Reader(book, arm='ProxyTracer-P')
        cache, job_info, jobs = {}, {}, []
        stage = 'P2-inner-materials'
        warm_started = time.perf_counter()
        for rid in PILOT_IDS:
            scope = book['scopes'][rid]
            repeats = sorted({book['by_id'][sid]['repetition'] for sid in scope['train']})
            c.require(len(repeats) == 3, 'three legal inner validation repeats')
            for inner in repeats:
                ds = _dataset(book, rid, inner, post_reader, pair_reader, cache, torch)
                for arm in c.ARMS:
                    for recipe in c.RECIPES:
                        uid = f'{rid}-inner{inner}-{arm}-{recipe["id"]}'
                        jobs.append(_job(ds, arm, recipe, c.SELECT_SEED, uid))
                        job_info[uid] = dict(role_id=rid, inner=inner, arm=arm, recipe=recipe['id'])
        material_seconds = time.perf_counter()-warm_started
        c.require(len(jobs) == 96, 'exact fixed pilot inner candidates')
        stage = 'P2-inner-training'
        endpoints, timing = [], []
        for group in _buckets(jobs, concurrency):
            start = time.perf_counter()
            results = trainer.fit_jobs(group, execution=execution, guard=c.guard)
            torch.cuda.synchronize()
            timing.append(dict(n=len(group), classes=len(group[0]['warm_bias']),
                               rows=len(group[0]['xpost']), seconds=time.perf_counter()-start))
            for job, result in zip(group, results, strict=True):
                info = job_info[job['uid']]
                ds = cache[info['role_id'], info['inner']]
                val = ds['post']['val_post']
                z = ((val-ds['warm']['mu'])/ds['warm']['scale']).float()
                with torch.inference_mode():
                    logits = network.predict(result['state'], z).double()
                    losses = torch.nn.functional.cross_entropy(logits, ds['post']['val_y'], reduction='none')
                    ce = float(ds['post']['val_mass']@losses)
                endpoint = _save(HOME, job['uid'], result, ds, info)
                endpoints.append(dict(endpoint, validation_CE=ce))
            clock.progress(stage, endpoints=len(endpoints), total=96)
        c.put(HOME/'inner-complete.json', dict(passed=True, endpoints=endpoints, numerical_execution=execution))
        chosen = {}
        for rid in PILOT_IDS:
            chosen[rid] = {}
            for arm in c.ARMS:
                values = []
                for recipe in c.RECIPES:
                    e = [r for r in endpoints if r['role_id'] == rid and r['arm'] == arm and r['recipe'] == recipe['id']]
                    c.require(len(e) == 3, 'same three inner folds per recipe')
                    values.append(dict(recipe, CE=sum(r['validation_CE'] for r in e)/3))
                chosen[rid][arm] = min(values, key=lambda x: (x['CE'], -x['gamma'], x['lr'], x['id']))
        c.put(HOME/'selection-complete.json', dict(passed=True, choices=chosen, test_rows_scored=0))
        stage = 'P2-final-training'
        jobs, final_info = [], {}
        for rid in PILOT_IDS:
            ds = _dataset(book, rid, None, post_reader, pair_reader, cache, torch)
            for arm in c.ARMS:
                recipe = chosen[rid][arm]
                for seed in c.FINAL_SEEDS:
                    uid = f'{rid}-final-{arm}-{seed}'
                    jobs.append(_job(ds, arm, recipe, seed, uid))
                    final_info[uid] = dict(role_id=rid, arm=arm, seed=seed, recipe=recipe['id'])
        final = []
        for group in _buckets(jobs, concurrency):
            start = time.perf_counter()
            results = trainer.fit_jobs(group, execution=execution, guard=c.guard)
            torch.cuda.synchronize()
            timing.append(dict(n=len(group), classes=len(group[0]['warm_bias']),
                               rows=len(group[0]['xpost']), seconds=time.perf_counter()-start))
            for job, result in zip(group, results, strict=True):
                info = final_info[job['uid']]
                final.append(_save(HOME, job['uid'], result, cache[info['role_id'], None], info))
            clock.progress(stage, endpoints=len(final), total=24)
        for refs in c.read(code):
            c.checked(refs['live'], 'source frozen for accepted pilot')
        c.require(len(final) == 24, 'full fixed pilot final candidate count')
        access_check = _access_audit(book)
        access = c.journal(HOME/'access-log.json')
        observed_per_job = max(t['seconds']/t['n'] for t in timing)
        ratio = max(1., synthetic['pooled_cost_ratio'])
        remaining = (1800+480*ratio)*observed_per_job*1.5 + 2400
        telemetry = gpu.finish(torch)
        gpu = None
        clock.closing = True
        summary = dict(passed=True, experiment='ProxyTracer-Stage2', stage='P2-complete',
            final_endpoints=final, inner_endpoints=96, final_models=24, choices=chosen, synthetic=synthetic,
            source=code, access=access, access_check=access_check, runtime=runtime, timings=timing, gpu=telemetry,
            inner_material_seconds=material_seconds, estimated_remaining_seconds=remaining,
            estimated_cumulative_seconds=clock.activity()+remaining,
            activity_seconds=clock.activity(), outer_test_rows_scored=0, outer_test_pre_reads=0)
        report = c.DOC/'P0-P2-engineering-and-budget-20261111.md'
        first.atomic(report, _report(summary).encode('utf-8'))
        summary['report'] = c.desc(report)
        c.put(HOME/'complete.json', summary)
        clock.progress('P2-complete', final_models=24, estimated_cumulative_seconds=summary['estimated_cumulative_seconds'])
        print(json.dumps({k: v for k, v in summary.items() if k not in
                         ('final_endpoints', 'choices', 'synthetic', 'timings')}, ensure_ascii=False), flush=True)
    except BaseException as exc:
        clock.closing = True
        if gpu is not None:
            gpu.finish(torch)
        c.put(HOME/f'stop-{stage}.json', dict(passed=False, stage=stage, error=str(exc),
             trace=traceback.format_exc(), activity_seconds=clock.activity()))
        c.journal(HOME/'stop-access-log.json')
        clock.progress('stopped', error=str(exc), failed_stage=stage)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('p0', 'pilot'))
    args = parser.parse_args()
    if args.phase == 'p0':
        preflight()
    else:
        pilot()
