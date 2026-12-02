"""Certify existing Stage1 physical-origin evidence without reopening capture data."""

from time import perf_counter
from . import common as c


def verify():
    started = perf_counter()
    top_path = c.OUT/'full/a01/complete.json'
    top = c.read(top_path)
    pilot = c.read(top['pilot'])
    p0 = c.read(pilot['P0'])
    book = c.read(p0['inventory'])
    sources = [dict(path=name,sha256=digest) for name,digest in book['sources'].items()]
    for ref in sources:
        c.checked(ref,'retained Stage1 identity/data authority')
    reference = next(ref for ref in sources if ref['path'].endswith('/p0/identity-complete.json'))
    complete = c.read(reference)
    identity = c.read(complete['raw_identity'])
    origin = c.read(complete['origin_review'])
    c.require(complete['passed'] and identity['passed'] and
              not identity['conflicts']['syn'] and not identity['conflicts']['packet']
              and complete['pre_raw_captures_opened'] == identity['pre_raw_captures_opened'] == 0,
              'prior physical identity audit and no retained collision')
    expected = {(sid,path) for sid,paths in identity['tcp_paths_without_observed_syn'].items() for path in paths}
    bindings = {(r['session_id'],r['path_hash']) for r in complete['no_syn_paths_bound_to_independent_origin']}
    c.require(expected == bindings, 'every retained no-SYN path independently bound')
    details = []
    for sid,path in sorted(bindings):
        matches = [r for r in origin if r['session_id'] == sid and r['path_hash'] == path]
        c.require(len(matches) == 1 and matches[0]['side'] == 'post'
                  and matches[0]['independent_origin_present'], 'existing origin evidence for each no-SYN path')
        details.append(dict(session_id=sid,path_hash=path,independent_origin_present=True))
    return dict(passed=True,audit_type='existing identity metadata lineage verification',
        source_complete=c.desc(top_path),source_inventory=p0['inventory'],
        source_identity=reference,source_physical_identity=complete['raw_identity'],
        source_origin=complete['origin_review'],checked_authority_files=len(sources),authorities=sources,
        prior_syn_collisions=0,prior_packet_collisions=0,no_SYN_bindings=details,
        new_capture_scans=0,new_raw_pre_reads=0,new_tensor_loads=0,new_training=0,new_inference=0,
        scope='Current fit/train/test membership isolation verified by complete audit; physical-origin evidence inherited from Stage1.',
        retained_prior_limitation=identity['limitation'],seconds=perf_counter()-started)


if __name__ == '__main__':
    value=verify()
    receipt=c.put(c.OUT/'reviews/identity-lineage-audit-20261112-a01.json',value)
    print(dict(receipt=receipt,passed=value['passed'],checked_authority_files=value['checked_authority_files'],
               no_SYN_bindings=len(value['no_SYN_bindings'])))
