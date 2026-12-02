"""Synthetic sealed Full loading and CUDA post-only forward acceptance.

No real visit, PCAP, label scoring, preprocessing fit or training is executed.
"""
from copy import deepcopy
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
from uuid import uuid4

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from . import common as c, field_codec, graphs, evaluation
from .contract import FIELDS
from .fit import _lock_sources, _save_torch, _state
from .full_model import EXPERT_NAMES, build_model, canonical_batch
from .pipeline import RECIPES, reset_classification_head


def _reject(function):
    try:
        function()
    except (ValueError, RuntimeError):
        return
    raise AssertionError('unsafe post-only inference call accepted')


def _fixture(home, *, wrong_head=False):
    source, source_ref = _lock_sources(home, lambda: None)
    config = field_codec.embedding_config()
    codec = dict(schema='synthetic-v2', train_post_ids=['synthetic-train-a', 'synthetic-train-b'],
                 config=config, numerical={name: dict(mean=0., scale=1., observed_rows=0)
                    for name, spec in config.items() if spec['type'] == 'numerical'},
                 vocab={name: {'__OOV__': 0, '0': 1} for name, spec in config.items() if spec['type'] == 'categorical'})
    codec_ref = c.put(home/'codec.json', codec)
    cfg, vocab = field_codec.write_model_files(codec, home/'codec-files')
    raw = c.put(home/'raw-synthetic.json', dict(passed=True, synthetic_only=True))
    info = graphs.build_graphs()
    context = dict(scope_id='synthetic-S1-DOM-p0-1', inner_repeat=2, arm='Full-SUP',
        train_ids=codec['train_post_ids'], recipe=RECIPES[0], seed=20261112, phase_a_epochs=0,
        phase_b_epochs=[1], step_limits={'B': 1}, engineering_override=True, microbatch=2048,
        execution='two_pass', schema_sha256=c.digest('synthetic schema'), source_sha256=source['source_sha256'],
        raw_cache_refs={'synthetic.post': raw}, codec_sha256=c.digest(codec), graph_sha256=evaluation._graph_digest(info))
    identity_ref = c.put(home/'identity-context.json', dict(identity_context=context, identity_sha256=c.digest(context),
        source_manifest=source_ref, locked_before_training=True))
    model = build_model(cfg, vocab, info, 5, dropout=.3)
    reset = reset_classification_head(model, context['seed']+500000)
    state = _state(model)
    if wrong_head:
        state['aggregator.4.weight'] = torch.zeros(6, 256)
    readbacks = []
    snapshot = _save_torch(home/'snapshots/engineering-partial.pt', dict(schema='PTT-post-only-snapshot-v1',
        model=state, codec=codec, classes=list('abcde'), arm='Full-SUP', seed=context['seed'],
        epoch=0, completed_stage_b_steps=0, pure_post_inference=True, engineering_override=True,
        partial_epoch=True, contains_pre_values=False, contains_transport=False,
        identity_context=context, identity_sha256=c.digest(context)), stats=readbacks)
    complete = dict(passed=True, scope_id=context['scope_id'], inner_repeat=2, arm='Full-SUP', seed=context['seed'],
        recipe=context['recipe'], train_ids=context['train_ids'], classes=list('abcde'),
        codec=codec_ref, model_config=c.desc(cfg), vocabulary=c.desc(vocab),
        identity_context=context, identity_sha256=c.digest(context), identity_record=identity_ref,
        source_manifest=source_ref, pretraining_asset=None, snapshots={'engineering-partial': snapshot}, tensor_readbacks=readbacks,
        head_reset=reset, production_complete=False, engineering_override=True,
        requested_stage_b_epochs=[1], validation_reads=0, outer_test_reads=0,
        validation_pre_reads=0, outer_test_pre_reads=0, synthetic_only=True,
        stages=[dict(phase='B', completed_steps=0, planned_steps=2, complete=False)])
    complete_ref = c.put(home/'complete.json', complete)
    closeout = c.put(home/'closeout.json', dict(passed=True, complete=complete_ref, identity_sha256=c.digest(context),
        source_checked_after_training=True, complete_seconds_excludes_its_own_write=True,
        completion_write_and_readback_seconds=0., total_seconds_at_closeout_record=0., tensor_readbacks=readbacks))
    return complete_ref, snapshot, context, closeout


class SyntheticReader:
    def __init__(self, loaded):
        self.scope = dict(id=loaded.identity_context['scope_id'], classes=list(loaded.classes), test=['synthetic-test'])
        self.inner_repeat = 2
        self.validation = [dict(session_id='synthetic-val-a'), dict(session_id='synthetic-val-b')]
        self.calls = []
        n = 8
        self.values = {name: (torch.zeros(n, dtype=torch.long, device='cuda:0') if spec['type'] == 'categorical'
                             else torch.arange(n, dtype=torch.float32, device='cuda:0')[:, None]/n)
                       for name, spec in loaded.codec['config'].items()}
        self.presence = torch.zeros(n, len(EXPERT_NAMES), device='cuda:0')
        self.presence[:, EXPERT_NAMES.index('ip')] = 1
        self.connection = torch.tensor([0, 0, 0, 1, 1, 2, 2, 2], device='cuda:0')
        self.parents = torch.tensor([0, 0, 1], device='cuda:0')

    def batch_rows(self, rows, *, side, codec, split, pipeline_state=None):
        assert side == 'post' and split == 'validation' and pipeline_state is None
        assert [row['session_id'] for row in rows] == ['synthetic-val-a', 'synthetic-val-b']
        self.calls.append(dict(side=side, split=split))
        return dict(field_values=self.values, presence=self.presence), self.connection, self.parents


def run():
    if not torch.cuda.is_available():
        raise RuntimeError('Synthetic inference acceptance requires CUDA')
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32 = False
    started = perf_counter()
    home = c.OUT/'engineering/synthetic-inference'/uuid4().hex
    complete, snapshot, context, closeout = _fixture(home/'valid')
    loaded = evaluation.load_inference(complete, snapshot, context,
                                      expected_classes=list('abcde'), closeout_ref=closeout)
    assert loaded.model.training is False and all(not p.requires_grad for p in loaded.model.parameters())
    reader = SyntheticReader(loaded)
    before = {key: value.clone() for key, value in loaded.model.named_buffers()}
    result = loaded.predict_cached(reader, reader.validation, microbatch=3)
    assert set(result) == {'ids', 'logits', 'probabilities'}
    assert result['logits'].is_cuda and result['probabilities'].is_cuda
    assert tuple(result['logits'].shape) == (2, 5) and torch.isfinite(result['probabilities']).all()
    with torch.inference_mode():
        logits = loaded.model(canonical_batch(loaded.model, reader.values, reader.presence))[0]
        expected = torch.stack([.5*(logits[:3].mean(0)+logits[3:5].mean(0)), logits[5:].mean(0)])
    torch.testing.assert_close(result['logits'], expected.double(), atol=1e-5, rtol=1e-5)
    for key, value in loaded.model.named_buffers():
        assert torch.equal(value, before[key])
    _reject(lambda: evaluation.load_inference(complete, snapshot, context,
                                             expected_classes=list('bacde'), closeout_ref=closeout))
    changed = deepcopy(loaded.codec)
    changed['numerical'][next(iter(changed['numerical']))]['mean'] += 1
    _reject(lambda: loaded.predict_cached(reader, reader.validation, changed))
    _reject(lambda: loaded.predict_cached(reader, [dict(session_id='synthetic-train-a')]))
    _reject(lambda: loaded.predict_cached(reader, [dict(session_id='synthetic-test')], split='test', pipeline_state=True))
    _reject(lambda: evaluation._test_capability(SimpleNamespace(purpose='production',
        verification={'production_eligible': True}, identity_context={'engineering_override': False}), True))
    assert len(reader.calls) == 1
    wrong_complete, wrong_snapshot, wrong_context, wrong_closeout = _fixture(home/'wrong-head', wrong_head=True)
    _reject(lambda: evaluation.load_inference(wrong_complete, wrong_snapshot, wrong_context,
                                             expected_classes=list('abcde'), closeout_ref=wrong_closeout))
    return dict(passed=True, synthetic_only=True, real_data_read=0, captures_read=0, training_runs=0,
        CUDA_forward=True, post_only_reader_calls=len(reader.calls), pure_post_output_keys=True,
        graph_codec_and_class_order_authenticated=True, strict_head_shape_rejection=True,
        buffer_unchanged=True, connection_visit_mean_replayed=True,
        boolean_test_seal_rejected=True, engineering_cannot_open_test=True,
        seconds=perf_counter()-started)


if __name__ == '__main__':
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    value = run()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(value, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print(json.dumps(value, sort_keys=True))
