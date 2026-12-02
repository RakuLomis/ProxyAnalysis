"""Authorized capture-to-packet-cache projection; no trained representations."""
from collections import defaultdict
import gzip
import json
from pathlib import Path
import time

from . import common as c, inventory
from .contract import FIELDS
from .packet_sampler import select_parent_packets
from .schedules import require_read


def _quality(certificate,summary):
    from .cache_recovery import require_cache_quality
    try:
        require_cache_quality(certificate,summary)
    except ValueError as error:
        raise RuntimeError(str(error)) from error


def extract_authorized(book, row, side, capability, clock, *, scope_id='S2-DOM-pooled-1', inner_repeat=2, split='train'):
    from .extract_fields_v2 import extract
    import pyarrow as pa
    import pyarrow.parquet as pq

    sid=row['session_id']
    require_read(capability,arm=capability.arm,side=side,session_id=sid,split=split)
    source=book['captures'][sid][side]
    folder=c.OUT/'cache'/sid/side
    complete_path=folder/'complete.json'
    from . import extract_fields_v2 as extract_fields, extract_fields as tcp_base, tls_stream, packet_sampler, contract, tcp_control
    compatibility=dict(contract=c.digest(contract.definition()),
        tcp_control_policy='zero_window_probe_v1',
        source={name:c.file_hash(module.__file__) for name,module in
                (('extract',extract_fields),('tcp_base',tcp_base),('tls',tls_stream),('sampler',packet_sampler),('tcp_control',tcp_control))})
    if c.fs(complete_path).exists():
        saved=c.read(complete_path)
        c.require(saved['passed'],f'unqualified raw field cache {sid}/{side}; inspect sealed summary')
        c.require(saved['input']==source and saved['window']==[row['start_ns'],row['end_ns']], 'cache source/window')
        c.require(saved['compatibility']==compatibility, 'same field extraction and sampling code')
        for member in saved['files'].values():
            c.require(c.file_hash(c.ROOT/member['path'],clock.guard)==member['sha256'], 'cache file unchanged')
        _quality(saved,c.read(c.ROOT/saved['files']['summary']['path']))
        clock.event('raw_field_cache_hit',side=side,session_id=sid,split=split,arm=capability.arm)
        return c.read(c.ROOT/saved['files']['selected']['path']),saved
    clock.guard(); started=time.perf_counter()
    mapping=inventory.carrier_mapping(book,row,side,clock)
    path=c.ROOT/source['path']
    c.require(c.file_hash(path,clock.guard)==source['sha256'], 'registered raw capture hash')
    authority_name='outputs/extend-calibration-20260930/run-01/extraction-03/evidence-review-01/audit.json'
    authority=c.read(c.ROOT/authority_name,book['sources'][authority_name])
    relative=f'outputs/extend-calibration-20260930/run-01/extraction-03/sessions/{sid}/{side}-W-events.parquet'
    normalized={k.replace('\\','/'):v for k,v in authority['inputs'].items()}
    c.require(relative in normalized, 'independently sealed W side source')
    event_path=c.ROOT/relative
    c.require(c.file_hash(event_path,clock.guard)==normalized[relative], 'unchanged W membership data')
    old=pq.ParquetFile(c.fs(event_path)).read(columns=['raw_packet_ordinal'])
    w_ordinals=old.column(0).to_pylist()
    clock.event('authorized_raw_capture_read',session_id=sid,side=side,arm=capability.arm,
                scope=scope_id,inner_repeat=inner_repeat,split=split,sha256=source['sha256'],
                bytes=source['bytes'],test_pre_reads=0,validation_pre_reads=0)
    result=extract(path,eligible_connections=mapping,window_ns=(row['start_ns'],row['end_ns']),
                   original_w_ordinals=w_ordinals,guard=clock.guard,tcp_control_policy='zero_window_probe_v1')
    records=result['records']; c.require(records,'nonempty selected TCP observation')
    groups=defaultdict(list)
    for index,record in enumerate(records): groups[record['conn_key']].append(index)
    sample=select_parent_packets(groups,budget=512)
    chosen=[records[i] for i in sample['indices']]
    c.require({r['conn_key'] for r in chosen}==set(groups),'all qualified transport connections represented')
    # Complete field/source table remains separate from the small model input.
    c.fs(folder).mkdir(parents=True,exist_ok=True)
    flat=[dict(ordinal=r['ordinal'],timestamp_ns=r['timestamp_ns'],conn_key=r['conn_key'],direction=r['direction'],
               is_original_W_member=r['is_original_W_member'],**{f:r['values'].get(f) for f in FIELDS}) for r in records]
    schema=pa.schema([('ordinal',pa.int64()),('timestamp_ns',pa.int64()),('conn_key',pa.string()),
                      ('direction',pa.int8()),('is_original_W_member',pa.bool_())]+[(f,pa.int64()) for f in FIELDS])
    field_path=folder/'raw-fields.parquet'
    pq.write_table(pa.Table.from_pylist(flat,schema=schema),c.fs(field_path),compression='zstd')
    tls_path=folder/'tls-sources.json.gz'
    with gzip.open(c.fs(tls_path),'wt',encoding='utf-8') as stream: json.dump(result['tls_records'],stream)
    summary=result['summary']
    matched=[r for r in records if r['is_original_W_member']]
    c.require({r['ordinal'] for r in matched}==set(w_ordinals), 'complete original TCP+UDP W packet coverage')
    summary.update(original_W_rows=len(w_ordinals),matched_W_ordinals=len(matched),
                   matched_W_TCP_ordinals=sum(r['values']['ip.proto']==6 for r in matched),
                   matched_W_UDP_ordinals=sum(r['values']['ip.proto']==17 for r in matched),
                   selected_model_packets=len(chosen),fields_observed={f:sum(f in r['values'] for r in records) for f in FIELDS},
                   extraction_seconds=time.perf_counter()-started,sampling=sample)
    selected=dict(records=chosen,session_id=sid,side=side,raw_rows=len(records),connections=len(groups),
                  fields=list(FIELDS),source_sha256=source['sha256'])
    files=dict(selected=c.put(folder/'selected.json',selected),summary=c.put(folder/'summary.json',summary),
               raw_fields=c.desc(field_path),tls_sources=c.desc(tls_path))
    saved=dict(passed=summary['passed'],input=source,window=[row['start_ns'],row['end_ns']],files=files,
               compatibility=compatibility,
               selected_packets=len(chosen),raw_rows=len(records),connections=len(groups),
               seconds=time.perf_counter()-started,side=side,session_id=sid)
    c.put(complete_path,saved)
    clock.event('raw_field_cache_sealed',session_id=sid,side=side,packets=len(records),
                selected_packets=len(chosen),passed=saved['passed'])
    _quality(saved,summary)
    return selected,saved
