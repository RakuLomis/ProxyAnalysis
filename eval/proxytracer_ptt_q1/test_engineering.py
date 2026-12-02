"""Small CPU checks for replay-result acceptance, no traffic/model fitting."""
from copy import deepcopy
import unittest

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from .engineering import compare_snapshots, ReplayMismatch


def fixture():
    return dict(loss=1., outputs=([torch.ones(2, 3)], [torch.ones(2, 5)]),
        before_clip={"active":torch.tensor([2.]), "unused":None},
        after_clip={"active":torch.tensor([1.]), "unused":None},
        parameters={"active":torch.tensor([.5]), "unused":torch.tensor([.1])},
        buffers={"running_mean":torch.tensor([.02]), "num_batches_tracked":torch.tensor(3)},
        optimizer={"state":{0:{"step":torch.tensor(1.), "exp_avg":torch.tensor([.2])}}, "param_groups":[{"params":[0]}]},
        rng=(torch.tensor([1,2,3], dtype=torch.uint8),torch.tensor([4,5,6], dtype=torch.uint8)),
        audit={"gradient_norm_before_clip":2.})


class TestReplayAcceptance(unittest.TestCase):
    def test_identical_and_original_float_tolerance(self):
        left=fixture();right=deepcopy(left)
        right["parameters"]["active"]+=1e-6
        self.assertLess(compare_snapshots(left,right)["parameters"],1e-4)

    def test_missing_gradient_is_not_zero_gradient(self):
        left=fixture();right=deepcopy(left);right["before_clip"]["unused"]=torch.zeros(1)
        with self.assertRaises(ReplayMismatch): compare_snapshots(left,right)

    def test_preclip_direction_must_match(self):
        left=fixture();right=deepcopy(left);right["before_clip"]["active"]*=.9
        with self.assertRaises(ReplayMismatch): compare_snapshots(left,right)

    def test_integer_bn_and_rng_are_strict(self):
        for key in ("bn","rng","step"):
            left=fixture();right=deepcopy(left)
            if key=="bn":right["buffers"]["num_batches_tracked"]+=1
            elif key=="rng":right["rng"][1][0]+=1
            else:right["optimizer"]["state"][0]["step"]+=1e-6
            with self.subTest(key=key),self.assertRaises(ReplayMismatch): compare_snapshots(left,right)

    def test_nonfinite_and_wrong_dtype_rejected(self):
        for key in ("nan","dtype"):
            left=fixture();right=deepcopy(left)
            right["parameters"]["active"]=torch.tensor([float('nan')]) if key=="nan" else torch.tensor([.5],dtype=torch.float64)
            with self.subTest(key=key),self.assertRaises(ReplayMismatch): compare_snapshots(left,right)


if __name__=="__main__":unittest.main()
