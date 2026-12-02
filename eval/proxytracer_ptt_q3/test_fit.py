"""Finite metadata/initialization tests: no real input or model inference."""
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch
from torch import nn

from . import fit
from eval.proxytracer_ptt_full.pipeline import RECIPES
from eval.proxytracer_ptt_full import common as c


def ref(name):return dict(path='fixture/'+name,sha256='a'*64)


def reader(arm='Full-P',task='DOM',inner=2):
    return type('Reader',(),dict(arm=arm,inner_repeat=inner,scope={'id':f'S1-{task}-vless-1'},
        train=[{'session_id':'a'},{'session_id':'b'}]))()


def fixture():
    codec={'post':'only'};post={'a.post.selected':dict(path='new/a',sha256='1'*64),
                             'b.post.selected':dict(path='new/b',sha256='2'*64)}
    context=dict(scope_id='S1-DOM-vless-1',inner_repeat=2,arm='Full-P',train_ids=['a','b'],
        recipe=deepcopy(RECIPES[0]),seed=20261112,engineering_override=False,phase_a_epochs=100,
        microbatch=2048,execution='two_pass',codec_sha256=c.digest(codec),schema_sha256='fields',
        graph_sha256='graphs',source_sha256='original-source',raw_cache_refs={
            'a.post.selected':dict(path='old/a',sha256='1'*64),
            'b.post.selected':dict(path='old/b',sha256='2'*64),
            'a.pre.selected':ref('pre-a'),'b.pre.selected':ref('pre-b')})
    producer=dict(identity_context=context,identity_sha256=c.digest(context),stage_a_key='key',
        pretraining_asset=ref('pretraining.pt'),encoder_sha256='encoder',transport_sha256='transport')
    return codec,post,producer


class ArgumentsTests(TestCase):
    def test_programs_keep_different_registered_B_libraries(self):
        for arm,wanted in [('Full-SUP',(40,100,200)),('Full-P',(20,50,100))]:
            self.assertEqual(fit._arguments(reader(arm),RECIPES[0],1,None,False,None,2048,'two_pass')[0],wanted)

    def test_unsupported_schedule_or_execution_rejected(self):
        cases=[((20,),False,None,2048,'two_pass'),((40,),False,{'B':1},2048,'two_pass'),
               ((40,),False,None,1024,'two_pass'),((40,),False,None,2048,'retain')]
        for values in cases:
            with self.subTest(values=values),self.assertRaises(ValueError):
                fit._arguments(reader('Full-SUP'),RECIPES[0],1,*values)

    def test_only_engineering_can_be_short(self):
        points,limits=fit._arguments(reader('Full-P'),RECIPES[0],1,(1,),True,{'B':1},2048,'two_pass')
        self.assertEqual((points,limits),((1,),{'B':1}))
        with self.assertRaises(ValueError):fit._arguments(reader(),RECIPES[0],1,(1,),False,None,2048,'two_pass')


class InitializationTests(TestCase):
    def compatible(self,producer,consumer=None,codec=None,post=None):
        default_codec,default_post,_=fixture()
        with patch.object(fit,'definition',return_value={'fields':1}), \
             patch.object(fit.c,'digest',side_effect=lambda value:'fields' if value=={'fields':1} else c_digest(value)), \
             patch.object(fit,'_graph_digest',return_value='graphs'),patch.object(fit.graphs,'build_graphs',return_value={}):
            fit._compatible_asset(producer,consumer or reader(task='URL'),RECIPES[0],20261112,
                                  codec or default_codec,post or default_post)

    def test_cross_task_exact_values_different_certified_paths_accepted(self):
        _,_,producer=fixture();self.compatible(producer)

    def test_consumer_source_not_silently_replaced_by_producer(self):
        codec,post,producer=fixture()
        # Separate source contract is not forced equal, and producer source remains explicit.
        with patch.object(fit,'_read',return_value=producer), \
             patch.object(fit.old_a,'verify_stage_a_asset',return_value=producer), \
             patch.object(fit,'_compatible_asset'):
            meta=fit.initialization_metadata({'complete_ref':ref('stage-a-complete.json'),
                'closeout_ref':ref('stage-a-closeout.json')},reader(),RECIPES[0],20261112,codec,post)
        self.assertEqual(meta['producer_source_sha256'],'original-source')
        self.assertEqual(meta['physical_A_updates_in_B_consumer'],0)

    def test_member_order_recipe_role_seed_and_raw_hash_changes_rejected(self):
        for field,value in [('train_ids',['b','a']),('inner_repeat',3),('recipe',deepcopy(RECIPES[1])),
                            ('seed',20261113),('scope_id','S1-DOM-trojan-1'),('microbatch',1024),
                            ('execution','retain'),('codec_sha256','other'),('schema_sha256','other'),
                            ('graph_sha256','other'),('phase_a_epochs',99),('engineering_override',True)]:
            _,_,producer=fixture();producer['identity_context'][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):self.compatible(producer)
        codec,post,producer=fixture();post['a.post.selected']['sha256']='wrong'
        with self.assertRaises(ValueError):self.compatible(producer,post=post)

    def test_extra_or_missing_pre_parent_rejected_without_loading_pre(self):
        _,_,producer=fixture();del producer['identity_context']['raw_cache_refs']['b.pre.selected']
        with self.assertRaises(ValueError):self.compatible(producer)

    def test_restore_nonhead_preserves_own_class_head_and_BN(self):
        class Toy(nn.Module):
            def __init__(self):
                super().__init__();self.encoder=nn.Sequential(nn.Linear(2,3),nn.BatchNorm1d(3));self.aggregator=nn.Linear(3,5)
        model=Toy();head={n:t.clone() for n,t in model.aggregator.state_dict().items()}
        encoder=fit._state(model,exclude_head=True)
        encoder['encoder.1.running_mean'].fill_(2)
        fit.old_a._restore_nonhead(model,encoder)
        self.assertTrue(torch.equal(model.encoder[1].running_mean,torch.full((3,),2.)))
        self.assertTrue(all(torch.equal(t,head[n]) for n,t in model.aggregator.state_dict().items()))
        bad=dict(encoder);bad['aggregator.weight']=model.aggregator.weight.detach()
        with self.assertRaises(ValueError):fit.old_a._restore_nonhead(model,bad)


c_digest=c.digest


class AssetResolverTests(TestCase):
    def test_resolve_by_sealed_OOF_and_not_folder_discovery(self):
        direct={'complete_ref':ref('stage-a-complete.json'),'closeout_ref':ref('stage-a-closeout.json')}
        files={fit.Q2_CLOSE['path']:{'passed':True,'status':'complete','modules':{'DOM':{'complete':ref('module.json')}}},
            'fixture/module.json':{'selection':ref('selection.json')},
            'fixture/selection.json':{'sources':[ref('oof.json')]},
            'fixture/oof.json':{'inner_repeat':2,'recipe_id':RECIPES[0]['id'],'complete':ref('fit.json')},
            'fixture/fit.json':{'identity_context':{'inner_repeat':2,'recipe':RECIPES[0],'seed':20261112},
                                'stage_a_asset_receipt':direct}}
        with patch.object(fit,'_read',side_effect=lambda r,g=lambda:None:deepcopy(files[r['path']])):
            self.assertEqual(fit.resolve_q2_asset(reader(),RECIPES[0],20261112),direct)
            with self.assertRaises(fit.MissingInitializationAsset):fit.resolve_q2_asset(reader(),RECIPES[1],20261112)

    def test_final_missing_recipe_is_explicit_no_fallback(self):
        files={fit.Q2_CLOSE['path']:{'passed':True,'status':'complete','modules':{'DOM':{'complete':ref('module.json')}}},
            'fixture/module.json':{'final_model':ref('fit.json')},
            'fixture/fit.json':{'identity_context':{'inner_repeat':None,'recipe':RECIPES[1],'seed':20261113},
                                'stage_a_asset_receipt':{'complete_ref':ref('a'),'closeout_ref':ref('b')}}}
        with patch.object(fit,'_read',side_effect=lambda r,g=lambda:None:deepcopy(files[r['path']])):
            with self.assertRaises(fit.MissingInitializationAsset):fit.resolve_q2_asset(reader(inner=None),RECIPES[0],20261113)


if __name__=='__main__':
    import unittest
    unittest.main()
