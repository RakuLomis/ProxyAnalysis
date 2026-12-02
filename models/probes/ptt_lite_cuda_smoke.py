"""Synthetic CUDA compatibility check of the pinned upstream PTT implementation.

This does not read traffic, fit a classifier, reproduce NGI selection, or load
any historical checkpoint. Run from the ProxyAnalysis root with Pytorch312.
"""
from __future__ import annotations

import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = ROOT / "models/traffic_encoder"
REVISION = "b4f90230f38dddf05992f419eccf68dccdb40ddc"


def main():
    revision = subprocess.check_output(
        ["git", "-c", f"safe.directory={UPSTREAM.as_posix()}", "-C", str(UPSTREAM),
         "rev-parse", "HEAD"], text=True,
    ).strip()
    if revision != REVISION:
        raise RuntimeError(f"Unexpected upstream revision: {revision}")

    # Preserve this machine's already validated native-library import order.
    import pandas
    import pyarrow
    import torch
    import torch_geometric
    import yaml
    from torch_geometric.data import Data

    sys.path.insert(0, str(UPSTREAM))
    from models.SparseProtocolTreeGAttention import SparseHierarchicalMoE
    from utils.pyg_batch_utils import repeat_edge_index_for_graphs

    if not torch.cuda.is_available():
        raise RuntimeError("This probe requires CUDA; CPU fallback is disabled")
    torch.set_num_threads(1)
    torch.manual_seed(20261112)
    torch.cuda.manual_seed_all(20261112)
    torch.cuda.reset_peak_memory_stats()

    # Deliberately small synthetic trees exercise all five real expert types.
    fields = {
        "ip": ["ip.len", "ip.ttl"],
        "tcp_core": ["tcp.len", "tcp.hdr_len"],
        "tcp_options": ["tcp.options.mss_val", "tcp.options.wscale.shift"],
        "tls_handshake": ["tls.handshake.length", "tls.handshake.version"],
        "tls_record": ["tls.record.length", "tls.record.version"],
    }
    experts = sorted(fields)
    config = {name: {"type": "numerical", "embedding_dim": 8}
              for pair in fields.values() for name in pair}
    batch_size = 32
    device = torch.device("cuda:0")
    edge = torch.tensor([[0, 1, 0, 2], [1, 0, 2, 0]], dtype=torch.long)
    graph_info = {name: {"all_nodes": [name + "_root", *pair], "edge_index": edge}
                  for name, pair in fields.items()}
    mask = torch.ones(batch_size, len(experts), device=device)
    mask[:, experts.index("tls_handshake")] = 0
    mask[::2, experts.index("tls_record")] = 0
    mask[1::2, experts.index("tcp_options")] = 0
    batch = {"expert_presence_mask": mask, "expert_presence_names": experts}
    for name, pair in fields.items():
        data = Data(
            edge_index=repeat_edge_index_for_graphs(edge, 3, batch_size),
            batch=torch.arange(batch_size).repeat_interleave(3),
            y=torch.zeros(batch_size, dtype=torch.long), num_nodes=3 * batch_size,
        )
        for field in pair:
            data[field] = torch.randn(batch_size, 1)
        batch[name] = data.to(device)

    cases = []
    started = time.perf_counter()
    output_dir = ROOT / "outputs/ptt-lite-onboarding"
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="synthetic-", dir=output_dir) as temporary:
        config_path, vocab_path = Path(temporary) / "fields.yaml", Path(temporary) / "vocab.yaml"
        config_path.write_text(yaml.safe_dump({"field_embedding_config": config}), encoding="utf-8")
        vocab_path.write_text("{}\n", encoding="utf-8")
        for classes in (5, 30):
            model = SparseHierarchicalMoE(
                config_path=str(config_path), vocab_path=str(vocab_path),
                num_classes=classes, expert_graph_info=graph_info,
                hidden_dim=20, num_heads=4, dropout_rate=0.,
                sparse_dispatch_mode="grouped", presence_mask_enabled=True,
                actual_skip_enabled=True, collect_runtime_stats=True,
            ).to(device)
            model.train()
            logits, _ = model(batch)
            assert tuple(logits.shape) == (batch_size, classes)
            assert torch.isfinite(logits).all()
            loss = torch.nn.functional.cross_entropy(logits, torch.arange(batch_size, device=device) % classes)
            loss.backward()
            gradients = [p.grad for p in model.parameters() if p.grad is not None]
            assert gradients and all(torch.isfinite(g).all() for g in gradients)
            assert any(g.abs().max() > 0 for g in gradients)

            model.eval()
            with torch.no_grad():
                expected, _, embeddings = model(batch, return_expert_embeddings=True)
                assert (embeddings["tls_handshake"] == 0).all()
                assert (embeddings["tls_record"][::2] == 0).all()
                assert (embeddings["tcp_options"][1::2] == 0).all()
            stats = model.get_sparse_stats()
            assert stats["executed_sample_count_by_expert"]["tls_handshake"] == 0
            assert stats["executed_sample_count_by_expert"]["tls_record"] == 16

            # Round-trip the real state_dict without writing checkpoint files.
            buffer = io.BytesIO()
            torch.save(model.state_dict(), buffer)
            buffer.seek(0)
            model.load_state_dict(torch.load(buffer, weights_only=True, map_location=device))
            with torch.no_grad():
                replay = model(batch)[0]
            torch.testing.assert_close(replay, expected, rtol=1e-6, atol=1e-6)
            cases.append({"classes": classes, "logits_shape": list(logits.shape),
                          "parameters": sum(p.numel() for p in model.parameters()),
                          "finite_forward_backward": True, "presence_and_skip_verified": True,
                          "state_dict_replay_max_abs_error": (replay - expected).abs().max().item()})
    torch.cuda.synchronize()
    result = {
        "status": "passed", "scope": "synthetic compatibility only; no traffic or optimizer steps",
        "upstream_revision": revision, "hidden_dim": 20,
        "graph_scope": "five expert types, synthetic three-node trees; no NGI or distillation",
        "runtime": {"pandas": pandas.__version__, "pyarrow": pyarrow.__version__,
                    "torch": torch.__version__, "torch_geometric": torch_geometric.__version__,
                    "cuda": torch.version.cuda, "gpu": torch.cuda.get_device_name(0)},
        "cases": cases, "elapsed_model_seconds": time.perf_counter() - started,
        "peak_cuda_allocated_bytes": torch.cuda.max_memory_allocated(),
        "peak_cuda_reserved_bytes": torch.cuda.max_memory_reserved(),
    }
    output = output_dir / "cuda-smoke-20261112.json"
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
