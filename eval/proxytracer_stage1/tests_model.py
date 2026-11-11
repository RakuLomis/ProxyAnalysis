"""Synthetic CUDA engineering acceptance for the 5- and 30-class post LR."""

from io import BytesIO


def engineering():
    import torch

    from . import model

    rng = torch.Generator(device='cuda:0').manual_seed(20261110)
    records = {}
    for classes, repeats in ((5, 18), (30, 3)):
        y = torch.arange(classes, device='cuda:0').repeat_interleave(repeats)
        template = torch.randn((classes, 6), generator=rng, device='cuda:0', dtype=torch.float64)
        x = template[y] + .2 * torch.randn((len(y), 6), generator=rng, device='cuda:0', dtype=torch.float64)
        x[:, -1] = 9.
        mass = x.new_full((len(x),), 1 / len(x))
        state, audit = model.fit(x, y, mass, classes)
        mu_before = state['mu'].clone()
        scale_before = state['scale'].clone()
        expected_scale = x.std(0, unbiased=False)
        expected_scale[-1] = 1.
        model._require(torch.equal(mu_before, x.mean(0)) and torch.equal(scale_before, expected_scale),
                       'synthetic scale uses all and only training rows, including constant column')
        test = x[:11].clone()
        test[0] = 1e4
        direct = model.predict(state, test)
        model._require(direct.shape == (11, classes) and torch.equal(mu_before, state['mu'])
                       and torch.equal(scale_before, state['scale'])
                       and not torch.allclose(mu_before, torch.cat((x, test)).mean(0)),
                       'extreme held post only enters frozen prediction')

        buffer = BytesIO()
        torch.save(state, buffer)
        buffer.seek(0)
        restored = torch.load(buffer, map_location='cuda:0', weights_only=True)
        model._require(restored.keys() == state.keys()
                       and all(torch.equal(value, restored[key]) for key, value in state.items())
                       and torch.equal(direct, model.predict(restored, test)),
                       'exact model and logits after serialized readback')
        records[str(classes)] = dict(audit, immutable_scale=True, exact_serialization=True)
    return dict(passed=True, synthetic_only=True, classes=records)


if __name__ == '__main__':
    import json

    from eval.pcst_connection_crps_audit.runtime import numeric_runtime

    numeric_runtime()
    print(json.dumps(engineering(), indent=2))
