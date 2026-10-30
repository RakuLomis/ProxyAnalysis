"""OSC1 source-only metadata authority and unchanged training-cache reader."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import common

WVI='outputs/within-parent-spectral-intervention-wvi1/run-01'
WVI_SHA='21846a761296512cf0160db29fd93011cdb6723fd673dbc338c656ba681a668a'
STV='outputs/spectral-transfer-validation-stv1/run-01'


def _reader_module():
    complete=common.ROOT/WVI/'complete.json'
    common.checked(complete,WVI_SHA,'OSC1 pinned WVI final completion')
    receipt=common.read(complete)
    sealpath=common.ROOT/WVI/'contract-seal.json'
    common.checked(sealpath,receipt['files'][common.rel(sealpath)],'WVI immutable contract seal')
    seal=common.read(sealpath);cp=common.ROOT/WVI/'contract.json'
    common.checked(cp,seal['files'][common.rel(cp)],'WVI contract direct sealed member')
    cfg=common.read(cp);mp=common.ROOT/cfg['source_manifest']
    common.checked(mp,cfg['source_manifest_sha256'],'WVI inherited pure reader source manifest')
    manifest=common.read(mp)
    path=common.ROOT/'eval/within_parent_spectral_intervention_wvi1/frozen_inputs.py'
    common.checked(path,manifest['files']['frozen_inputs.py'],'certified pure cache reader source')
    spec=importlib.util.spec_from_file_location('_osc1_certified_reader',common.fs(path))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.OWN=common.rel(common.OUT)
    return module


def build(log,clock):
    mod=_reader_module()
    cfg=mod.build_inventory(common.ROOT,event_callback=log,guard_callback=clock.guard)
    fullpath=common.ROOT/STV/'full/contract.json'
    common.checked(fullpath,mod.FULL_CONTRACT_SHA,'STV full source contract')
    full=common.read(fullpath)
    cfg['fixed']=dict(full['fixed'])
    cfg['fixed'][common.rel(fullpath)]=mod.FULL_CONTRACT_SHA
    cfg['inherited_full_contract']=dict(path=common.rel(fullpath),sha256=mod.FULL_CONTRACT_SHA)
    cfg['sampling_sources']=full['sampling_sources']
    models_path=common.ROOT/STV/'full/models-complete.json'
    common.checked(models_path,cfg['anchors']['models_complete'],'STV final global model authority')
    models=common.read(models_path)
    descriptors={d['path']:d for d in cfg['inventory']}
    for e in models['endpoint_registry']:
        if not(e['material'] in ('RR','S') and e['rule']=='L'):
            continue
        tid=e['source_task_id'];seed=int(e.get('seed') or 0)
        common.require(seed==0 and e['accepted'] and e['optimizer']['accepted'], 'OSC1 existing RR/S L accepted')
        for name,digest,numeric in [(e['path'],e['sha256'],True),(e['metadata_path'],e['metadata_sha256'],False)]:
            common.require(models['files'][name]==digest,'OSC1 RR/S L global member SHA')
            descriptor=dict(path=name,sha256=digest,authority='STV globally sealed original source L',
                            numerical=numeric,capability='training',bytes=common.fs(common.ROOT/name).stat().st_size)
            descriptors[name]=descriptor
            if numeric:cfg['numerical_allowlist'][name]=digest
            else:common.checked(common.ROOT/name,digest,'RR/S L sidecar authority')
        compact=mod._compact_endpoint(e)
        cfg['entries'][tid]['models'][mod.model_key(e['material'],'L',0)]=dict(
            model=descriptors[e['path']],metadata=descriptors[e['metadata_path']],material=e['material'],rule='L',
            seed=0,fingerprint=e['fingerprint'],source_task_id=tid,design='O',endpoint=compact)
    common.require(all(len(e['models'])==16 for e in cfg['entries'].values()),'OSC1 sixteen unchanged old L/F per task')
    cfg['inventory']=list(descriptors.values())
    cfg['reference_endpoints']=[v['endpoint'] for e in cfg['entries'].values() for v in e['models'].values()]
    cfg.update(experiment='OSC1',version='OSC1-P0-P2-v1',authorized_stages=['P0','P1','P2'],
        full_authorized=False,pilot_limit_seconds=3600.,reserve_seconds=120.,
        expected_new_pilot_fits=192,expected_references_pilot=192,
        full_proposed_new_fits=1920,full_proposed_references=1920,
        query_numeric_allowed=False,source_query_pre_allowed=False,actual_H_allowed=False,
        target_U_training_numeric_allowed=False,new_source_paired_capability=False,
        new_C_loco_projection_authorized=True,new_full_C_kernel_fit=False,
        coefficient_policy='BW-max-alphaB-under-shrinkage; TC-U-trace-matched',
        science_seeds=[2026102701,2026102702,2026102703],
        plan=common.rel(common.PLAN),plan_sha256=common.sha(common.PLAN))
    return cfg,mod


def reader(cfg,mod,log,clock):
    return mod.Reader(common.ROOT,cfg,event_callback=log,guard_callback=clock.guard)
