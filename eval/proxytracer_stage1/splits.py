"""Frozen visit/URL splits for the first ProxyTracer benchmark."""

from collections import Counter, defaultdict


PROTOCOLS = ('shadowsocks', 'vless', 'trojan', 'vmess')
REPEATS = (1, 2, 3, 4)
DOMAINS = ('bing.com', 'developer.mozilla.org', 'github.com', 'wikipedia.org', 'youtube.com')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def build(visits):
    require(len(visits) == 480 and len({row['session_id'] for row in visits}) == 480,
            'expected 480 distinct physical visits')
    by_content = defaultdict(list)
    for row in visits:
        by_content[row['content_id']].append(row)
    require(len(by_content) == 30, 'expected thirty canonical URL labels')
    labels = {'url': sorted(by_content), 'domain': list(DOMAINS)}
    for rows in by_content.values():
        require(len(rows) == 16 and len({r['fold'] for r in rows}) == 1
                and len({r['domain'] for r in rows}) == 1
                and len({r['url'] for r in rows}) == 1
                and {(r['protocol'], r['repetition']) for r in rows} ==
                {(p, k) for p in PROTOCOLS for k in REPEATS},
                'each registered URL must cover all protocols and repeats, in one content fold')
    require(len({rs[0]['url'] for rs in by_content.values()}) == 30 and
            Counter(rs[0]['domain'] for rs in by_content.values()) ==
            Counter(dict.fromkeys(DOMAINS[:-1], 5) | {DOMAINS[-1]: 10}),
            'exact source URL and domain roster')

    scopes = []
    for task, label, field, folds, expected in (
        ('URL', 'url', 'repetition', REPEATS, (90, 30)),
        ('DOM', 'domain', 'repetition', REPEATS, (90, 30)),
        ('S3-DOM', 'domain', 'fold', tuple(range(5)), (96, 24)),
    ):
        for deployment in (*PROTOCOLS, 'pooled'):
            pool = [r for r in visits if deployment == 'pooled' or r['protocol'] == deployment]
            for fold in folds:
                train = [r for r in pool if r[field] != fold]
                test = [r for r in pool if r[field] == fold]
                multiplier = 4 if deployment == 'pooled' else 1
                require((len(train), len(test)) == tuple(n*multiplier for n in expected),
                        'unexpected train/test denominator')
                left = {r['content_id'] if label == 'url' else r['domain'] for r in train}
                right = {r['content_id'] if label == 'url' else r['domain'] for r in test}
                require(left == right == set(labels[label]), 'closed label roster missing in one split')
                train_urls, test_urls = ({r['content_id'] for r in side} for side in (train, test))
                if field == 'fold':
                    require(not train_urls & test_urls and len(test_urls) == 6,
                            'S3 URL and its cross-protocol copies must be held as a group')
                    require(Counter(by_content[k][0]['domain'] for k in test_urls) ==
                            Counter(dict.fromkeys(DOMAINS[:-1], 1) | {DOMAINS[-1]: 2}),
                            'exact S3 test support per domain')
                else:
                    require(train_urls == test_urls == set(by_content), 'known target roster must be shared')
                stage = 'S3' if field == 'fold' else ('S2' if deployment == 'pooled' else 'S1')
                scope_id = f'{stage}-{task.removeprefix("S3-")}-{deployment}-{fold}'
                scopes.append(dict(id=scope_id, stage=stage, task=task, label=label,
                                   deployment=deployment, fold=fold, group_field=field,
                                   classes=labels[label], train=sorted(r['session_id'] for r in train),
                                   test=sorted(r['session_id'] for r in test)))
    require(Counter(s['stage'] for s in scopes) == Counter(S1=32, S2=8, S3=25),
            'exact preregistered 40 closed-set and 25 S3 endpoints')
    return scopes


def weights(rows, classes, label):
    """Class equal weight, deployment equal weight within class."""
    group_key = 'content_id' if label == 'url' else 'domain'
    class_map = {name: i for i, name in enumerate(classes)}
    require(len(class_map) == len(classes) and {r[group_key] for r in rows} == set(classes),
            'training mass must cover every registered class')
    count = Counter((r[group_key], r['protocol']) for r in rows)
    deployments = Counter(key for key, _ in count)
    y = [class_map[r[group_key]] for r in rows]
    mass = [1/(len(classes)*deployments[key]*count[key, r['protocol']])
            for r in rows for key in [r[group_key]]]
    require(abs(sum(mass)-1.) <= 1e-12, 'training mass totals one')
    return y, mass
