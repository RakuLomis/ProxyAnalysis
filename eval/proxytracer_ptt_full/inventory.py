"""Certified metadata and side-local carrier authority; no capture reads in P0."""
from collections import defaultdict
from pathlib import Path
import subprocess

from eval.proxytracer_stage1 import splits
from . import common as c

P0 = 'outputs/proxytracer-stage1/run-01/p0/complete.json'
P0_SHA = '18584c993b4da86bc0f8cea2d68e7625799addb0ed6e792246338a4fb7e5218b'


def build(clock):
    clock.guard()
    p0 = c.read(c.ROOT/P0, P0_SHA)
    original = c.read(c.ROOT/p0['inventory']['path'], p0['inventory']['sha256'])
    old_scopes = c.read(c.ROOT/p0['scopes']['path'], p0['scopes']['sha256'])
    scopes = [s for s in old_scopes if s['stage'] in ('S1','S2')]
    c.require(scopes == [s for s in splits.build(original['visits']) if s['stage'] in ('S1','S2')],
              'unchanged forty scopes')
    revision = subprocess.check_output(['git','-c',f'safe.directory={c.UPSTREAM.as_posix()}',
                       '-C',str(c.UPSTREAM),'rev-parse','HEAD'], text=True).strip()
    c.require(revision == c.REVISION, 'pinned upstream revision')
    for scope in scopes:
        scope['inner_repeats'] = sorted({r['repetition'] for r in original['visits']
                                        if r['session_id'] in set(scope['train'])})
        c.require(not set(scope['train']) & set(scope['test']) and len(scope['inner_repeats']) == 3,
                  'disjoint outer parent visits and three inner repeats')
    captures = {}
    sources = original['sources']
    for row in original['visits']:
        clock.guard(); sid = row['session_id']; entity = original['entities'][sid]
        scope_name = entity['scope']; complete_name = str(Path(scope_name).parent/'complete.json').replace('\\','/')
        c.require(scope_name in sources and complete_name in sources, 'sealed scope/complete authority')
        scope_meta = c.read(c.ROOT/scope_name, sources[scope_name])
        complete = c.read(c.ROOT/complete_name, sources[complete_name])
        c.require(complete['session_id'] == sid and complete['start_ns'] == row['start_ns']
                  and complete['end_ns'] == row['end_ns'], 'same observation window')
        home = (c.ROOT/entity['raw_post']).parent.parent
        captures[sid] = {}
        for side, name in (('pre','tun.pcap'),('post','phys.pcap')):
            path = home/'raw'/name
            c.require(c.fs(path).is_file() and complete['input_hashes']['raw/'+name] == entity['raw_hashes'][side],
                      'registered raw capture exists and historical hash agrees')
            captures[sid][side] = dict(path=path.relative_to(c.ROOT).as_posix(),
                sha256=entity['raw_hashes'][side], bytes=c.fs(path).stat().st_size)
        captures[sid]['scope'] = dict(path=scope_name, sha256=sources[scope_name])
        captures[sid]['complete'] = dict(path=complete_name, sha256=sources[complete_name])
    result = dict(passed=True, visits=original['visits'], scopes=scopes, captures=captures,
                  entities=original['entities'], sources=sources,
                  certificates=dict(stage1=c.desc(c.ROOT/P0), inventory=p0['inventory'], scopes=p0['scopes']),
                  upstream_revision=revision, raw_capture_reads=0, metadata_only=True)
    clock.event('P0_metadata_authenticated', visits=480, scopes=40, raw_capture_reads=0)
    return result


def pilot_members(book):
    scope = next(s for s in book['scopes'] if s['id'] == 'S2-DOM-pooled-1')
    # Inner repeat 2 is validation; repeats 3 and 4 are legal fitting members.
    allowed = [r for r in book['visits'] if r['session_id'] in set(scope['train']) and r['repetition'] != 2]
    selected = {}
    for protocol in splits.PROTOCOLS:
        for domain in splits.DOMAINS:
            choices = [r for r in allowed if r['protocol'] == protocol and r['domain'] == domain]
            row = min(choices, key=lambda r:(r['content_id'],r['repetition'],r['session_id']))
            selected[row['session_id']] = row
        longest = max((r for r in allowed if r['protocol'] == protocol),
                      key=lambda r:(r['post_events']['rows'],r['session_id']))
        selected[longest['session_id']] = longest
    c.require(20 <= len(selected) <= 24 and all(r['repetition'] in (3,4) for r in selected.values()),
              'pilot only legal inner fitting visits')
    return dict(scope_id=scope['id'], inner_repeat=2, visits=sorted(selected.values(),key=lambda r:r['session_id']))


def carrier_mapping(book, row, side, clock):
    """Read authenticated selected index/trace metadata, never the other PCAP."""
    source = book['captures'][row['session_id']]
    complete = c.read(c.ROOT/source['complete']['path'],source['complete']['sha256'])
    scope = c.read(c.ROOT/source['scope']['path'],source['scope']['sha256'])
    home = (c.ROOT/source[side]['path']).parent.parent
    refs = complete['input_hashes']
    def metadata(relative):
        clock.guard()
        return c.read(home/relative, refs[relative])
    index = metadata('analysis/flow-index.json')
    wanted = set(scope['selected_logical_ids'])
    flows = [f for f in index['items'] if f['conn_id'] in wanted]
    c.require(len(flows) == len(wanted), 'exact selected logical roster')
    mapping = defaultdict(set)
    def add(flow):
        key = (flow.get('network'),flow.get('src_ip'),flow.get('src_port'),flow.get('dst_ip'),flow.get('dst_port'))
        if key[0] not in ('tcp','udp'): return
        c.require(all(v is not None and v != '' for v in key), 'complete transport carrier tuple')
        mapping[key].add(1); mapping[(key[0],key[3],key[4],key[1],key[2])].add(-1)
    for flow in flows:
        if side == 'pre': add(flow['pre_flow'])
        else:
            for path in flow['carrier_binding'].get('physical_paths') or [flow['post_flow']]: add(path)
    if side == 'post':
        summary = metadata('analysis/summary.json')
        snapshots = summary.get('trace_snapshot',{}).get('traces',[])
        c.require(len(snapshots) == 1 and snapshots[0].get('barrier_verified'), 'verified trace snapshot')
        snap = snapshots[0]; causal = set(snap.get('causal_tail_event_seqs',[]))
        trace = home/'raw/mihomo-trace.jsonl'
        c.require(c.file_hash(trace,clock.guard) == refs['raw/mihomo-trace.jsonl'], 'trace metadata unchanged')
        import json
        with c.fs(trace).open(encoding='utf-8') as stream:
            for line in stream:
                if '"carrier_id"' not in line: continue
                event = json.loads(line); seq = event.get('event_seq')
                if (not isinstance(seq,int) or not (seq <= snap['cutoff_event_seq'] or seq in causal)
                        or event.get('carrier_id') not in scope['carriers']): continue
                for path in event.get('carrier_paths',[]): add(path)
                if event.get('post_flow'): add(event['post_flow'])
    c.require(mapping and all(len(v)==1 for v in mapping.values()), 'unique client-relative carrier direction')
    clock.event('carrier_metadata_read', session_id=row['session_id'],side=side,
                flow_index_sha256=refs['analysis/flow-index.json'],directions=len(mapping),raw_capture_reads=0)
    return {k:next(iter(v)) for k,v in mapping.items()}
