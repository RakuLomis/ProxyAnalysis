"""Predeclared classification-first selection using all three legal inner folds."""

from collections import defaultdict
import numpy as np

from . import common as c


def metrics(probabilities, labels, classes, mass=None, logits=None):
    p, y = np.asarray(probabilities, dtype=float), np.asarray(labels, dtype=int)
    c.require(p.shape == (len(y), classes) and len(y) > 0 and np.isfinite(p).all()
              and (p >= 0).all() and np.max(np.abs(p.sum(1)-1)) < 1e-9, 'legal prediction probability schema')
    c.require(((y >= 0) & (y < classes)).all(), 'same class coordinate')
    matrix = np.zeros((classes, classes), dtype=int)
    np.add.at(matrix, (y, p.argmax(1)), 1)
    denominator = matrix.sum(0)+matrix.sum(1)
    f1 = np.divide(2*matrix.diagonal(), denominator, out=np.zeros(classes), where=denominator > 0)
    target = p[np.arange(len(y)), y]
    if logits is not None:
        scores = np.asarray(logits, dtype=float)
        c.require(scores.shape == p.shape and np.isfinite(scores).all(), 'finite stored class scores')
        shifted = scores-scores.max(1, keepdims=True)
        logp = shifted-np.log(np.exp(shifted).sum(1, keepdims=True))
        c.require(np.max(np.abs(np.exp(logp)-p)) < 1e-10, 'probabilities correspond to stored scores')
        nll = -logp[np.arange(len(y)), y]
    else:
        c.require((target > 0).all(), 'positive target probability without stored score')
        nll = -np.log(target)
    if mass is None:
        mass = np.ones(len(y))/len(y)
    w = np.asarray(mass, dtype=float)
    c.require(w.shape == y.shape and (w > 0).all() and abs(w.sum()-1) < 1e-10, 'normalized risk mass')
    return dict(macro_F1=float(f1.mean()), CE=float(w@nll),
                accuracy=float(np.mean(y == p.argmax(1))), confusion=matrix.tolist())


def choose(book, role_id, candidates):
    scope = book['scopes'][role_id]
    expected = set(scope['train'])
    ranked = []
    for candidate in candidates:
        records = candidate['rows']
        c.require(len(records) == len(expected) and {r['session_id'] for r in records} == expected,
                  'complete concatenated three-inner OOF members')
        by_protocol = defaultdict(list)
        for row in records:
            visit = book['by_id'][row['session_id']]
            c.require(row['inner_repeat'] == visit['repetition'] and row['inner_repeat'] in scope['inner_repeats'],
                      'each record predicted while its repetition was held out')
            by_protocol[visit['protocol']].append(row)
        protocols = ('shadowsocks','vless','trojan','vmess') if scope['deployment'] == 'pooled' else (scope['deployment'],)
        c.require(set(by_protocol) == set(protocols), 'exact target protocol resources')
        table = []
        for protocol in protocols:
            rows = by_protocol[protocol]
            labels = [scope['classes'].index(book['by_id'][r['session_id']][
                'content_id' if scope['label'] == 'url' else 'domain']) for r in rows]
            counts = np.bincount(labels, minlength=len(scope['classes']))
            mass = np.asarray([1/(len(counts)*counts[y]) for y in labels])
            table.append(metrics([r['probabilities'] for r in rows], labels, len(scope['classes']), mass,
                                 [r['logits'] for r in rows] if all('logits' in r for r in rows) else None))
        ranked.append(dict(candidate, macro_F1=float(np.mean([r['macro_F1'] for r in table])),
                           CE=float(np.mean([r['CE'] for r in table]))))
    c.require(ranked, 'nonempty predeclared candidate library')
    return min(ranked, key=lambda r: (-r['macro_F1'], r['CE'], -r['gamma'],
                                     r['updates'], r['lr'], r['recipe_id']))
