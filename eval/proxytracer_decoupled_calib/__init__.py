"""Model-Agnostic Decoupled Pre<->Post Channel Calibration & Pre-Tunnel Registry Suite."""
from __future__ import annotations

import os
from pathlib import Path
import shutil

PROTOCOLS = ('shadowsocks', 'vless', 'trojan', 'vmess')
SEED = 20261112

MAX_CONNS = 96
D_CONN = 28
D_CONN_INV = 20
D_VISIT_VEC = 86

DIRECT_DOMAINS_DETAILED = frozenset(('baidu.com', 'bilibili.com', 'weather.com', 'zhihu.com'))
COUSIN_DOMAINS = frozenset(('mozilla.org', 'speed.cloudflare.com'))

MIN_FREE_DISK_GB = 20.0
MAX_CALIB_DIR_MB = 50.0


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


def assert_disk_budget(calib_root: str | Path, *, max_mb: float = MAX_CALIB_DIR_MB,
                       min_free_gb: float = MIN_FREE_DISK_GB) -> tuple[float, float]:
    """Fail immediately if workspace free disk < min_free_gb or calib_root > max_mb."""
    p = Path(calib_root)
    probe = p
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    free_gb = shutil.disk_usage(probe).free / (1024.0 ** 3)
    used_mb = dir_size_mb(p)
    if free_gb < min_free_gb:
        raise RuntimeError(f'Disk budget breached: free={free_gb:.2f} GB < {min_free_gb:.2f} GB')
    if used_mb > max_mb:
        raise RuntimeError(f'Calib dir budget breached: used={used_mb:.1f} MB > {max_mb:.1f} MB')
    return free_gb, used_mb
