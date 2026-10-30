"""Closed MPB1-H1 outer training reader and original L-P risk replay.

Only registered training tensors, original source M8 views, and an explicit
four-column source-pre identity projection are exposed. There is no model
loader, native-table route, H/query route, kernel adapter or generation call.
Pandas and Arrow are imported before Torch in the lazy numerical runtime.
"""
from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path

META = ['visit_token', 'protocol', 'content_id', 'label_id']
POS = ['Z167-POS_x%03d' % i for i in range(167)]
LABELS = ['bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback']
_RUNTIME = None


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MPB1-H1 TrainingReader: ' + message)


def _runtime():
    global _RUNTIME
    if _RUNTIME is None:
        import numpy as np
        import pandas as pd
        import pyarrow.dataset as ds
        import torch
        _RUNTIME = (np, pd, ds, torch)
    return _RUNTIME


def _fs(path):
    value = str(Path(path).absolute())
    if os.name == 'nt' and not value.startswith('\\\\?\\'):
        value = '\\\\?\\UNC\\' + value[2:] if value.startswith('\\\\') else '\\\\?\\' + value
    return Path(value)


def _task(role):
    require(isinstance(role, dict) and role.get('kind') == 'outer' and
            len(role.get('sources', [])) == len(set(role.get('sources', []))) == 3 and
            role.get('target') not in role.get('sources', []) and
            len(role.get('train_contents', [])) == 24 and len(role.get('C_contents', [])) == 16 and
            len(role.get('U_contents', [])) == 8 and len(role.get('validation_contents', [])) == 6 and
            len(set(role.get('missing', []))) == 2 and
            set(role['C_contents']).isdisjoint(role['U_contents']) and
            set(role['C_contents']) | set(role['U_contents']) == set(role['train_contents']) and
            set(role['train_contents']).isdisjoint(role['validation_contents']),
            'original outer registry scope required')


def fingerprint(data, mu, scale, t, shape_dtype=True):
    """Original CC1/PQ2 five tensor fingerprint; GBD/MGD omits shape/dtype."""
    result = hashlib.sha256()
    for name, value in [('x', data['x']), ('y', data['y']), ('mass', data['mass']),
                        ('mu', mu), ('scale', scale)]:
        array = value.detach().cpu().contiguous().numpy()
        result.update(name.encode())
        if shape_dtype:
            result.update(str((array.shape, str(array.dtype))).encode())
        result.update(array.tobytes())
    result.update(str(float(t)).encode())
    return result.hexdigest()


def _quality(data, rows):
    np, pd, ds, torch = _runtime()
    x, y, mass = (data[k] for k in ('x', 'y', 'mass'))
    require(x.is_cuda and x.dtype == torch.float64 and tuple(x.shape) == (rows, 167) and
            y.is_cuda and y.dtype == torch.long and tuple(y.shape) == (rows,) and
            mass.is_cuda and mass.dtype == torch.float64 and tuple(mass.shape) == (rows,) and
            bool(torch.isfinite(x).all()) and bool(torch.isfinite(mass).all()) and
            bool((mass > 0).all()) and bool(((y >= 0) & (y < 6)).all()),
            'finite CUDA64 training matrix/labels/mass shape')
    total = abs(float(mass.sum()) - 1.)
    class_mass = torch.nn.functional.one_hot(y, 6).to(mass.dtype).T @ mass
    error = float((class_mass - 1/6).abs().max())
    require(total < 1e-12 and error < 1e-12, 'original total and six-class risk quality')
    return dict(rows=rows, total_mass_error=total, class_mass_error=error)


def _build_lp(role, strong, pre, views, mu, scale):
    """Pure replay of original CC-P-V slots using only supplied legal values."""
    np, pd, ds, torch = _runtime()
    _task(role)
    require(len(pre) == 288 and pre.visit_token.is_unique and set(META) <= set(pre) and
            len(views) == 2304 and set(META + ['view'] + POS) <= set(views),
            'original source-pre metadata and full M8 schema')
    require(set(pre.protocol) == set(role['sources']) and
            set(pre.content_id) == set(role['train_contents']) and
            pre.groupby(['protocol', 'content_id']).size().eq(4).all() and
            set(pre.label_id) == set(LABELS) and
            not views.duplicated(['visit_token', 'view']).any() and
            set(views.visit_token) == set(pre.visit_token) and set(views.view) == set(range(8)),
            'complete original source-only parents and views')
    keys = pd.MultiIndex.from_arrays([np.repeat(pre.visit_token.to_numpy(), 8),
                                     np.tile(np.arange(8), len(pre))], names=['visit_token', 'view'])
    ordered = views.set_index(['visit_token', 'view']).loc[keys].reset_index()
    for key in ('protocol', 'content_id', 'label_id'):
        require(np.array_equal(ordered[key].to_numpy(), np.repeat(pre[key].to_numpy(), 8)),
                'original pre/generated lineage changed ' + key)
    require(np.isfinite(ordered[POS].to_numpy(float)).all(), 'finite original raw M8')
    py = pre.label_id.map(dict(zip(LABELS, range(6)))).to_numpy(int)
    require(pre.groupby(['protocol', 'label_id']).size().eq(16).all(),
            'each source business has four contents and four repeats')
    wp = np.empty(288, dtype=np.float64)
    for label in range(6):
        share = 1. if label in role['missing'] else .5
        for protocol in sorted(role['sources']):
            ix = np.flatnonzero((py == label) & pre.protocol.eq(protocol).to_numpy())
            require(len(ix) == 16, 'source-pre complete class/protocol mass')
            wp[ix] = share/(6*3*len(ix)*2)
    device = strong['x'].device
    gx = (torch.as_tensor(ordered[POS].to_numpy(dtype=np.float64), device=device) - mu) / scale
    generated_y = torch.as_tensor(py, device=device, dtype=torch.long).repeat_interleave(8)
    generated_mass = (.1*torch.as_tensor(wp, device=device)/8).repeat_interleave(8)
    result = dict(x=torch.cat([strong['x'][:288], strong['x'][288:576], gx, strong['x'][576:]]),
                  y=torch.cat([strong['y'][:288], strong['y'][288:576], generated_y, strong['y'][576:]]),
                  mass=torch.cat([strong['mass'][:288], .9*strong['mass'][288:576],
                                  generated_mass, strong['mass'][576:]]),
                  mu=mu, scale=scale, t=float(role['ptp_t']), members=[])
    quality = _quality(result, 2944)
    result['training_fingerprint'] = fingerprint(result, mu, scale, result['t'])
    result['fixed4_fingerprint'] = fingerprint(result, mu, scale, 4.)
    result['audit'] = dict(passed=True, **quality, source_pre_numeric_columns=[],
        source_M8_rows=2304, source_parents=288, C_rows=64, original_pre_row_order=True,
        beta=.1, old_generator_called=False, new_coral_fit=False,
        H_reads=0, target_U_training_numeric_reads=0)
    return result


class TrainingReader:
    """The only public data operation is load_role(registered_outer_role)."""
    def __init__(self, root, cfg, guard, log):
        require(callable(guard) and callable(log), 'explicit budget and audit hooks required')
        self._root = Path(root).resolve()
        self._guard, self._log = guard, log
        self._roles = {v['id']: deepcopy(v) for v in cfg['roles']}
        self._entries = deepcopy(cfg['entries'])
        require(len(self._roles) == len(self._entries) == 60 and
                set(self._roles) == set(self._entries), 'exact closed sixty-role registry')
        # Deliberately do not retain cfg.fixed, query_entries, roots or readers.
        self._cache = OrderedDict()
        for role in self._roles.values():
            _task(role)

    def _path(self, key):
        require(isinstance(key, str) and not Path(key).is_absolute() and '..' not in Path(key).parts,
                'canonical registered training path')
        denied = ('/H-', '/H_', '/source-query', '/heldout/', '/predictions/', '/scored/',
                  '/target-U', 'paired-flow-features', '/kernels/', '/kernel/')
        require(not any(v.lower() in key.lower() for v in denied), 'forbidden data route')
        path = self._root/key
        require(path.resolve().is_relative_to(self._root), 'training path escapes workspace')
        return path

    def _verify(self, key, expected):
        self._guard()
        require(isinstance(expected, str) and len(expected) == 64 and
                all(ch in '0123456789abcdef' for ch in expected), 'explicit certified digest required')
        result = hashlib.sha256()
        path = self._path(key)
        with _fs(path).open('rb') as handle:
            for block in iter(lambda: handle.read(1024*1024), b''):
                self._guard(); result.update(block)
        require(result.hexdigest() == expected, 'registered training SHA mismatch ' + key)
        return path

    def _metadata(self, key, expected):
        path = self._verify(key, expected)
        require(path.suffix == '.json', 'metadata JSON capability required')
        self._log(operation='H1_training_metadata', path=key, sha256=expected,
                  numeric=False, numerical=False, data_scope='training-metadata')
        return json.loads(_fs(path).read_text(encoding='utf-8-sig'))

    def _payload(self, descriptor, role):
        np, pd, ds, torch = _runtime()
        side = self._metadata(descriptor['metadata_path'], descriptor['metadata_sha256'])
        receipt = self._metadata(descriptor['complete'], descriptor['complete_sha256'])
        require(receipt['passed'] is True and receipt['role_id'] == role['id'] and
                side['role_id'] == role['id'] and side['sha256'] == descriptor['sha256'] and
                receipt['files'][descriptor['path']] == descriptor['sha256'] and
                receipt['files'][descriptor['metadata_path']] == descriptor['metadata_sha256'],
                'direct completed training tensor membership')
        path = self._verify(descriptor['path'], descriptor['sha256'])
        require(path.suffix == '.pt' and '/materials/' in descriptor['path'], 'training tensor-only capability')
        self._guard(); value = torch.load(_fs(path), map_location='cuda:0', weights_only=True); self._guard()
        self._log(operation='H1_training_tensor', role_id=role['id'], path=descriptor['path'],
                  sha256=descriptor['sha256'], numeric=True, numerical=True,
                  data_scope='legal-training', H_reads=0, target_U_training_reads=0)
        return value

    def _frame(self, descriptor, role, identity_only):
        np, pd, ds, torch = _runtime()
        side = self._metadata(descriptor['metadata_path'], descriptor['metadata_sha256'])
        require(side['sha256'] == descriptor['sha256'], 'Arrow payload and original sidecar digest')
        columns = META if identity_only else META + ['view'] + POS
        require(descriptor['columns'] == columns, 'fixed minimal Arrow column capability')
        if identity_only:
            require(side['role_id'] == role['id'] and side['kind'] == 'source-pre',
                    'identity-only source-pre producer')
        else:
            require(side['task_id'] == role['id'] and side['method'] == 'CC-P-V' and side['M'] == 8,
                    'original P M8 producer')
        path = self._verify(descriptor['path'], descriptor['sha256'])
        # The single-file scan retains original row order; filtering occurs in
        # Arrow before only the authorized columns are materialized.
        scope = ds.field('content_id').isin(role['train_contents']) & ds.field('protocol').isin(role['sources'])
        self._guard()
        frame = ds.dataset(str(_fs(path))).to_table(columns=columns, filter=scope).to_pandas()
        self._guard()
        require(len(frame) == descriptor['expected_rows'] and set(frame.content_id) == set(role['train_contents'])
                and set(frame.protocol) == set(role['sources']) and not frame[columns].isna().any().any(),
                'source-only filtered Arrow membership')
        self._log(operation='H1_source_identity_projection' if identity_only else 'H1_original_source_M8',
            role_id=role['id'], path=descriptor['path'], sha256=descriptor['sha256'], columns=columns,
            rows=len(frame), filter_contents=role['train_contents'], filter_protocols=role['sources'],
            numeric_columns=[] if identity_only else POS, filtered_before_materialization=True,
            numeric=not identity_only, numerical=not identity_only,
            data_scope='source-pre-identity' if identity_only else 'legal-training',
            original_row_order_preserved=True, H_reads=0, target_U_training_reads=0)
        return frame

    def load_role(self, role):
        self._guard(); _task(role)
        rid = role['id']
        require(rid in self._roles and role == self._roles[rid], 'caller changed registered outer role')
        if rid in self._cache:
            self._cache.move_to_end(rid)
            return self._cache[rid]
        np, pd, ds, torch = _runtime()
        require(torch.cuda.is_available(), 'CUDA required, no CPU numerical fallback')
        e = self._entries[rid]
        bundle = self._payload(e['material_bundle'], role)
        gbd = self._payload(e['gbd_bundle'], role)
        strong = self._payload(e['strong_bundle'], role)
        require(bundle['role_id'] == gbd['role_id'] == rid and
                float(bundle['t']) == float(gbd['t']) == float(role['ptp_t']) == float(e['legacy_t']),
                'original coordinate and historical regularization identities')
        mu, scale = bundle['mu'], bundle['scale']
        require(tuple(mu.shape) == tuple(scale.shape) == (167,) and mu.is_cuda and scale.is_cuda and
                mu.dtype == scale.dtype == torch.float64 and bool(torch.isfinite(mu).all()) and
                bool(torch.isfinite(scale).all()) and bool((scale > 0).all()) and
                torch.equal(mu, gbd['mu']) and torch.equal(scale, gbd['scale']) and
                torch.equal(mu, strong['mu']) and torch.equal(scale, strong['scale']),
                'exact common historical post coordinate')
        data = {name: bundle['datasets'][name] for name in ('RR', 'RP', 'RG')}
        data['S'] = strong
        require(fingerprint(strong,mu,scale,float(role['ptp_t']),False) ==
                e['strong_bundle']['producer_material_fingerprint'] == strong['fingerprint'],
                'certified PSD S training-material fingerprint, not original checkpoint fingerprint')
        quality = {}
        for name, rows in [('RR',160), ('RP',832), ('RG',832), ('S',640)]:
            d = data[name]; quality[name] = _quality(d, rows)
            require(len(d.get('members', [])) == rows, 'original row metadata retained ' + name)
            if name != 'S':
                require(fingerprint(d, mu, scale, float(role['ptp_t']), False) ==
                        bundle['fingerprints'][name] == d['fingerprint'],
                        'MGD original ordered training fingerprint ' + name)
            require(bool(torch.isin(d['y'][:64], torch.tensor(role['missing'],device=mu.device)).logical_not().all())
                    if name != 'S' else True, 'real target C64 prefix')
        for name in ('RP','RG'):
            require(all(torch.equal(data[name][key][:64], data['RR'][key][:64]) for key in ('x','y','mass')),
                    'original C64 exact identity across RR/P/G')
        require(torch.equal(strong['x'][-64:],data['RR']['x'][:64]) and
                torch.equal(strong['y'][-64:],data['RR']['y'][:64]) and
                torch.equal(2*strong['mass'][-64:],data['RR']['mass'][:64]),
                'S and RR target C64 exact values and prescribed quality')
        pre = self._frame(e['source_pre_identity'], role, True)
        views = self._frame(e['P_views'], role, False)
        lp = _build_lp(role, strong, pre, views, mu, scale)
        require(lp['training_fingerprint'] == e['legacy']['L-P']['training_fingerprint'],
                '2944-row exact original CC1 L-P five-tensor fingerprint')
        value = dict(role_id=rid, datasets=data, lp=lp, mu=mu, scale=scale,
            legacy_t=float(role['ptp_t']), fixed_t=4., legacy=deepcopy(e['legacy']),
            legacy_s_fingerprint=fingerprint(strong,mu,scale,float(role['ptp_t'])),
            s_fixed4_fingerprint=fingerprint(strong,mu,scale,4.),
            audit=dict(passed=True, quality=quality, lp=lp['audit'], H_reads=0,
                       target_U_training_numeric_reads=0, source_pre_numeric_reads=0,
                       new_generation=0, new_coral_fit=0, original_coordinates_exact=True))
        self._cache[rid] = value
        while len(self._cache) > 2:
            self._cache.popitem(last=False)
        return value


def synthetic():
    """No-file full-shape original L-P slot/order/quality acceptance."""
    np, pd, ds, torch = _runtime()
    require(torch.cuda.is_available(), 'CUDA synthetic requires registered execution device')
    records = []
    for protocol in ('a','b','c'):
        for label in range(6):
            for content in range(4):
                for repeat in range(4):
                    records.append(dict(visit_token=f'{protocol}/{label}/{content}/{repeat}', protocol=protocol,
                        content_id=f'{label}/{content}',label_id=LABELS[label]))
    pre = pd.DataFrame(records).iloc[::-1].reset_index(drop=True)
    contents = [f'{label}/{i}' for label in range(6) for i in range(4)]
    missing = [1,5]
    role = dict(id='synthetic',kind='outer',sources=['a','b','c'],target='d',missing=missing,ptp_t=1.,
        train_contents=contents,C_contents=[v for v in contents if int(v.split('/')[0]) not in missing],
        U_contents=[v for v in contents if int(v.split('/')[0]) in missing],validation_contents=['q'+str(i) for i in range(6)])
    labels = torch.tensor([LABELS.index(row['label_id']) for row in records],device='cuda:0',dtype=torch.long)
    weights = torch.tensor([(1. if int(y) in missing else .5)/(6*3*16*2)
                            for y in labels.cpu().tolist()],device='cuda:0',dtype=torch.float64)
    cy = torch.tensor([k for k in range(6) if k not in missing for _ in range(16)],device='cuda:0')
    values = torch.arange(640*167,device='cuda:0',dtype=torch.float64).reshape(640,167)/100000.
    strong = dict(x=values,y=torch.cat([labels,labels,cy]),
                  mass=torch.cat([weights,weights,torch.full((64,),1/192,device='cuda:0',dtype=torch.float64)]))
    raw = []
    for index, row in pre.iterrows():
        for view in range(8):
            raw.append(dict(**row.to_dict(),view=view,**dict(zip(POS,[index*.001+view*.01+i*.0001 for i in range(167)]))))
    views = pd.DataFrame(raw).iloc[::-1].reset_index(drop=True)
    mu = torch.zeros(167,device='cuda:0',dtype=torch.float64)
    scale = torch.ones_like(mu)
    result = _build_lp(role,strong,pre,views,mu,scale)
    require(float(result['x'][576,0]) == 0. and float(result['x'][583,0]) == .07,
            'original pre ordering and within-parent 0..7 order recovered')
    require(abs(float(result['mass'][288:576].sum()- .9*strong['mass'][288:576].sum())) < 1e-12,
            'CORAL slot retains original .9 quality')
    require(result['training_fingerprint'] != result['fixed4_fingerprint'],
            'identical training values retain distinct original-t/fixed4 fingerprints')
    public = {name for name in vars(TrainingReader) if not name.startswith('_')}
    require(public == {'load_role'}, 'no model/query/native/pre-numeric public capability')
    bad = views.copy(); bad.loc[0,'view'] = 99
    try:
        _build_lp(role,strong,pre,bad,mu,scale)
    except RuntimeError:
        denied = True
    else:
        denied = False
    require(denied, 'malformed original view IDs rejected')
    return dict(passed=True, rows=2944, source_identity_rows=288, original_M8_rows=2304,
                CUDA=True, dtype='float64', public_capabilities=sorted(public),
                invalid_view_rejected=True, real_numeric_reads=0, model_loads=0, H_reads=0)
