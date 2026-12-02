from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT, OUT, read_ref


def assert_sources(value, guard=lambda: None):
    for row in value['files']:
        for ref in (row['live'], row['archived']):
            guard(); c.require(c.file_hash(ROOT/ref['path'], guard) == ref['sha256'], 'unchanged O1 executed source')
    expected = {r['live']['path'] for r in value['files'] if r['live']['path'].startswith('eval/proxytracer_ptt_q4_f1_o1/')}
    actual = {p.relative_to(ROOT).as_posix() for p in Path(__file__).parent.glob('*.py')}
    c.require(actual == expected, 'no post-freeze O1 executable additions')
    return True


def source_manifest(home, guard=lambda: None):
    home = Path(home); c.require(home.absolute().is_relative_to(OUT), 'O1 source owner')
    root = c.read(OUT/'p0/complete.json'); prior = read_ref(root['files']['source_manifest'])
    files = []
    for row in prior['files']:
        guard(); live = row['live']; target = home/'source-snapshot'/live['path']
        c.require(c.file_hash(ROOT/live['path'], guard) == live['sha256'], 'same O1 source before fit')
        c.fs(target.parent).mkdir(parents=True, exist_ok=True)
        with c.fs(target).open('xb') as stream: stream.write(c.fs(ROOT/live['path']).read_bytes())
        files.append(dict(live=live, archived=c.desc(target)))
    value = dict(passed=True, files=files, semantic=prior['semantic'],
        source_sha256=prior['source_sha256'], frozen_before_training=True)
    return value, c.put(home/'source-manifest.json', value)
