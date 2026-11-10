"""Assemble fixed PTV1 risks with an optional independent connection-spectral block."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd
import torch

from eval.pseudo_target_rotation_ptv1 import risk_math as ptv


MATERIALS = ("K00P", "PCST-P", "PCST-Perm")
ARMS = ("S", "K00", "PCST-P", "PCST-Perm")
SPECTRAL_DIM = 48
BASE_DIM = 167
ROWS_SOURCE = 144
ROWS_C = 48
LAMBDA_X = ptv.LAMBDA_X


def require(ok, why):
    if not bool(ok):
        raise RuntimeError(f"PCST1 risk: {why}")


def _fixed_tensor(value, shape, like):
    require(
        torch.is_tensor(value) and value.shape == shape
        and value.device == like.device and value.dtype == torch.float64
        and not value.requires_grad,
        f"expected fixed float64 {shape} on {like.device}",
    )
    return value


def _matrix(value, shape, like):
    _fixed_tensor(value, shape, like)
    require(torch.isfinite(value).all(), "finite fixed design")
    return value


def _raw_spectra(frame, by_token, like):
    tokens = frame.visit_token.astype(str).tolist()
    require(len(tokens) == len(set(tokens)) and set(by_token) == set(tokens),
            "exact post-side visit identities for the spectral block")
    rows = torch.stack([_fixed_tensor(by_token[token], (SPECTRAL_DIM,), like) for token in tokens])
    require((rows.abs() <= 1 + 1e-12).all(), "real post spectrum leaves the cos/sin range")
    return rows


def _align_frame(frame, members):
    tokens = [str(member["parent_token"]) for member in members]
    require(len(tokens) == len(set(tokens)) == len(frame)
            and set(tokens) == set(frame.visit_token.astype(str)), "exact saved side-local parent order")
    ordered = frame.set_index(frame.visit_token.astype(str)).loc[tokens].reset_index(drop=True)
    for name in ("protocol", "content_id", "label_id"):
        require(ordered[name].astype(str).tolist() == [str(member[name]) for member in members],
                f"saved and input identities agree in {name}")
    return ordered


def _historical(role, source_post, C_post, source_pre, baseline167, synthetic):
    """Preserve the saved 167 coordinates and true independent post/pre orderings."""
    old_strong, old_native, mu, scale = baseline167
    strong = dict(old_strong)
    require(synthetic or mu.is_cuda, "production requires CUDA64")
    _matrix(mu, (BASE_DIM,), mu)
    _matrix(scale, (BASE_DIM,), mu)
    require((scale > 0).all(), "positive original scale")
    ptv._quality(strong, 2 * ROWS_SOURCE + ROWS_C, synthetic=synthetic)
    members = strong["members"]
    require([m["slot_type"] for m in members] == (
        ["source-post"] * ROWS_SOURCE + ["plain-CORAL"] * ROWS_SOURCE + ["target-C"] * ROWS_C),
        "saved base slots retain original X/A/T order")
    source = _align_frame(ptv._frame(role, source_post, "source"), members[:ROWS_SOURCE])
    _align_frame(source, members[ROWS_SOURCE:2 * ROWS_SOURCE])
    require([m["parent_token"] for m in members[:ROWS_SOURCE]]
            == [m["parent_token"] for m in members[ROWS_SOURCE:2 * ROWS_SOURCE]],
            "saved CORAL parent order matches its own source post")
    cp = _align_frame(ptv._frame(role, C_post, "C"), members[2 * ROWS_SOURCE:])
    native_members = old_native["members"]
    require(len(native_members) == ROWS_SOURCE * ptv.M, "complete saved K00 native order")
    pre = _align_frame(ptv._frame(role, source_pre, "source"), native_members[::ptv.M])
    keys = [(str(m["parent_token"]), int(m["view"])) for m in native_members]
    require(keys == [(str(parent), view) for parent in pre.visit_token for view in range(ptv.M)],
            "saved K00 exact parent and ordered M8 views")
    _matrix(old_native["x"], (len(keys), BASE_DIM), mu)
    for frame, values in ((source, strong["x"][:ROWS_SOURCE]),
                          (cp, strong["x"][2 * ROWS_SOURCE:])):
        raw = torch.as_tensor(frame[ptv.POS].to_numpy(np.float64), device=mu.device)
        require(torch.equal((raw - mu) / scale, values),
                "saved real 167 block replays from the same raw post and coordinates")
    mass, y = ptv.weights(source, cp, role["missing"], device=mu.device)
    require(torch.equal(strong["mass"], mass) and torch.equal(strong["y"], y),
            "saved original weights and labels match its ordered real members")
    ptv._certify(strong, mu, scale, synthetic=synthetic)
    return dict(role=role, source=source, cp=cp, pre=pre, mu=mu, scale=scale,
                canonical_S=strong, _canonical_order=False), pre


def _spectral_base(role, base, source_spectra, C_spectra, guard):
    """Use a block-diagonal CORAL transform without touching the 167 fit."""
    source, cp = base["source"], base["cp"]
    raw = _raw_spectra(source, source_spectra, base["mu"])
    cr = _raw_spectra(cp, C_spectra, base["mu"])
    train = torch.cat([raw, cr])
    mu = train.mean(0)
    sd = train.std(0, unbiased=False)
    scale = torch.where(sd <= 1e-12, 1., sd)
    x, cx = (raw - mu) / scale, (cr - mu) / scale
    aux = x.clone()
    eye = torch.eye(SPECTRAL_DIM, device=x.device, dtype=torch.float64)
    bm = cx.mean(0)
    bc = (cx - bm).T @ (cx - bm) / (len(cx) - 1)
    right = ptv.root(bc + eye, .5)
    y = base["canonical_S"]["y"][:ROWS_SOURCE]
    missing = torch.as_tensor(role["missing"], device=y.device, dtype=y.dtype)
    covered = ~torch.isin(y, missing)
    for protocol in sorted(source.protocol.unique()):
        guard()
        index = torch.as_tensor(np.flatnonzero(source.protocol.eq(protocol).to_numpy()),
                                device=x.device, dtype=torch.long)
        support = x[index[covered[index]]]
        require(len(support) == ROWS_C, "exact source-C support in spectral CORAL")
        mean = support.mean(0)
        cov = (support - mean).T @ (support - mean) / (len(support) - 1)
        aux[index] = (x[index] - mean) @ (ptv.root(cov + eye, -.5) @ right) + bm
    return torch.cat([x, aux, cx]), mu, scale


def _spectrum_digest(risk, mu, scale, features):
    h = hashlib.sha256()
    h.update(b"PCST1-215-v1")
    h.update(risk.encode("ascii"))
    for tensor in (mu, scale, features):
        arr = tensor.detach().cpu().contiguous().numpy()
        h.update(str((arr.shape, str(arr.dtype))).encode("ascii"))
        h.update(arr.tobytes())
    return h.hexdigest()


def _heads(result, arm, data, features, mu, scale):
    _matrix(features, (len(data["x"]), SPECTRAL_DIM), data["x"])
    result[f"{arm}-167"] = dict(data, arm=f"{arm}-167", dimensions=BASE_DIM,
                               features=data["x"].new_empty((len(data["x"]), 0)))
    fp = _spectrum_digest(data["risk_fingerprint"], mu, scale, features)
    train_fp = _spectrum_digest(data["training_fingerprint"], mu, scale, features)
    result[f"{arm}-215"] = dict(
        data, arm=f"{arm}-215", dimensions=BASE_DIM + SPECTRAL_DIM, features=features,
        spectral_mu=mu, spectral_scale=scale, risk_fingerprint=fp,
        training_fingerprint=train_fp, base_risk_fingerprint=data["risk_fingerprint"],
    )


@torch.no_grad()
def build_risks(role, source_post: pd.DataFrame, C_post: pd.DataFrame, source_pre: pd.DataFrame,
                source_spectra, C_spectra, views,
                *, baseline167=None, canonical_order=False, guard=None, synthetic=False):
    """Return all eight designs from explicit identity-keyed training material.

    Values in each view dictionary are raw float64 [8,215] (167 summary
    followed by 48 connection-spectrum features). No row position joins the
    independently ordered pre and post source parents. For historical roles,
    baseline167 is the certified (strong, native, mu, scale) tuple.
    """
    if guard is None:
        guard = lambda: None
    guard()
    require(set(views) == set(MATERIALS), "exact fixed K00P, paired and permuted M8 material arms")
    ptv._role(role)
    if baseline167 is None:
        sample = next(iter(source_spectra.values()), None)
        require(torch.is_tensor(sample), "explicit same-device real post spectra")
        base = ptv.baseline(role, source_post, C_post, source_pre=source_pre,
                            device=sample.device, canonical_order=canonical_order,
                            guard=guard, synthetic=synthetic)
        pre = base["pre"]
    else:
        require(not canonical_order, "historical order is frozen, not canonicalized")
        base, pre = _historical(role, source_post, C_post, source_pre, baseline167, synthetic)

    strong = base["canonical_S"]
    mu, scale = base["mu"], base["scale"]
    base_features, spectral_mu, spectral_scale = _spectral_base(
        role, base, source_spectra, C_spectra, guard,
    )
    result = {}
    _heads(result, "S", strong, base_features, spectral_mu, spectral_scale)
    parents = pre.visit_token.astype(str).tolist()
    pre_mass, pre_labels = ptv.weights(pre, base["cp"], role["missing"], device=mu.device)
    native_mass = (ptv.SMALL * pre_mass[:ROWS_SOURCE] / ptv.M).repeat_interleave(ptv.M)
    source_end = 2 * ROWS_SOURCE

    for name, arm in zip(MATERIALS, ARMS[1:]):
        guard()
        by_parent = views[name]
        require(set(by_parent) == set(parents), "exact independent source-pre M8 parent set")
        raw = torch.cat([_fixed_tensor(by_parent[parent], (ptv.M, BASE_DIM + SPECTRAL_DIM), mu)
                         for parent in parents])
        spectrum = raw[:, BASE_DIM:]
        require((spectrum.abs() <= 1 + 1e-12).all(), "native spectrum leaves the cos/sin range")
        row_keys = [(parent, view) for parent in parents for view in range(ptv.M)]
        native = ptv.native_from_views(
            role, base, pre, dict(features=raw[:, :BASE_DIM], row_keys=row_keys),
            guard=guard, synthetic=synthetic,
        )
        require(torch.equal(native["y"], pre_labels[:ROWS_SOURCE].repeat_interleave(ptv.M)),
                "native label follows the corresponding pre parent")
        if name == "K00P" and baseline167 is not None:
            old_native = baseline167[1]
            require(torch.equal(native["x"], old_native["x"]) and torch.equal(native["y"], old_native["y"]),
                    "K00 spectral bags come from exact sealed historic 167 M8 replay")

        members = [*strong["members"][:source_end], *native["members"], *strong["members"][source_end:]]
        data = dict(
            x=torch.cat([strong["x"][:source_end], native["x"], strong["x"][source_end:]]),
            y=torch.cat([strong["y"][:source_end], native["y"], strong["y"][source_end:]]),
            mass=torch.cat([strong["mass"][:ROWS_SOURCE], .9 * strong["mass"][ROWS_SOURCE:source_end],
                            native_mass, strong["mass"][source_end:]]),
            members=[dict(m, row_index=i) for i, m in enumerate(members)],
        )
        ptv._certify(data, mu, scale, synthetic=synthetic)
        require(abs(float(native_mass.sum()) - 1 / 30) < 1e-12, "unchanged 1/30 generated mass")
        features = torch.cat([base_features[:source_end], (spectrum - spectral_mu) / spectral_scale,
                              base_features[source_end:]])
        _heads(result, arm, data, features, spectral_mu, spectral_scale)
    return result


def check_legacy_reuse(risk, expected_fingerprint):
    """Fail closed on a mismatch. Caller still certifies model and lineage."""
    require(risk["arm"] in ("S-167", "K00-167") and risk["features"].shape[1] == 0,
            "legacy endpoint comparison applies only to old representation and material")
    require(isinstance(expected_fingerprint, str) and len(expected_fingerprint) == 64
            and expected_fingerprint == ptv.fingerprint(risk) == risk["risk_fingerprint"],
            "exact accepted legacy risk fingerprint")
    return True
