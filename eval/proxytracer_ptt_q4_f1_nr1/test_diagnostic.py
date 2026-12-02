import pandas
import pyarrow
import torch
from .diagnostic import first_step64,cpu,mismatch


def test_first_step_formula_and_tiny_gradient_amplification():
    p=torch.tensor([.008],dtype=torch.float64)
    group=dict(lr=.0003,weight_decay=.0001,eps=1e-8)
    a=first_step64(p,torch.tensor([1e-8]),group)
    b=first_step64(p,torch.tensor([-1e-8]),group)
    assert abs(float(a-b))>.0001
    assert abs(float(a)-(float(p)*(1-3e-8)-.00015))<1e-10
    assert not mismatch(a,b)['passed']


def test_recording_detaches_without_modifying_value():
    x=torch.tensor([1.],requires_grad=True);result=cpu({'x':x})
    assert torch.equal(x,result['x']) and not result['x'].requires_grad
