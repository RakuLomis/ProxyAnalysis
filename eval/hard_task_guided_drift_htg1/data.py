"""HTG1 scoped META observations and exact four-slot classifier risk."""

from dataclasses import dataclass

import torch

from eval.paired_conditional_spectral_transport_pcst1 import common as c


SHORT = ('P', 'Perm')


def _read(desc, purpose):
    return c.auth_json(c.ROOT/c.canonical(desc['path']), desc['sha256'], purpose)


def _labels(frame, role):
    from eval.pseudo_target_rotation_ptv1.risk_math import LABELS

    return frame.label_id.map(dict(zip(LABELS, range(6))))


def read_meta(role, entries, prepared, *, device='cuda:0'):
    """Decode only typed source feedback after committing the exact hard materials."""
    import numpy as np
    import pyarrow.dataset as ds

    marker = _read(prepared, 'HTG1 accepted preparation before META feedback')
    c.require((c.ROOT/prepared['path']).is_relative_to(c.OUT) and marker['passed']
              and marker['stage'] == 'role-prepared' and marker['role_id'] == role['id']
              and marker['META_reads'] == 0 and role['level'] == role['kind'] == 'source'
              and role['excluded_deployment'] not in (role['target'], *role['sources'])
              and role['target'] == role['query_deployment']
              and set(role['train_contents']).isdisjoint(role['validation_contents']),
              'HTG1 actual target and held content excluded from numeric META training')
    c.verify_receipt(c.ROOT/prepared['path'])
    c.require(set(entries) == {'post', 'label'}, 'HTG1 only two legal feedback capabilities')

    def project(kind):
        from eval.pseudo_target_rotation_ptv1.risk_math import POS

        c.guard()
        item = entries[kind]
        name = c.canonical(item['path'])
        c.require(not any(route in name.lower() for route in ('/h-pre', '/h-post', '/h-label',
                     '/target-u', '/source-query-pre', '/kernels/')) and item['kind'] == 'source-query-'+kind,
                  'HTG1 closed source-only feedback path')
        meta = _read(dict(path=item['metadata_path'], sha256=item['metadata_sha256']),
                     'HTG1 certified META feedback sidecar')
        ident = item['source_id']
        want = [ident, *(POS if kind == 'post' else ('content_id', 'label_id', 'protocol', 'is_U'))]
        c.require(item['columns'] == want and meta['role_id'] == role['id'] and meta['kind'] == item['kind']
                  and meta['rows'] == 24 and meta['sha256'] == item['sha256']
                  and set(want) <= set(meta['columns']), 'HTG1 typed feedback metadata')
        path = c.checked(c.ROOT/name, item['sha256'], 'HTG1 permitted META '+kind)
        dataset = ds.dataset(str(path), format='parquet')
        if kind == 'post':
            forbidden = {'label_id', 'label', 'truth', 'true_class', 'y', 'is_U', 'content_id'}
            c.require(not forbidden.intersection(dataset.schema.names), 'HTG1 post feedback physically excludes labels')
            predicate = ds.field(ident).is_valid()
        else:
            predicate = (ds.field('content_id').isin(role['validation_contents']) &
                         (ds.field('protocol') == role['query_deployment']))
        frame = dataset.to_table(columns=want, filter=predicate).to_pandas().rename(columns={ident: 'visit_id'})
        c.require(len(frame) == 24 and frame.visit_id.is_unique and not frame.isna().any().any(),
                  'HTG1 exact 24 feedback rows')
        c.event(operation='HTG1_META_'+kind, role_id=role['id'], rows=len(frame), path=name,
                columns=want, proof=prepared, filtered_before_numeric_materialization=True,
                actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
        return frame

    from eval.pseudo_target_rotation_ptv1.risk_math import POS

    post, truth = project('post'), project('label')
    c.require(set(post.visit_id) == set(truth.visit_id), 'HTG1 feedback post/label visit membership')
    truth = truth.set_index('visit_id').loc[post.visit_id]
    y = _labels(truth, role)
    u = y.isin(role['missing'])
    c.require(set(truth.content_id) == set(role['validation_contents']) and
              truth.groupby('content_id').size().eq(4).all() and y.value_counts().reindex(range(6)).eq(4).all()
              and np.array_equal(truth.is_U.to_numpy(), u.to_numpy()) and int(u.sum()) == 8,
              'HTG1 matched six-class META feedback and original C/U status')
    x = torch.as_tensor(post[POS].to_numpy(np.float64), device=device)
    y = torch.as_tensor(y.to_numpy(np.int64), device=device)
    is_u = torch.as_tensor(u.to_numpy(bool), device=device)
    c.require(torch.isfinite(x).all(), 'HTG1 finite real query post')
    return dict(x=x, y=y, mass=torch.where(is_u, 1./16, 1./32).to(x.dtype), is_U=is_u)


def raw_z(frame):
    import numpy as np
    from eval.pseudo_target_rotation_ptv1.risk_math import POS

    return torch.as_tensor(frame[POS].to_numpy(np.float64), device='cuda:0')


@dataclass(frozen=True)
class ClassifierRisk:
    x: torch.Tensor
    y: torch.Tensor
    mass_before: torch.Tensor
    parent_mass: torch.Tensor
    mass_after: torch.Tensor
    mu: torch.Tensor
    scale: torch.Tensor

    def weights(self, probabilities):
        c.require(probabilities.shape == (len(self.parent_mass), 3), 'HTG1 full ordered parent probabilities')
        generated = self.parent_mass[:, None] * probabilities / 8.
        return torch.cat((self.mass_before, generated[..., None].expand(-1, -1, 8).reshape(-1), self.mass_after))

    def normalize_query(self, query):
        return dict(query, x=(query['x']-self.mu)/self.scale)


def risk(role, base, source_pre, keys, views):
    """Adapt only the synthetic slot's row count, preserving old source ordering and mass."""
    from eval.pseudo_target_rotation_ptv1 import risk_math as ptv

    pre = ptv._frame(role, source_pre, 'source', base.get('_canonical_order', False))
    parent_keys = pre.visit_token.astype(str).tolist()
    c.require(views.shape == (144, 3, 8, 167) and len(keys) == len(set(keys)) == 144
              and set(keys) == set(parent_keys), 'HTG1 exact source-pre identities and M24 material')
    lookup = {name: i for i, name in enumerate(keys)}
    order = torch.as_tensor([lookup[name] for name in parent_keys], device=views.device)
    mu, scale = base['mu'], base['scale']
    native = (views[order].reshape(-1, 167) - mu) / scale
    strong = base['canonical_S']
    before = torch.cat((strong['mass'][:144], .9*strong['mass'][144:288]))
    parent_mass, pre_y = ptv.weights(pre, base['cp'], role['missing'], device=views.device)
    parent_mass = .1*parent_mass[:144]
    c.require(abs(float(parent_mass.sum()) - 1/30) < 1e-12, 'HTG1 total synthetic parent mass')
    x = torch.cat((strong['x'][:288], native, strong['x'][288:]))
    y = torch.cat((strong['y'][:288], pre_y[:144].repeat_interleave(24), strong['y'][288:]))
    c.require(x.shape == (3792, 167) and len(y) == len(x) and torch.isfinite(x).all(),
              'HTG1 full real and hard-synthetic risk shape')
    return (ClassifierRisk(x, y, before, parent_mass,
                           strong['mass'][288:], mu, scale), order)
