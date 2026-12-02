from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT, OUT, read_ref


def assert_sources(value, guard=lambda: None):
    for row in value['files']:
        for ref in (row['live'], row['archived']):
            guard(); c.require(c.file_hash(ROOT/ref['path'], guard) == ref['sha256'], 'unchanged full NR2 source')
    declared = {r['live']['path'] for r in value['files'] if r['live']['path'].startswith('eval/proxytracer_ptt_q4_f1_nr2_full/')}
    actual = {p.relative_to(ROOT).as_posix() for p in Path(__file__).parent.glob('*.py')}
    c.require(declared == actual, 'no executable additions after full source freeze')
    return True


def source_manifest(home, guard=lambda: None):
    home = Path(home); c.require(home.absolute().is_relative_to(OUT), 'full namespace source owner')
    root = c.read(OUT/'p0/complete.json'); prior = read_ref(root['files']['source_manifest'])
    files = []
    for row in prior['files']:
        guard(); live = row['live']; target = home/'source-snapshot'/live['path']
        c.require(c.file_hash(ROOT/live['path'], guard) == live['sha256'], 'same frozen executed source')
        c.fs(target.parent).mkdir(parents=True, exist_ok=True)
        with c.fs(target).open('xb') as stream: stream.write(c.fs(ROOT/live['path']).read_bytes())
        files.append(dict(live=live, archived=c.desc(target)))
    semantic = prior['semantic']
    value = dict(passed=True, files=files, semantic=semantic, source_sha256=c.digest(semantic), frozen_before_training=True)
    return value, c.put(home/'source-manifest.json', value)
