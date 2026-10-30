"""P source-parent contexts and exact token/view joins; no G numerical input."""
from common import *

IDENTITY = ['visit_token', 'protocol', 'content_id', 'label_id']


def index_parents(r, dataset, *, require_cuda=True):
    """Recover global parent masses from the original eight row masses."""
    members = pd.DataFrame(dataset['members']).reset_index(drop=True)
    required = ['parent_token','source_deployment','content_id','business_label',
                'class_id','view','role_id','material']
    require(all(k in members for k in required) and not members[required].isna().any().any(),
            'PAD1 PP member lineage schema')
    x, y, mass = dataset['x'], dataset['y'], dataset['mass']
    require(len(members) == len(x) == len(y) == len(mass) == 832,
            'PAD1 exact original PP row count')
    require(x.dtype == mass.dtype == torch.float64 and y.dtype == torch.long
            and (x.is_cuda and y.is_cuda and mass.is_cuda or not require_cuda),
            'PAD1 original PP requires CUDA float64')
    require(np.array_equal(y.detach().cpu().numpy(), members.class_id.to_numpy(int))
            and set(members.role_id) == {r['id']} and set(members.material) == {'P'},
            'PAD1 original PP member/label/order identity')
    require(set(members.content_id) == set(r['train_contents'])
            and not set(members.content_id)&set(r['validation_contents']),
            'PAD1 PP member content isolation')
    require(np.array_equal(members.business_label.map(dict(zip(LABELS,range(6)))).to_numpy(),
                           members.class_id.to_numpy()), 'PAD1 PP business identity')
    is_u = np.isin(members.class_id.to_numpy(int), r['missing'])
    u = members[is_u]; c = members[~is_u]
    require(len(u) == 768 and len(c) == 64 and c.parent_token.is_unique
            and set(c.source_deployment) == {r['target']} and c.view.eq(-1).all(),
            'PAD1 exact real C support')
    rows, records, masses = [], [], []
    for parent in sorted(u.parent_token.astype(str).unique()):
        current = u[u.parent_token.astype(str).eq(parent)].sort_values('view')
        require(len(current) == 8 and current.view.tolist() == list(range(8)),
                'PAD1 unique complete eight-view parent')
        require(all(current[k].nunique() == 1 for k in
                    ['source_deployment','content_id','class_id','business_label']),
                'PAD1 parent metadata conflict')
        ix = torch.as_tensor(current.index.to_numpy(), device=x.device, dtype=torch.long)
        pm = mass[ix].sum()
        require(bool((mass[ix] > 0).all())
                and float((mass[ix]-mass[ix][0]).abs().max()) <= 1e-12,
                'PAD1 original PP positive equal within-parent mass')
        rows.append(ix); masses.append(pm)
        first = current.iloc[0]
        records.append(dict(parent_token=parent, visit_token=parent,
            protocol=str(first.source_deployment), content_id=str(first.content_id),
            class_id=int(first.class_id), label_id=str(first.business_label)))
    meta = pd.DataFrame(records); parent_mass = torch.stack(masses)
    require(len(meta) == 96 and set(meta.protocol) == set(r['sources']),
            'PAD1 96 distinct U source parents')
    require(torch.unique(torch.stack(rows).reshape(-1)).numel() == 768,
            'PAD1 all generated rows map to exactly one parent/view')
    for label in r['missing']:
        selected = meta[meta.class_id.eq(label)]
        require(len(selected) == 48 and selected.groupby('protocol').size().eq(16).all()
                and selected.content_id.nunique() == 4
                and selected.groupby(['protocol','content_id']).size().eq(4).all(),
                'PAD1 U source business/protocol/content parent coverage')
    return dict(meta=meta, parent_mass=parent_mass, row_index=torch.stack(rows),
                U_rows=np.flatnonzero(is_u), C_rows=np.flatnonzero(~is_u),
                members=members, rows=832)


def _read_source(r):
    cfg = contract(); registered = {v['id']:v for v in cfg['roles']}
    require(r['id'] in registered and r == registered[r['id']],
            'PAD1 caller altered source permissions')
    path = CC1/'packages'/r['id']/'source-pre-flow.parquet'
    side = read(old_file(path.with_suffix('.package.json'), 'PAD1 source pre package metadata'))
    columns = IDENTITY+['U_up','U_down']
    require(side['role_id'] == r['id'] and side['kind'] == 'source-pre-flow'
            and side['sha256'] == cfg['fixed'][rel(path)]
            and set(columns) <= set(side['columns']), 'PAD1 source pre package identity/schema')
    old_file(path, 'PAD1 lawful source pre-flow context')
    contents = sorted(r['train_contents'])
    require(not set(contents)&set(r['validation_contents']), 'PAD1 source held-content denial')
    frame = ds.dataset(path).to_table(columns=columns,
        filter=ds.field('content_id').isin(contents)).to_pandas()
    require(not frame[columns].isna().any().any() and set(frame.content_id) == set(contents)
            and set(frame.protocol) == set(r['sources']), 'PAD1 source pre filtered member coverage')
    audit_read(path, 'PAD1 source-only q3 from original pre flows', role_id=r['id'],
        package='source-pre-flow', side='pre', columns=columns, contents=contents,
        rows=len(frame), filtered_before_numeric=True, G_loaded=False,
        H_reads=0, target_U_training_numeric_reads=0)
    return frame


def load(r, bundle=None):
    """Return q in canonical U-parent token order, plus all 288 source contexts."""
    guard()
    if bundle is None:
        bundle = artifact(GBD/'materials'/r['id']/'bundle.pt')
    result = index_parents(r, bundle['datasets']['P'])
    frame = _read_source(r); records, values = [], []
    for visit, positions in frame.groupby('visit_token', sort=True).indices.items():
        current = frame.iloc[positions]
        require(all(current[k].nunique() == 1 for k in IDENTITY),
                'PAD1 original source parent identity conflict')
        u = tensor(current[['U_up','U_down']].to_numpy(dtype=np.float64))
        require(bool(torch.isfinite(u).all()) and bool((u >= 0).all()),
                'PAD1 original source pre unique bytes')
        # This is the exact historical CC1/CMB1 raw-context expression.
        q = torch.stack([torch.log1p(tensor(float(len(u)))), torch.log1p(u.sum()),
                         (u[:,1] == 0).to(torch.float64).mean()])
        row = {k:str(current.iloc[0][k]) for k in IDENTITY}
        row.update(local_visit=str(visit), content_token=token('pq-content:',row['content_id']))
        records.append(row); values.append(q)
    source_meta = pd.DataFrame(records); source_q = torch.stack(values)
    require(len(source_meta) == 288 and source_meta.visit_token.is_unique
            and source_meta.groupby(['protocol','content_id']).size().eq(4).all(),
            'PAD1 source 288-parent/4-repeat coverage')
    lookup = source_meta.reset_index().set_index('visit_token')['index'].to_dict()
    require(set(result['meta'].parent_token) <= set(lookup), 'PAD1 U parent token missing from source pre')
    order = [int(lookup[p]) for p in result['meta'].parent_token]
    actual = source_meta.iloc[order].reset_index(drop=True)
    for key in ['visit_token','protocol','content_id','label_id']:
        require(actual[key].tolist() == result['meta'][key].tolist(),
                'PAD1 source pre/PP token join conflict: '+key)
    result['meta'] = pd.concat([result['meta'], actual[['local_visit','content_token']]], axis=1)
    result.update(q=source_q[order], source_meta=source_meta, source_q=source_q,
        audit=dict(passed=True, P_only=True, source_parents=288, U_parents=96,
                   canonical_parent_token_order=True, join='opaque-visit-token',
                   fitted_context_scales=0, G_dataset_used=False,
                   separate_G_M8_or_query_payload_reads=0,
                   H_reads=0, target_U_training_numeric_reads=0))
    return result


