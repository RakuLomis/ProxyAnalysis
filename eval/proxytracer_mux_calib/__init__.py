"""Unified 6-Protocol Decoupled Calibration & Demux / Burst-Deconvolution Feasibility Suite."""
from __future__ import annotations

import os
from pathlib import Path
import shutil

STREAM_PROTOCOLS = ('shadowsocks', 'vless', 'trojan', 'vmess')
MUX_PROTOCOLS = ('anytls', 'hysteria2')
ALL_PROTOCOLS = STREAM_PROTOCOLS + MUX_PROTOCOLS

SEED = 20261112
MAX_CONNS = 96
D_CONN = 28
D_CONN_INV = 20
D_VISIT_VEC = 86
D_BURST_SPEC = 72

DIRECT_DOMAINS_DETAILED = frozenset(('baidu.com', 'bilibili.com', 'weather.com', 'zhihu.com'))
COUSIN_DOMAINS = frozenset(('mozilla.org', 'speed.cloudflare.com'))

MIN_FREE_DISK_GB = 20.0
MAX_MUX_DIR_MB = 60.0


def dir_size_mb(path: str | Path) -> float:
    p = Path(path)
    if not p.exists():
        return 0.0
    total = 0
    for root, _, files in os.walk(p):
        for fname in files:
            try:
                total += (Path(root) / fname).stat().st_size
            except OSError:
                pass
    return total / (1024.0 ** 2)


def assert_disk_budget(root_path: str | Path, *, max_dir_mb: float = MAX_MUX_DIR_MB) -> tuple[float, float]:
    p = Path(root_path)
    check_path = p if p.exists() else p.parent
    while not check_path.exists() and check_path != check_path.parent:
        check_path = check_path.parent
    usage = shutil.disk_usage(check_path)
    free_gb = usage.free / (1024.0 ** 3)
    used_mb = dir_size_mb(p)
    if free_gb < MIN_FREE_DISK_GB:
        raise RuntimeError(f'Disk safety abort: only {free_gb:.2f} GB free (< {MIN_FREE_DISK_GB} GB)')
    if used_mb > max_dir_mb:
        raise RuntimeError(f'Mux calib budget exceeded: {used_mb:.2f} MB > {max_dir_mb:.2f} MB')
    return free_gb, used_mb
