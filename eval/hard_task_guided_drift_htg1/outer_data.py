"""Outer training-only reader and original strong-risk replay for HTG1."""

from copy import deepcopy
from hashlib import sha256

from . import inventory as inv


c = inv.c
ATOMIC = tuple(f'{name}_{direction}' for name in ('W', 'P', 'U', 'E', 'R_unique', 'R_packet')
               for direction in ('up', 'down'))
IDENTITY = ['visit_token', 'protocol', 'content_id', 'label_id']
PAIR_ID = ['content_token', 'local_visit']
LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')
LABEL_INDEX = dict(zip(LABELS, range(6)))
SUMMARY_NAMES = {'source-pre', 'source-post', 'C-post'}
PQ2 = c.ROOT/'outputs/protocol-positive-quantile-drift-20261019/run-01'


def _require(condition, reason):
    c.require(condition, 'HTG1 outer training: ' + reason)


def _token(content):
    return sha256(('pq-content:' + str(content)).encode()).hexdigest()


def _read(desc, purpose):
    return c.auth_json(c.ROOT/c.canonical(desc['path']), desc['sha256'], 'HTG1 outer ' + purpose)


def _receipt(desc, stage):
    path = c.ROOT/c.canonical(desc['path'])
    _require(path.is_relative_to(c.OUT) and path.suffix == '.json', 'own namespace current-stage receipt')
    seal = _read(desc, stage)
    _require(seal['passed'] is True and seal['experiment'] == 'HTG1' and seal['stage'] == stage,
             'accepted own experiment and exact stage')
    return seal, path


def _cohort(frame, protocols, contents):
    visits = frame[IDENTITY].drop_duplicates()
    _require(not visits.isna().any().any() and visits.visit_token.is_unique
             and set(visits.protocol) == set(protocols) and set(visits.content_id) == set(contents)
             and set(visits.label_id) <= set(LABELS)
             and len(visits) == 4*len(protocols)*len(contents)
             and visits.groupby(['protocol', 'content_id'], observed=True).size().eq(4).all(),
             'exact whole source or target-C visit cohort')
    return visits


def _weights(source, target, role, device):
    """Original CC1 per-source, per-business X/A/T mass."""
    import numpy as np
    import torch

    ys = source.label_id.map(LABEL_INDEX).to_numpy(np.int64)
    yc = target.label_id.map(LABEL_INDEX).to_numpy(np.int64)
    wm, wc = np.zeros(len(source)), np.zeros(len(target))
    _require(len(source) == 288 and len(target) == 64 and len(role['sources']) == 3,
             'outer source and target-C risk row counts')
    for y in range(6):
        share = 1. if y in role['missing'] else .5
        for deployment in sorted(role['sources']):
            index = np.flatnonzero((ys == y) & source.protocol.eq(deployment).to_numpy())
            _require(len(index) == 16, 'four repeats on each of four source contents per class')
            wm[index] = share / (6 * len(role['sources']) * len(index) * 2)
        idx = np.flatnonzero(yc == y)
        _require(len(idx) == (0 if y in role['missing'] else 16), 'target-C contains covered businesses only')
        if len(idx):
            wc[idx] = .5 / (6 * len(idx))
    return (torch.as_tensor(np.r_[wm, wm, wc], device=device, dtype=torch.float64),
            torch.as_tensor(np.r_[ys, ys, yc], device=device, dtype=torch.long))


class OuterReader:
    """Read only independently sealed training and typed target-C diagnostics."""

    def __init__(self, book, policy_seal):
        seal, path = _receipt(policy_seal, 'HTG1-meta-policies-complete')
        _require(seal['groups'] == 20 and seal['outer_training_authorized'] is True
                 and seal['actual_H_reads'] == 0,
                 'all group policies are sealed with H and target U closed')
        policies = c.bound(seal, path.with_name('policies.json'), 'HTG1 outer policies')
        _require(set(policies['groups']) == set(book['policy_groups']) and policies['access']['passed']
                 and all(policies['access'][key] == 0 for key in ('actual_H_reads', 'query_pre_reads',
                                                                'target_U_training_numeric_reads')),
                 'exact 20 inherited fold/deployment groups with prohibited reads at zero')
        self.policy_seal = deepcopy(policy_seal)
        self._roles = deepcopy(book['outer_roles'])
        self._scopes = deepcopy(book['outer_kernel_scopes'])
        self._strong = {rid: deepcopy(book['mur_inventory']['entries'][rid]['core']['strong_bundle'])
                        for rid in self._roles}

        source = book['mur_inventory']['native']
        cc = _read(dict(path=source['cc1_contract'], sha256=source['cc1_contract_sha256']),
                   'CC1 fixed original PQ2 package authority')
        original = {role['id']: role for role in cc['roles']}
        _require(len(self._roles) == 60 and set(original) == set(self._roles)
                 and cc['H_pre_allowed'] is False and cc['target_U_training_allowed'] is False,
                 'same completed CC1 outer membership and prohibited data settings')
        for rid, role in self._roles.items():
            _require(all(role[k] == original[rid][k] for k in ('target', 'sources', 'train_contents',
                     'C_contents', 'U_contents', 'validation_contents', 'missing')),
                     'outer scope is identical to original PQ2 package producer')
        self._fixed = cc['fixed']

    def _scope(self, role):
        c.guard()
        _require(self._roles.get(role['id']) == role, 'only exact registered outer roles')
        inv._members(role, source=False)
        return self._scopes[role['id']]

    def _project(self, role, name, columns, predicate, purpose):
        import numpy as np
        import pyarrow.dataset as ds

        path = PQ2/'packages'/c.canonical(role['id'])/(name + '.parquet')
        md_path = path.with_suffix('.package.json')
        p_rel, md_rel = c.rel(path), c.rel(md_path)
        digest = self._fixed[p_rel]
        md = _read(dict(path=md_rel, sha256=self._fixed[md_rel]), name + ' sidecar')
        _require(md['role_id'] == role['id'] and md['kind'] == name and md['sha256'] == digest
                 and set(columns) <= set(md['columns']), 'original sidecar and typed projection')
        checked = c.checked(path, digest, 'HTG1 outer certified PQ2 training bytes')
        dataset = ds.dataset(str(checked), format='parquet')
        _require(list(dataset.schema.names) == md['columns'] and dataset.count_rows() == md['rows'],
                 'original package schema and row count')
        c.guard()
        frame = dataset.to_table(columns=columns, filter=predicate).to_pandas()
        c.guard()
        atoms = [key for key in columns if key not in (*IDENTITY, *PAIR_ID)]
        _require(len(frame) > 0 and not frame.isna().any().any()
                 and np.isfinite(frame[atoms].to_numpy(np.float64)).all(), 'finite authorized outer projection')
        c.event(operation='HTG1_outer_training_projection', role_id=role['id'], package=name,
                path=p_rel, purpose=purpose, columns=columns, rows=len(frame), numerical=True,
                policy_seal=self.policy_seal, filtered_before_numeric_materialization=True,
                actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
        return frame

    def package(self, role, name):
        import pyarrow.dataset as ds

        self._scope(role)
        _require(name in SUMMARY_NAMES, 'pre/post/C summary capabilities only')
        protocols, contents = ([role['target']], role['C_contents']) if name == 'C-post' else (
            role['sources'], role['train_contents'])
        frame = self._project(role, name, [*IDENTITY, *inv.POS],
                              ds.field('protocol').isin(protocols) & ds.field('content_id').isin(contents),
                              'legal-train-Z167')
        _require(len(_cohort(frame, protocols, contents)) == len(frame), 'one summary per training visit')
        return frame

    def source_atomic(self, role):
        import pyarrow.dataset as ds

        self._scope(role)
        protocols, contents = role['sources'], role['train_contents']
        frame = self._project(role, 'source-pre-flow', [*IDENTITY, *ATOMIC],
                              ds.field('protocol').isin(protocols) & ds.field('content_id').isin(contents),
                              'legal-source-pre-atom-generator-query')
        _cohort(frame, protocols, contents)
        frame['local_visit'] = frame.visit_token.astype(str)
        frame['content_token'] = frame.content_id.map(_token)
        return frame

    def _paired(self, role, contents, sides, purpose):
        import pyarrow.dataset as ds

        tokens = {_token(value) for value in contents}
        fields = [*PAIR_ID, *(f'{side}_{atom}' for side in sides for atom in ATOMIC)]
        frame = self._project(role, 'C-paired', fields, ds.field('content_token').isin(sorted(tokens)), purpose)
        visits = frame[PAIR_ID].drop_duplicates()
        _require(visits.local_visit.is_unique and set(visits.content_token) == tokens
                 and len(visits) == 4*len(tokens)
                 and visits.groupby('content_token', observed=True).size().eq(4).all(),
                 'exact complete legal C contents and side-local visit identity')
        result = []
        for side in sides:
            selected = frame[[*PAIR_ID, *(f'{side}_{atom}' for atom in ATOMIC)]].copy()
            selected.columns = [*PAIR_ID, *ATOMIC]
            result.append(selected)
        return tuple(result)

    def target_atomic(self, role, kind='P', contents=None):
        spec = self._scope(role)
        selection = role['C_contents'] if contents is None else contents
        _require(kind == 'P' and (list(selection) == spec['C16']['train']
                 or set(selection) == set(spec['C16']['train']) and len(selection) == 16
                 or 'C12' in spec and list(selection) == spec['C12']['train']),
                 'only exact C16 or fixed diagnostic C12 pre/post pair input')
        return self._paired(role, selection, ('pre', 'post'), 'legal-target-C-fitting-atoms')

    def target_pre(self, role, contents):
        spec = self._scope(role).get('C12')
        _require(spec is not None and list(contents) == spec['held'], 'only registered physical C4 pre')
        return self._paired(role, contents, ('pre',), 'pre-only-physical-C4')[0]

    def held_post(self, role, contents, forecast_receipt, pre_frame):
        from eval.paired_conditional_spectral_transport_pcst1.pilot import _tensor_hash

        import numpy as np
        import torch

        spec = self._scope(role).get('C12')
        _require(spec is not None and list(contents) == spec['held'], 'only registered physical C4 post')
        seal, path = _receipt(forecast_receipt, 'HTG1-outer-physical-forecast')
        proof = c.bound(seal, path.with_name('physical-forecast.json'), 'HTG1 held-C4 post authorization')
        _require(seal['truth_decoded'] is False and proof['truth_decoded'] is False
                 and seal['role_id'] == proof['role_id'] == role['id']
                 and proof['held'] == spec['held'] and proof['train'] == spec['train']
                 and proof['policy_seal'] == self.policy_seal and proof['forecast_sha256']
                 and set(proof['forecast_sha256']) == {'Phys-P', 'Task-P', 'Phys-Perm', 'Task-Perm'}
                 and seal['files'][proof['payload']['path']] == proof['payload']['sha256']
                 and proof['pre_sha256'] == _tensor_hash(
                    torch.as_tensor(pre_frame[list(ATOMIC)].to_numpy(np.float64))),
                 'committed hard output and exact frozen held-pre before held C4 post')
        c.verify_receipt(path)
        c.event(operation='HTG1_outer_physical_truth_release', role_id=role['id'], receipt=forecast_receipt,
                actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
        post, = self._paired(role, contents, ('post',), 'sealed-physical-C4-truth')
        _require(pre_frame[PAIR_ID].equals(post[PAIR_ID]), 'exact held C4 connection row alignment')
        return post

    def baseline(self, role, source_post, target_post):
        """Open only the sealed X/A/T tensor, preserving the archived A and coordinates exactly."""
        import torch

        from .data import raw_z

        self._scope(role)
        _cohort(source_post, role['sources'], role['train_contents'])
        _cohort(target_post, [role['target']], role['C_contents'])
        item = self._strong[role['id']]
        marker = _read(dict(path=item['complete'], sha256=item['complete_sha256']), 'PSD1 strong-risk receipt')
        md_path = c.ROOT/c.canonical(item['path'])
        info = c.bound(marker, md_path.with_suffix('.json'), 'HTG1 original strong material metadata')
        _require(marker['passed'] is True and marker['role_id'] == info['role_id'] == role['id']
                 and info['material'] == 'S' and info['new_generation'] == 0
                 and info['sha256'] == marker['files'][item['path']] == item['sha256'],
                 'sealed PSD1 real-only X/A/T tensor for exact role')
        src = c.checked(md_path, item['sha256'], 'HTG1 original outer strong material only')
        value = torch.load(src, map_location='cuda:0', weights_only=True)
        c.event(operation='HTG1_outer_strong_replay', role_id=role['id'], path=item['path'],
                numerical=True, H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
        x, y, mass, mu, scale = (value[key] for key in ('x', 'y', 'mass', 'mu', 'scale'))
        _require(x.shape == (640, 167) and y.shape == mass.shape == (640,)
                 and mu.shape == scale.shape == (167,) and x.dtype == torch.float64
                 and torch.isfinite(x).all() and torch.isfinite(mu).all() and torch.isfinite(scale).all()
                 and (scale > 0).all(), 'complete finite original X/A/T model coordinates')
        source, target = raw_z(source_post), raw_z(target_post)
        truth = torch.cat((source, target))
        sd = truth.std(0, unbiased=False)
        restored = torch.where(sd <= 1e-12, 1., sd)
        expected_mass, expected_y = _weights(source_post, target_post, role, x.device)
        _require(torch.allclose(mu, truth.mean(0), atol=1e-12, rtol=1e-12)
                 and torch.allclose(scale, restored, atol=1e-12, rtol=1e-12)
                 and torch.allclose(x[:288], (source-mu)/scale, atol=1e-12, rtol=1e-12)
                 and torch.allclose(x[576:], (target-mu)/scale, atol=1e-12, rtol=1e-12)
                 and torch.equal(y, expected_y) and torch.equal(mass, expected_mass),
                 'sealed source/C order, original fitted coordinates and exact risk mass replay')
        return dict(canonical_S=dict(x=x, y=y, mass=mass), source=source_post, cp=target_post,
                    mu=mu, scale=scale)


def risk(role, base, source_pre, keys, views):
    """Assemble the outer M24 risk with original X/A/T and fixed parent/label mass."""
    import torch

    from .data import ClassifierRisk

    roster = _cohort(source_pre, role['sources'], role['train_contents'])
    _require(len(roster) == len(source_pre) and roster.visit_token.tolist() == source_pre.visit_token.tolist()
             and views.shape == (288, 3, 8, 167) and views.is_cuda and views.dtype == torch.float64,
             'exact side-local source pre parents and M24 CUDA hard bank')
    parent_keys = source_pre.visit_token.astype(str).tolist()
    _require(len(set(keys)) == len(keys) == 288 and set(keys) == set(parent_keys),
             'original source-pre order via exact parent identity')
    lookup = {key: i for i, key in enumerate(keys)}
    order = torch.as_tensor([lookup[key] for key in parent_keys], dtype=torch.long, device=views.device)
    strong, mu, scale = base['canonical_S'], base['mu'], base['scale']
    m, py = _weights(source_pre, base['cp'], role, views.device)
    pm = .1*m[:288]
    x = torch.cat((strong['x'][:576], (views[order].reshape(-1, 167)-mu)/scale, strong['x'][576:]))
    y = torch.cat((strong['y'][:576], py[:288].repeat_interleave(24), strong['y'][576:]))
    before = torch.cat((strong['mass'][:288], .9*strong['mass'][288:576]))
    result = ClassifierRisk(x, y, before, pm, strong['mass'][576:], mu, scale)
    _require(x.shape == (7552, 167) and torch.isfinite(x).all() and abs(float(pm.sum())-1/30) < 1e-12,
             'outer M24 risk and original generated-slot total mass')
    return result, order
