"""CC1 pre-only visit contexts and the fixed, content-balanced local pool."""
from common import *

CONTEXT_VERSION = 'cc1-pre-context-v1'
CONTEXT_NAMES = ['log1p_F', 'log1p_total_U', 'zero_U_down_fraction']
K_CONTENTS = 8


def validate_frame(a):
    require(isinstance(a, pd.DataFrame), 'Context requires a DataFrame')
    require({'content_token', 'local_visit', *ATOMIC}.issubset(a.columns), 'Context frame schema')
    require(len(a) > 0 and not a[['content_token', 'local_visit']].isna().any().any(), 'Empty/context identity')
    require((a.groupby('local_visit', sort=False).content_token.nunique() == 1).all(), 'Visit spans contents')


def visit_context(a):
    """Return side-local visit -> CUDA float64 (3,), using only this pre frame."""
    validate_frame(a)
    result = {}
    for visit, positions in a.groupby('local_visit', sort=False).indices.items():
        v = a.iloc[positions]
        u = tensor(v[['U_up', 'U_down']].to_numpy(dtype=np.float64))
        require(torch.isfinite(u).all() and (u >= 0).all(), 'Invalid pre unique bytes')
        result[str(visit)] = torch.stack([
            torch.log1p(tensor(float(len(v)))), torch.log1p(u.sum()),
            (u[:, 1] == 0).to(torch.float64).mean()])
    return result


def rows(a):
    c = visit_context(a)
    keys = list(c)
    mapping = {v: i for i, v in enumerate(keys)}
    index = torch.tensor([mapping[str(v)] for v in a.local_visit], device=device(), dtype=torch.long)
    return torch.stack([c[v] for v in keys])[index]


def fit_scope(a):
    """Visit-balanced scale; content representatives average their four pre visits."""
    validate_frame(a)
    values = visit_context(a)
    visits = a[['content_token', 'local_visit']].drop_duplicates()
    require((visits.groupby('content_token').size() == 4).all(), 'Four pre visits per kernel content')
    contents = sorted(str(v) for v in visits.content_token.unique())
    ordered = []
    representatives = []
    for content in contents:
        vv = visits[visits.content_token.astype(str) == content].local_visit
        current = torch.stack([values[str(v)] for v in vv])
        ordered.append(current)
        representatives.append(current.mean(0))
    x = torch.cat(ordered)
    mean = x.mean(0)
    sd = (x - mean).square().mean(0).sqrt()
    scale = torch.where(sd < 1e-10, torch.ones_like(sd), sd)
    return dict(version=CONTEXT_VERSION, contents=contents, mean=mean, scale=scale,
                representatives=torch.stack(representatives), minimum=x.amin(0), maximum=x.amax(0),
                visits=len(visits), numeric_inputs=CONTEXT_NAMES)


def local_pool(scope, query_visit, K=K_CONTENTS):
    require(K == K_CONTENTS, 'CC1 fixed K=8; no adaptive donor count')
    require(len(scope['contents']) >= K, 'Insufficient distinct training donor contents')
    qc = visit_context(query_visit)
    require(len(qc) == 1, 'Local pool query must be one whole pre visit')
    q = next(iter(qc.values()))
    zq = (q - scope['mean']) / scope['scale']
    representatives = (scope['representatives'] - scope['mean']) / scope['scale']
    distance = (representatives - zq).square().sum(1)
    # Stable CUDA sort preserves the already opaque-token-sorted order at exact ties.
    order = torch.argsort(distance, stable=True)[:K]
    selected = [scope['contents'][int(i)] for i in order.cpu().tolist()]
    audit = dict(contents=selected, squared_distances=distance[order].cpu().tolist(),
                 query_context=q.cpu().tolist(), standardized_query=zq.cpu().tolist(),
                 below_training_range=(q < scope['minimum']).cpu().tolist(),
                 above_training_range=(q > scope['maximum']).cpu().tolist(), K=K,
                 content_mass=1.0/K, pre_visit_mass=0.25, context_version=CONTEXT_VERSION)
    return selected, audit
