"""Run the fixed risk adapter against independent PTV1 synthetic material."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pyarrow  # Load Arrow before Torch, as in the production launcher.
import torch

from eval.paired_conditional_spectral_transport_pcst1 import risk_adapter as risk
from eval.pseudo_target_rotation_ptv1 import risk_math as ptv


def engineering(device="cuda"):
    generator = np.random.default_rng(2026110609)
    train = [f"c{y}-{j}" for y in range(6) for j in range(3)]
    missing = [0, 3]
    covered = [c for c in train if int(c[1]) not in missing]
    role = dict(id="source/synthetic/PCST1", kind="source", level="source",
                target="pt", query_deployment="pt", excluded_deployment="held",
                sources=["s0", "s1"], missing=missing, train_contents=train,
                C_contents=covered, U_contents=[v for v in train if v not in covered],
                validation_contents=[f"q{y}" for y in range(6)])

    def frame(protocols, contents, side):
        rows = []
        for protocol in protocols:
            for content in contents:
                y = int(content[1])
                for rep in range(4):
                    value = generator.normal(size=167)
                    rows.append(dict(visit_token=f"{side}/{protocol}/{content}/{rep}",
                                     protocol=protocol, content_id=content, label_id=ptv.LABELS[y],
                                     **dict(zip(ptv.POS, value))))
        return pd.DataFrame(rows)

    def tensor(value):
        return torch.as_tensor(value, device=device, dtype=torch.float64)

    def spectra(raw):
        values = generator.uniform(-1, 1, size=(len(raw), 48))
        values[:, -1] = .75
        return dict(zip(raw.visit_token, tensor(values)))

    post = frame(role["sources"], train, "post")
    pre = frame(role["sources"], train, "pre").iloc[::-1].reset_index(drop=True)
    cp = frame([role["target"]], covered, "post")
    post_spectra, C_spectra = spectra(post), spectra(cp)
    parents = list(reversed(pre.visit_token.tolist()))
    materials = {
        name: {p: torch.cat((tensor(generator.normal(size=(8, 167))),
                           tensor(generator.uniform(-1, 1, size=(8, 48)))), 1) for p in parents}
        for name in risk.MATERIALS
    }
    synthetic = dict(synthetic=True)
    base = ptv.baseline(role, post, cp, source_pre=pre, device=device, **synthetic)
    old_views = {
        legacy: {p: v[:, :167] for p, v in materials[name].items()}
        for name, legacy in zip(risk.MATERIALS, ptv.ARMS[1:])
    }
    old = ptv.build_risks(role, base, pre, old_views, **synthetic)
    designs = risk.build_risks(role, post, cp, pre, post_spectra, C_spectra, materials, **synthetic)

    assert len(designs) == 8
    for arm, legacy in zip(risk.ARMS, ptv.ARMS):
        short, wide = designs[f"{arm}-167"], designs[f"{arm}-215"]
        assert short["risk_fingerprint"] == old[legacy]["risk_fingerprint"]
        assert short["training_fingerprint"] == old[legacy]["training_fingerprint"]
        assert short["identity_fingerprint"] == old[legacy]["identity_fingerprint"]
        assert wide["risk_fingerprint"] != short["risk_fingerprint"]
        assert wide["features"].shape == (len(short["x"]), 48)
        for key in ("x", "y", "mass", "mu", "scale"):
            assert torch.equal(short[key], wide[key])
        for key in ("spectral_mu", "spectral_scale"):
            assert torch.equal(wide[key], designs["S-215"][key])
    assert risk.check_legacy_reuse(designs["S-167"], old["S"]["risk_fingerprint"])
    assert risk.check_legacy_reuse(designs["K00-167"], old["K00P"]["risk_fingerprint"])
    assert float(designs["S-215"]["spectral_scale"][-1]) == 1.

    legacy_native = ptv.native_from_views(role, base, pre, old_views["K00P"], **synthetic)
    legacy_tuple = base["S"], legacy_native, base["mu"], base["scale"]
    recovered = risk.build_risks(role, post.iloc[::-1], cp.iloc[::-1], pre.iloc[::-1],
                                 post_spectra, C_spectra, materials,
                                 baseline167=legacy_tuple, **synthetic)
    for arm in designs:
        assert recovered[arm]["risk_fingerprint"] == designs[arm]["risk_fingerprint"]
        assert recovered[arm]["identity_fingerprint"] == designs[arm]["identity_fingerprint"]

    def rejects(call, message):
        try:
            call()
        except RuntimeError as exc:
            assert message in str(exc)
        else:
            raise AssertionError(f"did not reject {message}")

    malformed = dict(post_spectra)
    wrong_key = next(iter(malformed))
    malformed["other-side/parent"] = malformed.pop(wrong_key)
    rejects(lambda: risk.build_risks(role, post, cp, pre, malformed, C_spectra, materials, **synthetic),
            "exact post-side visit identities")
    bad_materials = {**materials, "K00P": dict(materials["K00P"])}
    bad_materials["K00P"][parents[0]] = bad_materials["K00P"][parents[0]].clone()
    bad_materials["K00P"][parents[0]][0, 0] += .1
    rejects(lambda: risk.build_risks(role, post, cp, pre, post_spectra, C_spectra,
                                     bad_materials, baseline167=legacy_tuple, **synthetic),
            "exact sealed historic 167 M8 replay")
    rejects(lambda: risk.check_legacy_reuse(designs["K00-167"], "0" * 64),
            "exact accepted legacy risk fingerprint")
    return dict(passed=True, synthetic_only=True, device=str(device), arms=len(designs),
                original_167_fingerprints_exact=True, historical_shuffle_replay_exact=True,
                wrong_side_token_rejected=True, changed_K00_replay_rejected=True)


if __name__ == "__main__":
    print(engineering("cpu"))
    if torch.cuda.is_available():
        print(engineering("cuda"))
