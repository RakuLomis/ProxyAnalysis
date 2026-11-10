"""PCST1 ordered parent indexing and hard-decoded CUDA aggregation."""
from dataclasses import dataclass
import hashlib

import numpy as np
import torch

from . import common as c, spectrum, transport


ATOMIC = tuple(f'{feature}_{direction}' for feature in ('W', 'P', 'U', 'E', 'R_unique', 'R_packet')
               for direction in ('up', 'down'))


@dataclass(frozen=True)
class Parents:
    values: torch.Tensor
    encoded: torch.Tensor
    parent: torch.Tensor
    parent_content: torch.Tensor
    keys: tuple
    groups: tuple
    context: torch.Tensor


def grouped(frame, codec):
    """Preserve atom order; derive stable visit/content indices without positional joins."""
    c.require(len(frame) and {'local_visit', 'content_token', *ATOMIC} <= set(frame.columns),
              'closed atom/parent schema')
    local = frame['local_visit'].astype(str)
    content = frame['content_token'].astype(str)
    visits = frame[['local_visit', 'content_token']].astype(str).drop_duplicates()
    c.require(visits.local_visit.is_unique, 'exactly one content per atom parent')
    visits = visits.set_index('local_visit').sort_index()
    keys = tuple(visits.index)
    lookup = {key: k for k, key in enumerate(keys)}
    parent = torch.as_tensor(local.map(lookup).to_numpy(np.int64), device='cuda', dtype=torch.long)
    contents = sorted(set(content))
    content_index = {key: k for k, key in enumerate(contents)}
    parent_content = torch.as_tensor(visits.content_token.map(content_index).to_numpy(np.int64),
                                     device='cuda', dtype=torch.long)
    values = torch.as_tensor(frame[list(ATOMIC)].to_numpy(np.float64), device='cuda', dtype=torch.float64)
    groups = tuple(torch.as_tensor(positions, dtype=torch.long, device='cuda')
                   for positions in frame.assign(local_visit=local).groupby('local_visit', sort=True).indices.values())
    encoded = codec.encode(values)
    context = transport.context_from_atoms(values, parent, parents=len(keys))
    return Parents(values, encoded, parent, parent_content, keys, groups, context)


def paired(pre_frame, post_frame, codec):
    columns = ['content_token', 'local_visit']
    c.require(pre_frame[columns].equals(post_frame[columns]), 'authenticated C connection order')
    pre = grouped(pre_frame, codec)
    truth = torch.as_tensor(post_frame[list(ATOMIC)].to_numpy(np.float64), device='cuda', dtype=torch.float64)
    return pre, codec.encode(truth)


def _seed(*parts):
    return int.from_bytes(hashlib.sha256(c.data_bytes([20261106, *parts])).digest()[:8], 'little') % (2**63 - 1)


def generate(model, parents, codec, M, role_key, purpose):
    c.guard()
    latent, states = transport.sample(model, parents.encoded, parents.context, parents.parent,
                                      M, _seed(role_key, purpose))
    atoms, audit = codec.decode(latent.reshape(-1, 12))
    atoms = atoms.reshape(M, len(parents.values), 12)
    audit = dict(audit, passed=True, sampled_states=torch.bincount(states.flatten(), minlength=3).tolist(),
                 samples=M, n_parents=len(parents.keys), connections=len(parents.values), retry_count=0)
    c.guard()
    return atoms, audit


def summarize(atoms, parents, math, coordinates, frequencies):
    """Both readouts from the same hard physical connection bags and view keys."""
    c.require(atoms.is_cuda and atoms.dtype == torch.float64 and atoms.ndim == 3
              and atoms.shape[1:] == parents.values.shape, 'hard CUDA64 M x N x 12 material')
    codec = math.modules['codec']
    pos = math.modules['gpu_representation'].summarize_views
    encoded = codec.encode(atoms.reshape(-1, 12)).reshape(atoms.shape)
    views = {}
    for key, index in zip(parents.keys, parents.groups):
        c.guard()
        features = pos(atoms[:, index])[0]
        spectral = spectrum.visit_spectrum(encoded[:, index], coordinates, frequencies)
        c.require(spectral.shape == (len(atoms), 48), 'all fixed spectral pairs')
        views[key] = torch.cat([features, spectral], 1)
    return views


def replay_codec(parents, codec):
    replay, audit = codec.decode(parents.encoded)
    c.require(torch.equal(replay, parents.values), 'frozen hard codec round trip')
    return dict(audit, passed=True, exact_original_atoms=True)
