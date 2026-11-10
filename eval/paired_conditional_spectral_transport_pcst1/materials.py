"""PCST1 training capabilities and aggregate-only post connection spectra."""

from copy import deepcopy
import hashlib
import importlib.util
from pathlib import PurePosixPath
import sys
from types import ModuleType
from uuid import uuid4


PTV = 'outputs/pseudo-target-rotation-ptv1/run-01'
P0 = f'{PTV}/P0/complete.json'
P0_SHA = 'b918ca36156ccd9fc0a63444c4276ef5699d37780d439ef162fa7c8df47ada7c'
PTV_FULL = f'{PTV}/full/f1-01/complete.json'
PTV_FULL_SHA = 'c3539dc472002219c4d0f8fde7eb02893df2a3775efd07b4a49edfc90be1eaf1'
PTV_READER = 'eval/pseudo_target_rotation_ptv1/training_reader.py'
CC1_CONTRACT = 'outputs/context-conditional-channel-20261019/run-01/manifests/contract.json'
CC1_SOURCES = tuple(f'eval/context_conditional_channel/{name}.py'
                    for name in ('prepare', 'representation', 'feasible_connection'))
NATIVE = 'outputs/protocol-probability-drift-20261004/run-01/features/paired-flow-features.parquet'
ATOMIC = tuple(f'{stat}_{direction}' for stat in ('W', 'P', 'U', 'E', 'R_unique', 'R_packet')
               for direction in ('up', 'down'))
POST_META = ('session_id', 'protocol', 'content_id', 'label_id', 'repetition')
POST_COLUMNS = (*POST_META, *(f'post_{column}' for column in ATOMIC))
IDENTITY = ('visit_token', 'protocol', 'content_id', 'label_id')
POS = tuple(f'Z167-POS_x{j:03d}' for j in range(167))
PACKAGES = ('source-pre', 'source-post', 'C-post', 'C-paired', 'source-pre-flow')


def require(ok, message):
    if not bool(ok):
        raise RuntimeError(f'PCST1 materials: {message}')


def canonical(name):
    require(isinstance(name, str) and name and '\\' not in name and ':' not in name,
            'canonical relative source capability')
    path = PurePosixPath(name)
    require(not path.is_absolute() and path.as_posix() == name and
            all(part not in ('.', '..') for part in path.parts), 'source path alias')
    return name


def _direct(common, seal, name, purpose):
    return common.auth_json(common.ROOT / canonical(name), seal['files'][name], purpose)


def _token(prefix, value):
    return hashlib.sha256((prefix + str(value)).encode()).hexdigest()


def _role_policy(role):
    train, C, U, query = (set(role[key]) for key in
                          ('train_contents', 'C_contents', 'U_contents', 'validation_contents'))
    require(role['level'] == role['kind'] == 'source' and role['target'] == role['query_deployment']
            and role['role_target'] == role['excluded_deployment']
            and len(role['sources']) == 2
            and len({role['target'], role['excluded_deployment'], *role['sources']}) == 4,
            'exact two-source, pseudo-target and excluded-deployment policy')
    require(len(train) == 18 and len(C) == 12 and len(U) == 6 and len(query) == 6
            and not C & U and C | U == train and not train & query, 'whole-content role isolation')


def certify(common):
    """Validate metadata and an authenticated native footer without decoding any row."""
    import pyarrow.parquet as pq

    common.guard()
    seal = common.auth_json(common.ROOT / P0, P0_SHA, 'PCST1 frozen PTV1 P0 authority')
    require(seal['passed'] and seal['metadata_only'] and seal['numerical_payload_decodes'] == 0,
            'PTV1 metadata-only P0')
    inventory_name = f'{PTV}/P0/inventory.json'
    inventory = _direct(common, seal, inventory_name, 'same original PTV1 inventory')
    full = common.auth_json(common.ROOT / PTV_FULL, PTV_FULL_SHA, 'PTV1 completed role lineage')
    require(full['passed'] and full['completed'] and full['roles'] == 360, 'PTV1 source completion')
    full_contract = _direct(common, full, f'{PTV}/full/f1-01/contract.json', 'PTV1 full role contract')
    preparation_ref = full_contract['seals']['preparation']
    preparation = common.auth_json(common.ROOT / canonical(preparation_ref['path']),
                                   preparation_ref['sha256'], 'PTV1 sealed reader source lineage')
    require(preparation['passed'] and preparation['files'].get(P0) == P0_SHA,
            'preparation directly binds same P0')
    common.checked(common.ROOT / PTV_READER, preparation['files'][PTV_READER], 'sealed training reader source')
    cfg = inventory['inherited_metadata']['cfg']
    cc1 = common.auth_json(common.ROOT / CC1_CONTRACT, cfg['fixed'][CC1_CONTRACT],
                           'CC1 contract bound in historical PTV1 inventory')
    producer_sources = {name: cc1['source_sha256'][name] for name in CC1_SOURCES}
    for name, expected in producer_sources.items():
        common.checked(common.ROOT / name, expected, 'original CC1 producer and paired-identity implementation')
    digest = cc1['fixed'][NATIVE]
    native = common.checked(common.ROOT / NATIVE, digest, 'CC1 contract-bound native file, opaque hash')
    footer = pq.ParquetFile(str(native))
    schema = footer.schema_arrow
    require(set(POST_COLUMNS) <= set(schema.names), 'required native post projection columns in footer')
    require(footer.metadata.num_rows > 0, 'positive native footer row count')
    old_ids = set(inventory['old_ids'])
    pilot_ids = {role['id'] for role in inventory['pilot_roles']}
    roles = inventory['roles']
    by_id = {role['id']: role for role in roles}
    require(len(roles) == len(by_id) == 360 and len(old_ids) == 120 and len(pilot_ids) == 36
            and pilot_ids == {r['id'] for r in roles if r['outer'] == 0 and r['inner_index'] == 1},
            'exact PTV1 source roster and fixed f0/i1 pilot')
    seen_packages = {}
    query_metadata = {}
    for role in roles:
        _role_policy(role)
        sid = role['id']
        for name in PACKAGES:
            parts = inventory['package_recipes'][sid][name]['parts']
            descriptors = ([cfg['packages'][sid][name]] if sid in old_ids else
                           [part['descriptor'] for part in parts])
            for item in descriptors:
                file, sidecar = item['path'], item['metadata_path']
                require(cfg['fixed'][canonical(file)] == item['sha256'] and
                        cfg['fixed'][canonical(sidecar)] == item['metadata_sha256'], 'sealed training package')
                if file not in seen_packages:
                    md = common.auth_json(common.ROOT / sidecar, item['metadata_sha256'],
                                          'training package producer metadata, no rows decoded')
                    require(md['sha256'] == item['sha256'] and md['kind'] == name and
                            md['rows'] == item['expected_rows'] and md['columns'] == item['columns'],
                            'training package producer metadata identity')
                    require((common.ROOT / file).is_file(), 'sealed training package is available')
                    seen_packages[file] = item['sha256']
        q = inventory['query_candidates'][sid]
        require(q['query_deployment'] == role['target'] and q['validation_contents'] == role['validation_contents']
                and q['metadata_only'] and q['post_requires_all_model_seal']
                and q['label_requires_all_prediction_seal'], 'separate query capability barriers')
        for kind in ('post', 'label'):
            item = q[kind]
            sidecar, file = item['metadata_path'], item['path']
            require(cfg['evaluation_fixed'][canonical(sidecar)] == item['metadata_sha256'] and
                    cfg['evaluation_fixed'][canonical(file)] == item['sha256'], 'query producer metadata lineage')
            if sidecar not in query_metadata:
                meta = common.auth_json(common.ROOT / sidecar, item['metadata_sha256'],
                                        'query package metadata only, no payload open')
                require(meta['rows'] == 24 and meta['sha256'] == item['sha256'], 'query metadata identity')
                if kind == 'post':
                    require(set((*POS, 'visit_id', 'F')) <= set(meta['columns']), 'query post summary schema')
                query_metadata[sidecar] = item['metadata_sha256']
    c_scopes = {(r['target'], tuple(sorted(r['C_contents']))) for r in roles}
    certificate = dict(passed=True, metadata_only=True, role_count=len(roles), pilot_role_ids=sorted(pilot_ids),
                       unique_full_C_scopes=len(c_scopes), cc1_producer_sources=producer_sources,
                       training_package_descriptors=len(seen_packages),
                       query_package_metadata_descriptors=len(query_metadata), native_path=NATIVE,
                       native_sha256=digest, native_footer_rows=footer.metadata.num_rows,
                       native_post_columns=list(POST_COLUMNS), ptv_reader_path=PTV_READER,
                       ptv_reader_sha256=preparation['files'][PTV_READER], ptv_p0_path=P0,
                       ptv_p0_sha256=P0_SHA, ptv_inventory_path=inventory_name,
                       ptv_inventory_sha256=seal['files'][inventory_name], cc1_contract_path=CC1_CONTRACT,
                       cc1_contract_sha256=cfg['fixed'][CC1_CONTRACT], numerical_payload_decodes=0,
                       source_query_numeric_reads=0, query_label_reads=0, query_pre_reads=0,
                       H_reads=0, target_U_training_numeric_reads=0, query_reader_implemented=False)
    common.event(operation='PCST1_P0_material_certificate', **certificate)
    return inventory, certificate


def _post_predicate(protocols, contents):
    import pyarrow.dataset as ds

    require(protocols and contents, 'explicit post protocol and content predicates')
    return ds.field('protocol').isin(list(protocols)) & ds.field('content_id').isin(list(contents))


def _private_reader(common, certificate, science_authorized, full_ids=None):
    """Load original reader code in a private package without importing PTV1 common."""
    module_name = f'_pcst1_material_reader_{uuid4().hex}'
    namespace = ModuleType(module_name)
    namespace.__path__ = []
    authority = ModuleType(f'{module_name}.common')
    authority.ROOT, authority.OUT = common.ROOT, common.ROOT / PTV
    authority.science_authorized, authority.guard, authority.event = science_authorized, common.guard, common.event
    authority.require, authority.auth_json, authority.checked = require, common.auth_json, common.checked
    authority.rel = common.rel

    def verify_receipt(path):
        require(common.rel(path) == P0, 'reader can certify only its historical P0 receipt')
        return common.auth_json(path, P0_SHA, 'legacy reader original PTV1 P0 metadata only')

    authority.verify_receipt = verify_receipt
    path = common.checked(common.ROOT / PTV_READER, certificate['ptv_reader_sha256'], 'private training reader code')
    spec = importlib.util.spec_from_file_location(f'{module_name}.reader', path)
    reader = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = namespace
    sys.modules[authority.__name__] = authority
    try:
        if full_ids is None:
            spec.loader.exec_module(reader)
        else:
            contract = science_authorized()
            require(contract.get('full_authorized') is True and len(full_ids) == 360
                    and full_ids == set(contract['role_ids']), 'explicit full training scope authority')
            authority.allowed_ids = lambda: frozenset(full_ids)
            source = path.read_text(encoding='utf-8-sig')
            for before, after in (
                ("{r['id'] for r in inventory['pilot_roles']}", 'c.allowed_ids()'),
                ('len(pilots)==36', 'len(pilots)==360'),
            ):
                require(source.count(before) == 1, 'one exact legacy scope adaptation')
                source = source.replace(before, after)
            exec(compile(source, str(path), 'exec'), reader.__dict__)
            common.event(operation='PCST1_private_reader_full_scope', authorized_roles=360,
                         previous_source_sha256=certificate['ptv_reader_sha256'],
                         adapted_source_sha256=hashlib.sha256(source.encode('utf8')).hexdigest(),
                         predicates_changed=False, columns_changed=False, query_reader=False)
    finally:
        del sys.modules[authority.__name__]
        del sys.modules[module_name]
    return reader


class TrainingMaterials:
    """Explicit approved training scopes. Post projections return visit aggregates."""

    def __init__(self, common, inventory, certification, science_authorized, codec, representation, *, full=False):
        self.common = common
        self.certificate = deepcopy(certification)
        self.science_authorized = science_authorized
        self.codec = codec
        self.representation = representation
        self.authorized = {r['id']: deepcopy(r) for r in inventory['roles' if full else 'pilot_roles']}
        expected = set(science_authorized()['role_ids'] if full else self.certificate['pilot_role_ids'])
        require(set(self.authorized) == expected and len(self.authorized) == (360 if full else 36),
                'numeric adapter permits only the sealed role roster')
        self._reader = _private_reader(common, certification, science_authorized, expected if full else None)
        self._reader.configure(inventory, sorted(self.authorized))
        self._stats = dict(post_training_arrow_reads=0, target_pre_only_arrow_reads=0, post_bags_replayed=0,
                           max_Z167_error=0., source_query_numeric_reads=0, query_label_reads=0,
                           query_pre_reads=0, H_reads=0, target_U_training_numeric_reads=0)

    def _scope(self, role):
        authority = self.science_authorized()
        self.common.guard()
        require(isinstance(role, dict) and self.authorized.get(role.get('id')) == role
                and role['id'] in authority['role_ids'],
                'exact certified pilot role object')
        _role_policy(role)

    def package(self, role, name):
        self._scope(role)
        require(name in PACKAGES, 'fixed training packages only')
        return self._reader.package(role, name)

    def target_atomic(self, role, kind='P', contents=None):
        self._scope(role)
        return self._reader.target_atomic(role, kind=kind, contents=contents)

    def source_atomic(self, role):
        self._scope(role)
        return self._reader.source_atomic(role)

    def target_pre(self, role, contents):
        """Read lawful held-C pre only, retaining the paired producer's visit key."""
        import pyarrow.dataset as ds

        self._scope(role)
        selected = self._reader._contents(role, 'C-paired', contents)
        parts = self._reader._parts(role, 'C-paired')
        require(len(parts) == 1, 'target C has one certified producer')
        producer, item = self._reader._part_policy(role, 'C-paired', parts[0])
        md = self.common.auth_json(self.common.ROOT / item['metadata_path'], item['metadata_sha256'],
                                   'certified target-C paired package sidecar')
        cols = ['content_token', 'local_visit', *(f'pre_{column}' for column in ATOMIC)]
        require(md['role_id'] == producer['id'] and md['sha256'] == item['sha256'] and
                set(cols) <= set(md['columns']), 'exact target-C pre-only projection')
        source = self.common.checked(self.common.ROOT / item['path'], item['sha256'], 'held-C pre-only package')
        filt = self._reader._predicate('C-paired', None, selected)
        frame = ds.dataset(str(source), format='parquet').to_table(columns=cols, filter=filt).to_pandas()
        self.common.guard()
        require(set(frame.content_token) == {_token('pq-content:', key) for key in selected} and
                frame.groupby('content_token').local_visit.nunique().eq(4).all() and
                frame.local_visit.nunique() == len(selected) * 4 and not frame.isna().any().any(),
                'target pre-only role coverage')
        frame.columns = ['content_token', 'local_visit', *ATOMIC]
        self._stats['target_pre_only_arrow_reads'] += 1
        self.common.event(operation='PCST1_C_pre_projection', role_id=role['id'], columns=cols,
                          path=item['path'], sha256=item['sha256'], content_count=len(selected),
                          visits=len(selected) * 4, rows=len(frame), filtered_before_numeric=True)
        return frame

    def _post_block(self, role, name, coordinates, frequencies):
        import numpy as np
        import pyarrow.dataset as ds
        import torch
        from . import spectrum

        self._scope(role)
        require(name in ('source-post', 'C-post'), 'training-only post bag')
        require(frequencies.shape == (24, 12) and frequencies.dtype == torch.float64 and frequencies.is_cuda,
                'production post spectrum requires 24 fixed CUDA64 angular frequencies')
        protocols = role['sources'] if name == 'source-post' else [role['target']]
        contents = role['train_contents'] if name == 'source-post' else role['C_contents']
        require(not set(contents) & set(role['validation_contents']) and
                role['excluded_deployment'] not in protocols and
                (role['target'] not in protocols or not set(contents) & set(role['U_contents'])),
                'post projection excludes H, query and target U')
        native = self.common.checked(self.common.ROOT / NATIVE, self.certificate['native_sha256'],
                                     'authenticated native post aggregate producer')
        frame = ds.dataset(str(native), format='parquet').to_table(
            columns=list(POST_COLUMNS), filter=_post_predicate(protocols, contents)).to_pandas()
        self.common.guard()
        require(set(frame.protocol) == set(protocols) and set(frame.content_id) == set(contents) and
                not frame.isna().any().any(), 'native post projection coverage')
        frame['visit_token'] = frame.pop('session_id').map(lambda key: _token('pq1-post:', key))
        visits = frame[[*IDENTITY, 'repetition']].drop_duplicates()
        repeats = visits.groupby(['protocol', 'content_id']).repetition.agg(set)
        require(visits.visit_token.is_unique and repeats.map(lambda values: values == {1, 2, 3, 4}).all()
                and len(visits) == len(protocols) * len(contents) * 4, 'four original side-specific parent visits')
        reference = self.package(role, name).set_index('visit_token')
        require(set(visits.visit_token) == set(reference.index), 'same post parent roster as PTV1 summary')
        matched = visits.set_index('visit_token').loc[reference.index, list(IDENTITY[1:])]
        require(matched.astype(str).equals(reference[list(IDENTITY[1:])].astype(str)),
                'parent metadata agrees with original summary')
        by_visit = frame.groupby('visit_token', sort=False).indices
        atoms = frame[[f'post_{column}' for column in ATOMIC]].copy()
        atoms.columns = list(ATOMIC)
        x = torch.as_tensor(atoms.to_numpy(dtype=np.float64), dtype=torch.float64, device=frequencies.device)
        encoded = self.codec.encode(x)
        replay = []
        result = {}
        for key in reference.index:
            self.common.guard()
            positions = by_visit[key]
            part = atoms.iloc[positions]
            summary = self.representation.summarize(self.representation.from_atomic(part))
            require(summary['F'] == len(part), 'summarized connection count')
            replay.append(summary['Z167-POS'])
            index = torch.as_tensor(positions, dtype=torch.long, device=encoded.device)
            values = spectrum.visit_spectrum(encoded[index], coordinates, frequencies)
            require(values.shape == (48,) and torch.isfinite(values).all(), 'finite post bag spectrum')
            result[key] = values
        old = reference[list(POS)].to_numpy(dtype=np.float64)
        actual = np.stack(replay)
        error = float(np.max(np.abs(actual - old)))
        require(np.array_equal(actual, old), f'original Z167 replay mismatch, max {error}')
        self._stats['post_training_arrow_reads'] += 1
        self._stats['post_bags_replayed'] += len(result)
        self._stats['max_Z167_error'] = max(self._stats['max_Z167_error'], error)
        self.common.event(operation='PCST1_post_bag_projection', role_id=role['id'], package=name,
                          path=NATIVE, sha256=self.certificate['native_sha256'], columns=list(POST_COLUMNS),
                          protocols=protocols, contents=contents, atom_rows=len(frame), visits=len(result),
                          filtered_before_numeric=True, output_is_aggregate_only=True,
                          max_Z167_error=error, same_connection_counts=True)
        return result

    def post_spectra(self, role, coordinates, frequencies):
        return {name: self._post_block(role, name, coordinates, frequencies)
                for name in ('source-post', 'C-post')}

    def access_snapshot(self):
        return dict(self._stats, inherited_training_reader=self._reader.access_snapshot())

    def clear_cache(self):
        self._reader.clear_cache()


def synthetic_test():
    """Typed in-memory Arrow filters reject forbidden role rows and pre columns."""
    import pyarrow as pa
    import pyarrow.dataset as ds

    data = pa.table(dict(protocol=['source', 'source', 'target', 'target', 'target', 'excluded'],
                         content_id=['train', 'query', 'C', 'U', 'query', 'train'],
                         post_W_up=[1, 2, 3, 4, 5, 6], pre_W_up=[7, 8, 9, 10, 11, 12]))
    source = ds.dataset(data).to_table(columns=['post_W_up'], filter=_post_predicate(['source'], ['train']))
    target = ds.dataset(data).to_table(columns=['post_W_up'], filter=_post_predicate(['target'], ['C']))
    require(source.to_pydict() == {'post_W_up': [1]} and target.to_pydict() == {'post_W_up': [3]},
            'post projection excludes query, target U, excluded deployment and every pre column')
    require(_token('pq1-pre:', 'example') != _token('pq1-post:', 'example'), 'side-specific token isolation')
    return dict(passed=True, synthetic_only=True, projected_values=[1, 3], numerical_payload_decodes=0)
