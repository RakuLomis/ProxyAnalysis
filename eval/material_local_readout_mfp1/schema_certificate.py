"""Metadata/code-only historical Z167 layout certificate; no legacy imports.

This independent post-pilot supplement does not alter the executed snapshot.
Every read follows a digest already named by an authenticated ancestor.  No
new observed file hash is accepted as authority and no tensor reader exists.
"""
from __future__ import annotations
import ast
from pathlib import PurePosixPath
import common as c

MUR = 'outputs/material-utility-reference-mur1/run-01/full/inventory.json'
PTP = 'outputs/paired-prototype-transfer-20261024/run-01/manifests/contract.json'
CC = 'outputs/context-conditional-channel-20261019/run-01/manifests/contract.json'
PQ = 'outputs/protocol-positive-quantile-drift-20261019/run-01/manifests/contract.json'


def build(cfg):
    reads = []

    def obtain(name, expected, ancestry, code=False):
        p = PurePosixPath(name)
        c.require(not p.is_absolute() and '\\' not in name and ':' not in name
                  and '..' not in p.parts and str(p) == name, 'canonical schema ancestor path')
        c.require((code and name.endswith('.py')) or (not code and name.endswith('.json')),
                  'schema supplement may only read JSON metadata or authenticated Python text')
        path = c.checked(c.ROOT/name, expected, 'metadata-only Z167 producer-schema ancestry')
        c.event(operation='MFP1_schema_ancestor_read', path=name, sha256=expected, ancestry=ancestry,
                numerical=False, data_scope='source-schema-metadata', code_executed=False,
                query_payload_reads=0, H_payload_reads=0)
        reads.append(dict(path=name, sha256=expected, ancestry=ancestry, numerical=False))
        return path.read_text(encoding='utf-8-sig') if code else c.read(path)

    def child(name, parent, parent_path, field='fixed'):
        c.require(name in parent[field], 'schema ancestor is explicitly registered in '+parent_path)
        return obtain(name, parent[field][name], dict(parent=parent_path, field=field+'/'+name))

    c.require(MUR in cfg['fixed'], 'already authenticated MFP inventory binds MUR source inventory')
    mur = obtain(MUR, cfg['fixed'][MUR], dict(parent='MFP1 authenticated source inventory', field='fixed'))
    descriptor = mur['inherited_training_contract']
    rfd_name = descriptor['path']
    rfd = obtain(rfd_name, descriptor['sha256'], dict(parent=MUR, field='inherited_training_contract'))
    ptp = child(PTP, rfd, rfd_name)
    cc = child(CC, ptp, PTP)
    pq = child(PQ, cc, CC)
    c.require(pq.get('version') == 'PQ2-v1' and pq['representations']['Z167-POS'] == 167,
              'authenticated historical positive-support 167-dimensional producer')
    files = {}
    for leaf in ('common.py', 'representation.py'):
        name = 'eval/protocol_positive_quantile_drift/'+leaf
        c.require(name in pq['source_sha256'] and name in cc['fixed']
                  and pq['source_sha256'][name] == cc['fixed'][name],
                  'PQ2 executed code digest independently retained by CC1')
        text = obtain(name, pq['source_sha256'][name], dict(parent=PQ, field='source_sha256/'+name), code=True)
        files[leaf] = ast.parse(text, filename=name)

    def assignments(tree):
        return {node.targets[0].id: node.value for node in tree.body
                if isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)}

    def same(node, expression, message):
        expected = ast.parse(expression, mode='eval').body
        c.require(ast.dump(node, include_attributes=False) == ast.dump(expected, include_attributes=False), message)

    cm = assignments(files['common.py'])
    features = ast.literal_eval(cm['FEATURES'])
    c.require(features == ['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down',
                           'FR_packet_runs','R_unique_zero_runs'], 'historical ten-statistic order')
    same(cm['HIST'], "[f'h{j:02d}_{b:02d}' for j in range(10) for b in range(9 if j<4 else 10)]",
         'historical H96 block and bin order')
    summarize = next(node for node in files['representation.py'].body
                     if isinstance(node, ast.FunctionDef) and node.name == 'summarize')
    sm = assignments(summarize)
    same(sm['totals'], 'np.r_[np.log1p(v.sum(0)),np.log1p(len(v))]', 'historical T11 feature sums then F')
    same(sm['h107'], 'np.r_[h,totals]', 'historical H96 then T11 concatenation')
    returned = next(node.value for node in summarize.body if isinstance(node, ast.Return))
    c.require(isinstance(returned, ast.Dict), 'literal producer representation return map')
    members = {ast.literal_eval(key): val for key, val in zip(returned.keys, returned.values)}
    same(members['Z167-POS'], 'np.r_[h107,ep]', 'historical H96/T11/POS-Q60 concatenation')
    loop = next(node for node in summarize.body if isinstance(node, ast.For)
                and isinstance(node.target, ast.Name) and node.target.id == 'j')
    body = assignments(loop)
    same(body['edges'], '[1,256,1024,4096,16384,65536,262144,1048576] if j<4 else [1,2,3,4,8,16,32,64,128]',
         'historical first boundary1 and H96 bin counts')
    same(body['hh'], "np.bincount(np.searchsorted(edges,v[:,j],side='right'),minlength=len(edges)+1)/len(v)",
         'historical first bin is zero mass for nonnegative integer input')
    hist = [f'h{j:02d}_{b:02d}' for j in range(10) for b in range(9 if j < 4 else 10)]
    indices = [len(hist)+len(features), len(hist)+features.index('U_up'),
               len(hist)+features.index('U_down'), hist.index('h03_00')]
    c.require(indices == [106,98,99,27] and len(hist) == 96, 'historically certified POST-Q4 positions')
    return dict(passed=True,independent_metadata_supplement=True,executed_snapshot_modified=False,
                ancestry=reads,producer='PQ2-v1 retained by CC1/PTP1/RFD1/MUR1',
                features=features,histogram_names=hist,representation_columns=['Z167-POS_x%03d'%i for i in range(167)],
                representation_order=['H96','T11','Q60'],t11_slice=[96,107],q_indices=indices,
                q_names=['log1p_F','log1p_sum_U_up','log1p_sum_U_down','U_down_zero_bin'],
                historical_code_imported=False,historical_code_executed=False,
                tensor_reads=0,model_reads=0,kernel_reads=0,query_payload_reads=0,H_payload_reads=0,new_training=0)
