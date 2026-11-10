"""RCA1 derived-score outputs, hierarchical summaries, and closeout interpretation."""
from collections import defaultdict
from io import BytesIO
from urllib.parse import urlsplit
import time

from . import runtime as rt


c = rt.c
ARMS = ('K00P', 'PCST-P', 'PCST-Perm')
METRICS = ('raw_crps', 'raw_crps_std', 'encoded_latent_crps', 'encoded_hard_crps', 'encoded_decode_delta')
RAW = tuple(f'{name}_{direction}' for name in ('W','P','U','E','R_unique','R_packet')
            for direction in ('up','down'))
ENC = ('log_R_unique_total', 'asinh_R_unique_difference', 'log_E_slack_up', 'log_E_slack_down',
       'log_U_slack_up', 'log_U_slack_down', 'R_packet_difference', 'log_R_packet_pair_slack',
       'log_P_slack_up', 'log_P_slack_down', 'log_W_slack_up', 'log_W_slack_down')


def _token(value):
    return c.digest(['RCA1-content', str(value)])[:16]


def _business(value):
    name = str(value)
    if name.startswith('youtube_video:'):
        return 'youtube.com::video_playback'
    if name.startswith('youtube_search:'):
        return 'youtube.com::search_results_view'
    host = urlsplit(name).hostname or ''
    if host.endswith('bing.com'):
        return 'bing.com::search_results_view'
    if host == 'developer.mozilla.org':
        return 'developer.mozilla.org::document_view'
    if host.endswith('wikipedia.org'):
        return 'wikipedia.org::article_view'
    if host.endswith('github.com'):
        return 'github.com::repository_view'
    if host.endswith('youtube.com'):
        return 'youtube.com::search_results_view'
    return 'registered-content'


def _json_native(value):
    import numpy as np

    if isinstance(value, dict):
        return {str(k): _json_native(v) for k,v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_native(v) for v in value]
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    return value


def _csv(path, rows):
    import pandas as pd
    c.atomic(path, pd.DataFrame(rows).to_csv(index=False, lineterminator='\n').encode('utf8'))


def _pq(path, rows):
    import pandas as pd
    stream = BytesIO()
    pd.DataFrame(rows).to_parquet(stream, index=False, compression='zstd')
    c.atomic(path, stream.getvalue())


def _weighted(values, mass):
    import numpy as np
    c.require(len(values)>0 and values.shape==mass.shape and np.isfinite(values).all()
              and np.isfinite(mass).all() and (mass>0).all(), 'finite weighted diagnostic support')
    mass = mass/mass.sum()
    ix = np.argsort(values, kind='stable')
    vals, w = values[ix], mass[ix]
    cdf = np.cumsum(w)
    cdf[-1] = 1.
    qs = vals[np.searchsorted(cdf, [.5,.9,.99], side='left')]
    return dict(mean=float(np.sum(mass*values)), median=float(qs[0]), p90=float(qs[1]), p99=float(qs[2]),
                maximum=float(vals[-1]), count=len(values), positive_mass=float(mass[values>0].sum()),
                negative_mass=float(mass[values<0].sum()))


def _tail(values, mass, fraction):
    """Contribution of the largest fixed probability mass, with fractional boundary."""
    import numpy as np
    values = np.maximum(values, 0.)
    order = np.argsort(-values, kind='stable')
    w = mass[order]/mass.sum()
    portion = np.clip(fraction - np.r_[0., np.cumsum(w)[:-1]], 0., w)
    full = float(np.sum(w*values[order]))
    return float(np.sum(portion*values[order]))/full if full>0 else None


def archive(home, scope, result):
    """Keep only derived scores, split-local integer parent indices and digests."""
    import numpy as np
    c.guard()
    role, split = scope['role'], scope['split']
    n = len(result['parent'])
    content_ids = result['content_names']
    content_labels = {int(k): dict(content=_token(v), business=_business(v)) for k,v in content_ids.items()}
    keys = [c.digest(['RCA1-parent', str(k)]) for k in result['parent_keys']]
    w = np.asarray(result['connection_mass'], dtype=np.float64)
    c.require(n==len(w) and len(keys)==12 and len(content_labels)==3 and abs(w.sum()-1.) < 1e-12,
              'three equally weighted contents and 12 physical visit occurrences')
    payload = dict(parent=np.asarray(result['parent'], dtype=np.int16),
                   content=np.asarray(result['content'], dtype=np.int8), weight=w)
    shape, directional = {}, []
    for arm in ARMS:
        block = result['arms'][arm]
        for metric in METRICS:
            c.require(np.asarray(block[metric]).shape==(n,12), 'exact derived coordinate score matrix')
        shape[arm] = {}
        for name, value in block.items():
            v = np.asarray(value)
            c.require(v.shape in ((n,), (n,12)) and not np.isinf(v).any(), 'finite anonymous score array')
            if name.startswith('raw_positive_'):
                c.require(np.array_equal(np.isnan(v), block['raw_zero_probability']==1),
                          'empty positive support is the only missing positive summary')
            else:
                c.require(np.isfinite(v).all(),'nonfinite diagnostic array')
            payload[f'{arm}__{name}'] = v
            shape[arm][name] = list(v.shape)
        for index, axis in enumerate(RAW):
            y_zero=result['raw_truth'][:,index]==0
            pzero=block['raw_zero_probability'][:,index]
            directional.append(dict(arm=arm,coordinate=axis,
                truth0_pred0=float(np.sum(w*y_zero*pzero)),
                truth0_predpos=float(np.sum(w*y_zero*(1-pzero))),
                truthpos_pred0=float(np.sum(w*(~y_zero)*pzero)),
                truthpos_predpos=float(np.sum(w*(~y_zero)*(1-pzero)))))
    stream = BytesIO()
    np.savez_compressed(stream, **payload)
    values = home/'derived-score-arrays.npz'
    c.atomic(values, stream.getvalue())
    side = home/'diagnostics.json'
    c.immutable(side, _json_native(dict(passed=True, scope_id=scope['scope_id'], role_id=role['id'],
        deployment=role['target'], scheme=split['scheme'], slot=split['slot'], counts=dict(atoms=n, parents=12),
        parents=keys, content=content_labels, scales=result['scales'], branches=result['branches'],
        branch_joint=result['branch_joint'], exponent_audit=result['exponents'], zero_direction_cells=directional,
        parent_spectra=result['parent_spectra'],
        old_score_replay=[dict(row,content=_token(row['content'])) for row in result['replay']],
        retained_raw_forecasts=False, shape=shape,
        derived_scores=c.descriptor(values))))
    return side, values


def collect(records, out, *, partial=False):
    """Summarize only sealed derived values. Preserve paired weights in all contrasts."""
    import numpy as np
    c.require(len(records)==(12 if partial else 288), 'exact analysis roster')
    score, scale_rows, branch_rows, case_rows = defaultdict(list), [], [], []
    branch_joint, support_rows, exponent_rows = [], [], []
    deploy, regime, content, business, weight, parents = [], [], [], [], [], set()
    n_occurrence = 0
    for record in records:
        c.guard()
        desc = record['complete']
        path = c.ROOT / desc['path']
        receipt = c.auth_json(path, desc['sha256'], 'RCA1 verified diagnostic split')
        d = c.bound(receipt, path.with_name('diagnostics.json'), 'RCA1 verified diagnostic split metadata')
        expected = d['derived_scores']
        c.require(receipt['files'][expected['path']]==expected['sha256'] and d['scope_id']==record['scope_id'],
                  'direct derived-score binding')
        file = c.checked(c.ROOT/expected['path'], expected['sha256'], 'RCA1 derived diagnostic scores only')
        parent_set = set(d['parents'])
        c.require(len(parent_set)==12, 'fixed held parent counts')
        parents.update((d['deployment'], p) for p in parent_set)
        n_occurrence += d['counts']['atoms']
        meta = {k:d[k] for k in ('scope_id','role_id','deployment','scheme','slot')}
        scale_rows += [dict(meta, **v) for v in d['scales']]
        branch_rows += [dict(meta, **v) for v in d['branches']]
        support_rows += [dict(meta, **v) for v in d['zero_direction_cells']]
        exponent_rows += [dict(meta, **v) for v in d['exponent_audit']]
        for arm, table in d['branch_joint'].items():
            for i, first in enumerate(table['names']):
                for j in range(i, len(table['names'])):
                    count=table['counts'][i][j]
                    if count:
                        branch_joint.append(dict(meta,arm=arm,first=first,second=table['names'][j],draw_count=count))
        with np.load(file, allow_pickle=False) as values:
            ident, w = values['content'], values['weight']
            n=len(w)
            local = {}
            for arm in ARMS:
                m = np.stack([values[f'{arm}__{name}'] for name in METRICS], 1)
                c.require(m.shape==(n,len(METRICS),12), 'packed derived scores')
                score[arm].append(m)
                local[arm] = m
            deploy.extend([d['deployment']]*n)
            regime.extend([d['scheme']]*n)
            weight.extend(w)
            for i in ident:
                name = d['content'][str(int(i))]
                content.append(name['content'])
                business.append(name['business'])
            for k in sorted(set(ident)):
                idx=ident==k
                block={}
                for arm in ARMS:
                    block[arm]=np.einsum('n,nmk->mk', w[idx]/w[idx].sum(), local[arm][idx]).mean(1)
                pcst, k00 = block['PCST-P'], block['K00P']
                case_rows.append(dict(meta, **d['content'][str(int(k))], connections=int(idx.sum()),
                    raw_std_pcst=float(pcst[1]), raw_std_K00=float(k00[1]),
                    raw_std_difference=float(pcst[1]-k00[1]), latent_difference=float(pcst[2]-k00[2]),
                    decoded_difference=float(pcst[3]-k00[3]), decoder_difference=float(pcst[4]-k00[4])))

    arm_values = {k:np.concatenate(v) for k,v in score.items()}
    w, dep, reg, cont, bus = map(np.asarray,(weight,deploy,regime,content,business))
    aggregate_raw, aggregate_encoded, top = [], [], []
    for scheme in ('LOBO','MIX'):
        eligible=reg==scheme
        groups=[('all','all',eligible)]
        for name, level in [('deployment',dep),('business',bus),('content',cont)]:
            groups += [(name, val, eligible&(level==val)) for val in sorted(set(level[eligible]))]
        for kind, group, mask in groups:
            c.guard()
            mass=w[mask]
            selected={a:v[mask] for a,v in arm_values.items()}
            for j, metric in enumerate(METRICS):
                dest = aggregate_raw if j<2 else aggregate_encoded
                for k, name in enumerate(RAW if j<2 else ENC):
                    d={a:x[:,j,k] for a,x in selected.items()}
                    for arm, values in d.items():
                        dest.append(dict(scheme=scheme, group_type=kind, group=group, metric=metric, coordinate=name,
                                         arm=arm, **_weighted(values,mass)))
                    diff=d['PCST-P']-d['K00P']
                    dest.append(dict(scheme=scheme,group_type=kind,group=group,metric=metric,coordinate=name,
                         arm='PCST-P_minus_K00P',**_weighted(diff,mass),
                         top_1pct_positive_excess_share=_tail(diff,mass,.01),
                         top_5pct_positive_excess_share=_tail(diff,mass,.05)))
            # Average over coordinates first, retaining each connection's original parent weight.
            if kind in ('all','deployment'):
                p,k=[selected[a].mean(2) for a in ('PCST-P','K00P')]
                for j, metric in enumerate(METRICS):
                    d=p[:,j]-k[:,j]
                    top.append(dict(scheme=scheme, group_type=kind, group=group, metric=metric,
                        P=_weighted(p[:,j],mass), K00=_weighted(k[:,j],mass), delta=_weighted(d,mass),
                        P_top1=_tail(p[:,j],mass,.01), P_top5=_tail(p[:,j],mass,.05),
                        excess_top1=_tail(d,mass,.01), excess_top5=_tail(d,mass,.05)))
    paths = [out/name for name in ('raw-coordinate-crps.parquet', 'encoded-decoder-delta.parquet',
                                   'scale-ledger.csv','decoder-branch-ledger.csv','tail-by-content.csv',
                                   'decoder-branch-joint.csv','zero-direction-cells.csv','exponent-audit.csv','summary.json')]
    for table, path in zip((aggregate_raw,aggregate_encoded),paths):
        _pq(path,table)
    for table,path in zip((scale_rows,branch_rows,case_rows,branch_joint,support_rows,exponent_rows),paths[2:]):
        _csv(path,table)
    findings=[]
    for scheme in ('LOBO','MIX'):
        cases=[x for x in case_rows if x['scheme']==scheme]
        if not cases:
            continue
        s=sorted(cases,key=lambda x:x['raw_std_pcst'],reverse=True)
        rest=s[3:]
        group=[x for x in top if x['scheme']==scheme and x['group_type']=='all']
        a={x['metric']:x for x in group}
        if len(a)!=len(METRICS):
            continue
        latent=a['encoded_latent_crps']['delta']['mean']
        hard=a['encoded_hard_crps']['delta']['mean']
        dec=a['encoded_decode_delta']['delta']['mean']
        c.require(abs(hard-(latent+dec)) < 1e-10, 'exact shared-coordinate score decomposition')
        leading=sorted((x for x in aggregate_raw if x['scheme']==scheme and x['group_type']=='all'
                        and x['metric']=='raw_crps_std' and x['arm']=='PCST-P_minus_K00P'),
                       key=lambda x:x['mean'],reverse=True)
        findings.append(dict(scheme=scheme, raw_standardized=a['raw_crps_std'],
                raw_original=a['raw_crps'], latent_excess=latent, decoded_excess=hard,
                differential_decode=dec, top3_share=sum(x['raw_std_pcst'] for x in s[:3])/sum(x['raw_std_pcst'] for x in s),
                top3=[{k:x[k] for k in ('scope_id','deployment','content','business','raw_std_pcst','raw_std_K00')}
                      for x in s[:3]], omit_same3=dict(P=float(np.mean([x['raw_std_pcst'] for x in rest])),
                          K00=float(np.mean([x['raw_std_K00'] for x in rest]))) if rest else None,
                leading_standardized_coordinates=leading[:5]))
    c.immutable(paths[-1],dict(passed=True, partial=partial, scopes=len(records), atoms_role_occurrences=n_occurrence,
                roles=len({x['role_id'] for x in case_rows}), distinct_contents=len(set(content)),
                distinct_paired_visits=len(parents), role_content_occurrences=len(case_rows), findings=findings,
                grouped=top, no_forecast_payloads=True, output_files=[c.descriptor(path) for path in paths[:-1]]))
    return c.descriptor(paths[-1]),paths


def markdown(path, summary, timing, status):
    v=c.auth_json(c.ROOT/summary['path'], summary['sha256'], 'RCA1 diagnostic report summary')
    lines=['# PCST1-RCA1 逐连接 CRPS 诊断','',f'{status}。完成 {v["scopes"]} 个 T 路径切分，'
           f'{v["roles"]} 个角色，{v["distinct_contents"]} 个独立内容和 {v["distinct_paired_visits"]} 次配对访问。','',
           '原 PCST1 权重、预测指纹和评分已核对。K00 C9 数值重建单列计时。诊断权限为既有 C9／C3，'
           '实际 H、query 与目标 U 训练数值保持关闭。','',
           '| 留出 | 原量纲 CRPS P / K00 | 标准化 CRPS P / K00 | 标准化中位数 P / K00 | 最高三单元占 P 总分 | 解码前差 | 解码变化差 | 硬重编码差 |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for item in v['findings']:
        raw, std = item['raw_original'], item['raw_standardized']
        lines.append(f"| {item['scheme']} | {raw['P']['mean']:.5g} / {raw['K00']['mean']:.5g} | "
                     f"{std['P']['mean']:.5g} / {std['K00']['mean']:.5g} | {std['P']['median']:.5g} / "
                     f"{std['K00']['median']:.5g} | {item['top3_share']:.1%} | {item['latent_excess']:+.6f} | "
                     f"{item['differential_decode']:+.6f} | {item['decoded_excess']:+.6f} |")
    for item in v['findings']:
        chosen='、'.join(f"{x['coordinate']} ({x['mean']:+.3g})" for x in item['leading_standardized_coordinates'])
        lines.extend(['',f"- {item['scheme']} 的逐连接标准化超额误差主要坐标为 {chosen}。"])
        rest=item['omit_same3']
        if rest:
            lines.append(f"  两臂同时移除同一批三个极端单元后，均值为 {rest['P']:.4g} 和 {rest['K00']:.4g}。")
    lines.extend(['', '编码空间的两项之和精确重现硬重编码差。原始单位另计，逐分支关联用于诊断。', '',
                  '## 活动与预算','',f"- 累计活动 {timing['activity_seconds']/60:.2f} 分钟。",
                  f"- 保守累计预计 {timing['conservative_seconds']/60:.2f} 分钟。", ''])
    c.require(not c.fs(path).exists(), 'independent RCA1 report path')
    c.atomic(path, '\n'.join(lines).encode('utf8'))
    return c.descriptor(path)
