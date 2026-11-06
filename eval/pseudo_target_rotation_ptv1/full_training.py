"""Run the remaining PTV1 roles with privately adapted pilot entry points."""
from __future__ import annotations

import ast
from copy import deepcopy
import hashlib
import math as numbers
from pathlib import Path
import sys
import types

try:
    from . import common as c
except ImportError:
    import common as c


ARMS = ('S', 'K00P', 'K11P', 'K11Pperm')
HARD_SECONDS = 14400.
FORECAST_SECONDS = 11520.
RESERVE_SECONDS = 300.
REWRITES = {
    'training_reader.py': {'configure': (
        ("{r['id'] for r in inventory['pilot_roles']}", 'c.allowed_ids()'),
        ('len(pilots) == 36', 'len(pilots) == 324'),
    )},
    'production_math.py': {
        'load': (("sys.modules.get('common') is c", "sys.modules.get('common') is c.base"),),
        'prepared_pool': (("{r['id'] for r in inventory['pilot_roles']}", 'c.allowed_ids()'),),
    },
    'pilot_new.py': {'run': (
        ("{r['id']: r for r in inventory['pilot_new_roles']}", 'c.allowed_roles(historical=False)'),
        ('len(allowed) == 24', 'len(allowed) == 216'),
    )},
    'pilot_reference.py': {'reference': (
        ("{r['id'] for r in inventory['pilot_old_roles']}", 'c.allowed_ids(historical=True)'),
    )},
}


def _require_contract(value, inventory):
    c.require(value.get('experiment') == 'PTV1' and value.get('phase') == 'P2-P3'
              and value.get('full_round_authorized') is True, 'explicit PTV1 full-round contract')
    c.require(value.get('hard_seconds') == HARD_SECONDS
              and value.get('forecast_gate_seconds') == FORECAST_SECONDS
              and value.get('reserve_seconds') == RESERVE_SECONDS, 'approved full budget and reserve')
    for key in ('actual_H_allowed', 'actual_H_pre_allowed', 'source_query_pre_allowed',
                'target_U_training_numeric_allowed', 'source_query_decode_allowed'):
        c.require(value.get(key) is False, 'closed full training capability ' + key)
    c.require(value.get('source_query_enabled_after_models_seal') is True,
              'source query post remains gated by the complete model matrix')
    inherited = value.get('inherited_seconds')
    c.require(isinstance(inherited, (float, int)) and numbers.isfinite(inherited)
              and 0 < inherited < FORECAST_SECONDS and isinstance(value.get('active_started_at'), str),
              'bounded cumulative activity and explicit launch anchor')
    roles = {role['id']: role for role in inventory['roles']}
    pilot = {role['id']: role for role in inventory['pilot_roles']}
    c.require(len(roles) == 360 and len(pilot) == 36
              and all(roles.get(sid) == role for sid, role in pilot.items()), 'exact P0 source-role registry')
    remaining = {sid: role for sid, role in roles.items() if sid not in pilot}
    for key, expect in [('all_role_ids', roles), ('pilot_role_ids', pilot), ('remaining_role_ids', remaining)]:
        supplied = value.get(key, [])
        c.require(isinstance(supplied, list) and len(supplied) == len(expect) and set(supplied) == set(expect),
                  'full authorization equals P0 registry partition ' + key)
    c.require(len(remaining) == 324
              and sum(role['is_historical_direction'] for role in remaining.values()) == 108,
              '108 historical and 216 new authorized directions')
    return remaining


def _read_descriptor(descriptor, purpose):
    return c.auth_json(c.ROOT / c.canonical(descriptor['path']), descriptor['sha256'], purpose)


def _bound(receipt, descriptor):
    return receipt['files'].get(descriptor['path']) == descriptor['sha256']


def _source_manifest(contract, inventory):
    seals = contract['seals']
    c.require(set(seals) == {'preparation', 'P0', 'pilot', 'forecast'}, 'four authorized full ancestry descriptors')
    preparation = _read_descriptor(seals['preparation'], 'frozen PTV1 preparation ancestry')
    p0 = _read_descriptor(seals['P0'], 'frozen PTV1 P0 ancestry')
    pilot = _read_descriptor(seals['pilot'], 'frozen PTV1 pilot closeout ancestry')
    forecast = _read_descriptor(seals['forecast'], 'frozen PTV1 full-round forecast')
    c.require(preparation['passed'] and p0['passed'] and p0['metadata_only']
              and _bound(preparation, seals['P0']) and pilot['passed'] and pilot['execution_passed']
              and pilot['verified_roles'] == 36 and pilot['verified_endpoints'] == 144
              and _bound(pilot, seals['forecast']), 'positive preparation and pilot ancestry with 144 accepted endpoints')
    c.require(forecast['available'] and float(forecast['conservative_cumulative_seconds']) <= FORECAST_SECONDS
              and contract['inherited_seconds'] >= pilot['cumulative_activity_seconds'],
              'accepted forecast and cumulative prior work')
    inventory_name = c.rel(c.OUT / 'P0/inventory.json')
    c.require(c.auth_json(c.ROOT / inventory_name, p0['files'][inventory_name],
                          'same frozen PTV1 P0 role and capability inventory') == inventory,
              'full execution receives the exact P0 inventory')
    summary_name = c.rel((c.ROOT / seals['pilot']['path']).parent / 'summary.json')
    summary = c.auth_json(c.ROOT / summary_name, pilot['files'][summary_name], 'sealed PTV1 pilot execution summary')
    execution = _read_descriptor(summary['source_seals']['execution'], 'original executed pilot source files')
    c.require(execution['passed'] and _bound(execution, seals['preparation']),
              'pilot execution belongs to the same preparation lineage')
    files = {}
    for name in ('common.py', 'production_math.py', 'training_reader.py', 'risk_math.py',
                 'pilot_new.py', 'pilot_reference.py'):
        origin = execution if name.startswith('pilot_') else preparation
        path = c.CODE / name
        digest = origin['files'][c.rel(path)]
        c.checked(path, digest, 'unchanged authorized source ' + name)
        files[name] = dict(path=c.rel(path), sha256=digest)
    return files


class _Authority:
    """A private common binding for the full training reader and support modules."""

    base = c

    def __init__(self, contract_path, digest, contract, roles):
        self.path = contract_path
        self.digest = digest
        self.contract = contract
        self.roles = roles

    def __getattr__(self, name):
        return getattr(c, name)

    def science_authorized(self):
        c.guard()
        c.checked(self.path, self.digest, 'same explicit full training authorization')
        return deepcopy(self.contract)

    def allowed_roles(self, historical=None):
        if historical is None:
            return self.roles
        return {sid: role for sid, role in self.roles.items() if role['is_historical_direction'] is historical}

    def allowed_ids(self, historical=None):
        return set(self.allowed_roles(historical))

    def load_module(self, name, path, expected_sha=None):
        c.require(expected_sha is not None, 'private support imports must have certified source bytes')
        module = c.load_module('_ptv1_full_' + name.lstrip('_'), path, expected_sha)
        if hasattr(module, 'c'):
            c.require(module.c is c, 'support source originally imports the same PTV1 common')
            module.c = self
        return module


class _ReplaceExpression(ast.NodeTransformer):
    def __init__(self, old, new):
        self.old = ast.dump(ast.parse(old, mode='eval').body)
        self.new = new
        self.count = 0

    def visit(self, node):
        if isinstance(node, ast.expr) and ast.dump(node) == self.old:
            self.count += 1
            return ast.copy_location(ast.parse(self.new, mode='eval').body, node)
        return super().visit(node)


def _adapt(tree, filename):
    for function_name, replacements in REWRITES[filename].items():
        candidates = [node for node in tree.body
                      if isinstance(node, ast.FunctionDef) and node.name == function_name]
        c.require(len(candidates) == 1, 'exact original scope entry point ' + function_name)
        for old, new in replacements:
            rewrite = _ReplaceExpression(old, new)
            rewrite.visit(candidates[0])
            c.require(rewrite.count == 1, 'one auditable scope-expression replacement ' + old)
    imports = [node for node in tree.body if isinstance(node, ast.Try)
               and any(isinstance(child, ast.alias) and child.name == 'common' and child.asname == 'c'
                       for child in ast.walk(node))]
    c.require(len(imports) == 1, 'one original common import to replace with isolated full authority')
    tree.body.remove(imports[0])
    return ast.fix_missing_locations(tree)


def _load_private(name, descriptor, authority, **imports):
    path = c.checked(c.ROOT / c.canonical(descriptor['path']), descriptor['sha256'],
                     'frozen pilot source before private scope adaptation')
    tree = _adapt(ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path)), name)
    module_name = '_ptv1_full_' + name.removesuffix('.py')
    module = types.ModuleType(module_name)
    module.__file__ = str(path)
    module.__dict__.update(c=authority, **imports)
    sys.modules[module_name] = module
    exec(compile(tree, str(path), 'exec'), module.__dict__)
    return module


class Runner:
    def __init__(self, inventory, contract_path, contract_sha256, attempt_dir):
        self.inventory = inventory
        self.attempt = Path(attempt_dir).absolute()
        contract_path = Path(contract_path).absolute()
        c.require(self.attempt.is_relative_to((c.OUT / 'full').absolute())
                  and contract_path == self.attempt / 'contract.json', 'explicit owned full attempt contract path')
        c.require(c._clock is not None, 'full coordinator initializes the cumulative activity guard')
        contract = c.auth_json(contract_path, contract_sha256, 'approved immutable PTV1 full training contract')
        roles = _require_contract(contract, inventory)
        self.contract = c.descriptor(contract_path)
        self.authority = _Authority(contract_path, contract_sha256, contract, deepcopy(roles))
        self.authority.science_authorized()
        self.sources = _source_manifest(contract, inventory)
        self.adapter = c.descriptor(Path(__file__))
        risk = self.authority.load_module('risk_math', c.ROOT / self.sources['risk_math.py']['path'],
                                          self.sources['risk_math.py']['sha256'])
        production = _load_private('production_math.py', self.sources['production_math.py'], self.authority)
        self.reader = _load_private('training_reader.py', self.sources['training_reader.py'], self.authority)
        self.reference = _load_private('pilot_reference.py', self.sources['pilot_reference.py'],
                                       self.authority, risk_math=risk)
        self.new = _load_private('pilot_new.py', self.sources['pilot_new.py'], self.authority,
                                 risk_math=risk, production_math=production)
        original_signature = self.new._signature

        def signature(*args):
            return dict(original_signature(*args), full_contract=self.contract, full_adapter=self.adapter)

        self.new._signature = signature
        self.reader.configure(inventory, sorted(roles))
        self.math = production.load(inventory)
        self._pool = None

    def make_pool(self):
        if self._pool is None:
            self._pool = self.new.make_pool(self.math)
        return self._pool

    def close(self):
        if self._pool is None:
            return dict(passed=True, initialized=False)
        return self._pool.close()

    def run(self, role, pool=None):
        self.authority.science_authorized()
        c.require(self.authority.roles.get(role['id']) == role, 'exact remaining full role object')
        key = hashlib.sha256(role['id'].encode()).hexdigest()[:20]
        directory = self.attempt / 'training-roles' / key
        marker = directory / 'complete.json'
        summary = directory / 'summary.json'
        binding = dict(role_id=role['id'], full_contract=self.contract, full_adapter=self.adapter)
        if c.fs(marker).exists():
            seal = c.verify_receipt(marker)
            c.require(all(seal.get(k) == v for k, v in binding.items()), 'complete role belongs to same full contract')
            result = c.auth_json(summary, seal['files'][c.rel(summary)], 'same accepted full training role')
            c.require(result['passed'] and result['role_id'] == role['id']
                      and tuple(e['arm'] for e in result['endpoints']) == ARMS
                      and all(_bound(seal, e[k]) for e in result['endpoints']
                              for k in ('model', 'metadata', 'complete')), 'all four sealed compatible endpoints')
            return dict(result, full_role_complete=c.descriptor(marker), reused_completed_role=True,
                        new_fits_this_call=0)
        if role['is_historical_direction']:
            c.require(not c.fs(self.attempt / 'references' / key).exists(),
                      'preserve incomplete historical replay in its original attempt')
            result = self.reference.run(self.inventory, role, self.math, self.reader, self.attempt)
        else:
            result = self.new.run(self.inventory, role, self.math, self.reader, self.attempt,
                                  pool=self.make_pool() if pool is None else pool)
        c.require(result['passed'] and result['role_id'] == role['id']
                  and tuple(e['arm'] for e in result['endpoints']) == ARMS, 'four accepted endpoints before full role seal')
        endpoint_files = [c.ROOT / c.canonical(e[k]['path']) for e in result['endpoints']
                          for k in ('model', 'metadata', 'complete')]
        # The original new-role seal directly binds its complete material, so
        # the full wrapper can authenticate it without reading its tensors.
        files = [*endpoint_files, self.attempt / 'contract.json', Path(__file__)]
        if 'complete' in result:
            files.append(c.ROOT / c.canonical(result['complete']['path']))
        c.immutable(summary, result)
        c.seal(marker, [*files, summary], **binding, accepted_arms=list(ARMS))
        return dict(result, full_role_complete=c.descriptor(marker))


def configure(inventory, contract_path, contract_sha256, attempt_dir):
    return Runner(inventory, contract_path, contract_sha256, attempt_dir)


def engineering():
    """Check the private scope rewrites and contract partition using metadata only."""
    for filename in REWRITES:
        source = (c.CODE / filename).read_text(encoding='utf-8-sig')
        compile(_adapt(ast.parse(source), filename), filename, 'exec')
    roles = [dict(id=f'role-{i:03d}', is_historical_direction=i < 120) for i in range(360)]
    pilot = roles[:12] + roles[120:144]
    remaining = [r for r in roles if r not in pilot]
    inventory = dict(roles=roles, pilot_roles=pilot)
    contract = dict(experiment='PTV1', phase='P2-P3', full_round_authorized=True,
                    hard_seconds=14400., forecast_gate_seconds=11520., reserve_seconds=300.,
                    inherited_seconds=2262., active_started_at='synthetic',
                    all_role_ids=[r['id'] for r in roles], pilot_role_ids=[r['id'] for r in pilot],
                    remaining_role_ids=[r['id'] for r in remaining], actual_H_allowed=False,
                    actual_H_pre_allowed=False, source_query_pre_allowed=False,
                    target_U_training_numeric_allowed=False, source_query_decode_allowed=False,
                    source_query_enabled_after_models_seal=True)
    eligible = _require_contract(contract, inventory)
    c.require(len(eligible) == 324 and not set(eligible) & set(contract['pilot_role_ids']),
              'pilot cannot inherit full execution authority')
    for wrong in (dict(contract, source_query_decode_allowed=True),
                  dict(contract, remaining_role_ids=contract['pilot_role_ids'] + contract['remaining_role_ids'][36:]),
                  dict(contract, full_round_authorized=False)):
        try:
            _require_contract(wrong, inventory)
        except RuntimeError:
            continue
        raise RuntimeError('PTV1 synthetic wrong authority was accepted')
    return dict(passed=True, synthetic_only=True, fixed_roles=360, remaining=324,
                historical_replays=108, new_roles=216, rewrite_count=7,
                exact_contract_partition=True, forbidden_capabilities_rejected=True,
                frozen_source_writes=0, numerical_payload_decodes=0, new_fits=0)
