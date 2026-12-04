"""ProxyTracer-V2+ Multi-Domain & Multi-URL Expansion (Detailed-14 + Unified-14/39 + Broad-41)."""
from __future__ import annotations

import os
from pathlib import Path
import shutil

PROTOCOLS = ('shadowsocks', 'vless', 'trojan', 'vmess')
INTRA_TLS_PROTOCOLS = ('vless', 'trojan', 'vmess')
SEED = 20261112
DIRECT_DOMAINS_DETAILED = frozenset(('baidu.com', 'bilibili.com', 'weather.com', 'zhihu.com'))

MIN_FREE_DISK_GB = 20.0
MAX_EXPAND_DIR_MB = 3200.0


def dir_size_mb(path: str | Path) -> float:
    p = Path(path)
    if not p.exists():
        return 0.0
    total = 0
    for root, _, files in os.walk(p):
        for fname in files:
            try:
                total += os.path.getsize(os.path.join(root, fname))
            except OSError:
                pass
    return float(total) / (1024.0 * 1024.0)


def assert_disk_budget(expand_root: str | Path) -> tuple[float, float]:
    """Fail immediately if workspace free disk < 20 GB or v2plus-expand > 3.2 GB."""
    p = Path(expand_root)
    probe = p
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    free_gb = shutil.disk_usage(probe).free / (1024.0 ** 3)
    used_mb = dir_size_mb(p)
    if free_gb < MIN_FREE_DISK_GB:
        raise RuntimeError(f'Disk budget breached: free={free_gb:.2f} GB < {MIN_FREE_DISK_GB:.2f} GB')
    if used_mb > MAX_EXPAND_DIR_MB:
        raise RuntimeError(f'Expand dir budget breached: used={used_mb:.1f} MB > {MAX_EXPAND_DIR_MB:.1f} MB')
    return free_gb, used_mb
