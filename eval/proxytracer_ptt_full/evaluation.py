"""Hash-authenticated CUDA post-only loading and visit-level inference.

There is no dataset search, preprocessing fit, label reader, SSL projector or
pre-side interface here. A production test read needs an actual PipelineState
whose complete model seal contains this exact model identity/artifact.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from . import common as c, field_codec, full_model, graphs, aggregation
from .aggregation import packet_visit_weights
from .endpoint import verify_endpoint
from .full_model import build_model, canonical_batch
from .pipeline import PipelineState, _checked


def _require(ok, why):
    if not bool(ok):
        raise ValueError('PTT post-only inference: '+why)


def _graph_digest(info):
    return c.digest({name: {key: value.tolist() if torch.is_tensor(value) else value for key, value in graph.items()}
                     for name, graph in info.items()})


def _verify_executed_sources(complete, guard):
    source_ref = complete['source_manifest']
    manifest = c.read(_checked(source_ref, guard), source_ref['sha256'])
    expected = {row['path']: row['sha256'] for row in manifest['semantic']['files']}
    paths = [Path(module.__file__) for module in (full_model, field_codec, graphs, aggregation)]
    paths += [c.UPSTREAM/name for name in ('models/FieldEmbedding.py', 'models/ProtocolTreeGAttention_le.py',
                                         'models/SparseProtocolTreeGAttention.py', 'utils/pyg_batch_utils.py')]
    for path in paths:
        guard()
        relative = path.relative_to(c.ROOT).as_posix()
        _require(relative in expected and c.file_hash(path, guard) == expected[relative],
                 'executed inference source differs from frozen model source: '+relative)


@dataclass(frozen=True)
class LoadedPostModel:
    model: object
    codec: dict
    classes: tuple
    completion_ref: dict
    snapshot_ref: dict
    identity_context: dict
    identity_sha256: str
    purpose: str
    verification: dict
    guard: object

    def predict_cached(self, reader, rows, codec=None, *, split='validation', pipeline_state=None, microbatch=2048):
        return predict_cached(self, reader, rows, codec, split=split,
                              pipeline_state=pipeline_state, microbatch=microbatch)


def load_inference(completion_ref, snapshot_ref, expected_context, guard=lambda: None, *,
                   expected_classes, purpose='engineering', closeout_ref=None):
    """Load an explicitly supplied sealed snapshot; never pick a best snapshot.

    ``expected_classes`` is independently provided by the frozen role roster.
    Engineering models may perform validation engineering, never actual test.
    """
    _require(torch.cuda.is_available(), 'CUDA required; no silent CPU model fallback')
    verification = verify_endpoint(completion_ref, expected_context, purpose=purpose,
                                   guard=guard, closeout_ref=closeout_ref)
    complete = c.read(_checked(completion_ref, guard), completion_ref['sha256'])
    _require(snapshot_ref in complete['snapshots'].values(), 'snapshot belongs to this sealed completion')
    classes = list(expected_classes)
    _require(classes == complete['classes'] and len(classes) in (5, 30) and len(classes) == len(set(classes)),
             'independent role class order matches model output')
    payload = torch.load(c.fs(_checked(snapshot_ref, guard)), map_location='cpu', weights_only=True)
    _require(payload['classes'] == classes and payload['identity_context'] == expected_context and
             payload['identity_sha256'] == c.digest(expected_context), 'same snapshot identity and class coordinates')
    _require(payload.get('pure_post_inference') is True and payload.get('contains_pre_values') is False and
             payload.get('contains_transport') is False and set(name for name in ('encoder', 'transport') if name in payload) == set(),
             'inference payload contains only the post model')
    codec_ref = complete['codec']
    codec = c.read(_checked(codec_ref, guard), codec_ref['sha256'])
    _require(payload['codec'] == codec and c.digest(codec) == expected_context['codec_sha256'],
             'exact saved post preprocessing, no refit')
    _require(set(codec['train_post_ids']) == set(expected_context['train_ids']) and
             len(codec['train_post_ids']) == len(expected_context['train_ids']), 'codec trained only on registered post parents')
    _verify_executed_sources(complete, guard)
    info = graphs.build_graphs()
    _require(_graph_digest(info) == expected_context['graph_sha256'], 'exact frozen protocol graph')
    cfg = _checked(complete['model_config'], guard)
    vocab = _checked(complete['vocabulary'], guard)
    architecture = 'field_mlp' if expected_context['arm'] == 'FieldMLP-SUP' else 'full'
    model = build_model(cfg, vocab, info, len(classes), architecture=architecture, dropout=.3, device='cuda:0')
    model.load_state_dict(payload['model'], strict=True)
    model.eval()
    model.requires_grad_(False)
    _require(all(not parameter.requires_grad for parameter in model.parameters()) and
             all(torch.isfinite(parameter).all() for parameter in model.parameters()), 'frozen finite CUDA model')
    return LoadedPostModel(model=model, codec=deepcopy(codec), classes=tuple(classes),
        completion_ref=deepcopy(completion_ref), snapshot_ref=deepcopy(snapshot_ref),
        identity_context=deepcopy(expected_context), identity_sha256=c.digest(expected_context),
        purpose=purpose, verification=verification, guard=guard)


def _test_capability(loaded, pipeline_state):
    _require(loaded.purpose == 'production' and loaded.verification.get('production_eligible') is True
             and loaded.identity_context.get('engineering_override') is False,
             'engineering models cannot open actual test post')
    _require(type(pipeline_state) is PipelineState, 'real authenticated PipelineState required, not a boolean seal')
    capability = pipeline_state.authorize('test_post')
    found = False
    for reference in pipeline_state.models.values():
        record = c.read(_checked(reference, loaded.guard), reference['sha256'])
        found |= record.get('identity') == loaded.identity_sha256 and record.get('artifact') in (
            loaded.completion_ref, loaded.snapshot_ref)
    _require(found, 'loaded model is explicitly present in complete model seal')
    return capability


def predict_cached(loaded, reader, rows, codec=None, *, split='validation', pipeline_state=None, microbatch=2048):
    """Predict requested legal post visits through Reader.batch_rows only.

    Does not read/return labels or inference representations. Packet means
    within connections and equal connection means within visits are preserved.
    """
    _require(isinstance(loaded, LoadedPostModel) and split in ('validation', 'test'), 'loaded model and held-out post split')
    _require(type(microbatch) is int and microbatch > 0, 'positive fixed packet microbatch')
    loaded.guard()
    _require(c.digest(loaded.identity_context) == loaded.identity_sha256, 'loaded identity was not mutated')
    codec = loaded.codec if codec is None else codec
    _require(c.digest(codec) == loaded.identity_context['codec_sha256'] == c.digest(loaded.codec),
             'caller cannot change/refit saved preprocessing')
    _require(reader.scope['id'] == loaded.identity_context['scope_id'] and
             reader.inner_repeat == loaded.identity_context['inner_repeat'], 'same role and inner fold')
    _require(list(reader.scope['classes']) == list(loaded.classes), 'reader class order is unchanged')
    rows = list(rows)
    ids = [row['session_id'] for row in rows]
    _require(ids and len(ids) == len(set(ids)) and not set(ids) & set(loaded.identity_context['train_ids']),
             'unique held-out parent visits, not training members')
    permitted = ({row['session_id'] for row in reader.validation} if split == 'validation' else set(reader.scope['test']))
    _require(set(ids) <= permitted, 'exact subset of allowed held-out post members')
    if split == 'test':
        _test_capability(loaded, pipeline_state)
    else:
        _require(pipeline_state is None, 'validation uses its own role capability, not a test seal')
    model = loaded.model
    _require(not model.training and all(not child.training for child in model.modules()), 'eval mode including BatchNorm/dropout')
    _require(all(not p.requires_grad for p in model.parameters()), 'inference model remains frozen')
    before = {name: value.detach().clone() for name, value in model.named_buffers()}
    view, connection, parents = reader.batch_rows(rows, side='post', codec=codec, split=split,
                                                  pipeline_state=pipeline_state)
    device = next(model.parameters()).device
    _require(device.type == 'cuda' and view['presence'].device == device, 'CUDA post inputs')
    coefficient, _, _ = packet_visit_weights(connection, parents, len(rows))
    parent = parents[connection]
    visit_logits = visit_repr = None
    with torch.inference_mode():
        for start in range(0, len(connection), microbatch):
            loaded.guard()
            stop = min(len(connection), start+microbatch)
            batch = canonical_batch(model, {name: value[start:stop] for name, value in view['field_values'].items()},
                                    view['presence'][start:stop], ssl_mask=None)
            output = model(batch, return_packet_repr=True)
            logits, representation = output[0], output[2]
            _require(torch.isfinite(logits).all() and torch.isfinite(representation).all(), 'finite post packet output')
            if visit_logits is None:
                visit_logits = logits.new_zeros((len(rows), len(loaded.classes)))
                visit_repr = representation.new_zeros((len(rows), representation.shape[1]))
            weight = coefficient[start:stop, None].to(logits.dtype)
            visit_logits.index_add_(0, parent[start:stop], logits*weight)
            visit_repr.index_add_(0, parent[start:stop], representation*weight)
        logits64 = visit_logits.double()
        probabilities = logits64.softmax(-1)
    _require(torch.isfinite(logits64).all() and torch.isfinite(probabilities).all() and
             torch.allclose(probabilities.sum(1), probabilities.new_ones(len(rows)), atol=1e-12, rtol=1e-12),
             'finite normalized post-only predictions')
    for name, value in model.named_buffers():
        _require(torch.equal(value, before[name]), 'BatchNorm/model buffer changed during held-out inference')
    return dict(ids=ids, logits=logits64, probabilities=probabilities)
