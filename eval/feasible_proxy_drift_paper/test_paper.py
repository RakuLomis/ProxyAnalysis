"""Artifact integrity and stated algebra; no training or inference."""
from pathlib import Path
from fractions import Fraction
import hashlib
import json
import re
import bisect

ROOT=Path(__file__).absolute().parents[2]
PAPER=ROOT/'docs/paper/feasible-proxy-drift-20261023'

def test_figure_input_hashes():
    manifest=json.loads((PAPER/'evidence/figure-manifest.json').read_bytes())
    for name,info in manifest['inputs'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==info['sha256'],name

def test_latex_assets_and_citations():
    texts=[p.read_text(encoding='utf-8') for p in PAPER.rglob('*.tex') if not {'build','revisions'}&set(p.relative_to(PAPER).parts)]
    combined='\n'.join(texts)
    for name in re.findall(r'\\input\{([^}]+)\}',combined):assert (PAPER/(name+'.tex')).exists(),name
    for name in re.findall(r'\\includegraphics(?:\[[^]]*\])?\{([^}]+)\}',combined):
        assert (PAPER/'figures/generated'/name).exists(),name
    keys=set(re.findall(r'@\w+\{([^,]+),',(PAPER/'references.bib').read_text(encoding='utf-8')))
    cited={key for group in re.findall(r'\\cite\{([^}]+)\}',combined) for key in group.split(',')}
    assert cited<=keys
    assert not re.search(r'\{\{[A-Z_]{2,}\}\}',combined)

def test_class_mass():
    for main,target in [(Fraction(1,12),0),(Fraction(1,24),Fraction(1,12))]:
        assert main+Fraction(9,10)*main+Fraction(1,10)*main+target==Fraction(1,6)
    assert Fraction(1,3)+Fraction(3,10)+Fraction(1,30)+Fraction(1,3)==1

def test_finite_support_zero_threshold():
    positive=[8.5,9.0]
    def unconditional(p0,q):
        if q<=p0:return 0.
        level=(q-p0)/(1-p0)
        return positive[bisect.bisect_left([.5,1.],level)]
    assert unconditional(.4,.5)==8.5
    assert unconditional(.6,.5)==0.
    # Conditional median is independent of a changed mixing zero mass.
    assert positive[bisect.bisect_left([.5,1.],.5)]==8.5

def test_registered_families_and_primary_candidate():
    data=json.loads((PAPER/'evidence/figure-data.json').read_bytes())
    assert data['training_performed'] is False
    assert data['inference_performed'] is False
    assert data['new_bootstrap_performed'] is False
    for filename,count in [('quantile-primary.tex',4),('pq2-primary.tex',4),('cc1-primary.tex',6),('mean-align-primary.tex',5),('trc1-primary.tex',6)]:
        text=(PAPER/'tables'/filename).read_text(encoding='utf-8')
        between=text.split('\\midrule')[1].split('\\bottomrule')[0]
        assert len([line for line in between.splitlines() if '&' in line])==count

def test_external_nomenclature_and_leading_zeros():
    texts=[(PAPER/'main.tex').read_text(encoding='utf-8')]+[p.read_text(encoding='utf-8') for p in (PAPER/'sections').glob('*.tex')]
    combined='\n'.join(texts)
    assert not re.search(r'\b(?:PQ1|PQ2|CC1|CMA1|TRC1|Full-RR2|JAT1|OR1|0916)\b',combined)
    assert not re.search(r'(?<![\w.])[-+]?\.\d',combined)
    references=(PAPER/'references.bib').read_text(encoding='utf-8')
    keys=re.findall(r'@\w+\{([^,]+),',references)
    assert len(keys)==len(set(keys)) and len(keys)>=40
    cited={key for group in re.findall(r'\\cite\{([^}]+)\}',combined) for key in group.split(',')}
    assert len(cited)>=40

def test_allocation_scope_and_polish():
    data=json.loads((PAPER/'evidence/figure-data.json').read_bytes())
    allocation=data['allocation_comparison']
    assert allocation['CE_not_H_risk']
    rows=allocation['rows']
    assert len(rows)==4
    assert [(r['rho_C'],r['rho_U']) for r in rows]==[(.1,.1),(.25,.25),(0.,.5),(1.,1.)]
    assert rows[2]['Gen_C_is_untrained_diagnostic']
    assert rows[2]['Gen_C_CE']>1.5 and rows[2]['Gen_U_CE']<.13
    assert rows[3]['Gen_U_CE'] is None and rows[3]['Gen_C_CE'] is None
    drift=(PAPER/'sections/drift.tex').read_text(encoding='utf-8')
    assert '$a_i$, construct $q_i$' in drift and ',,' not in drift
    assert r's(x)=Q^\top h_S(x)' in drift and r'\dagger' not in drift
    motivation=(PAPER/'sections/motivation.tex').read_text(encoding='utf-8')
    assert 'ALL and POS denote unconditional and positive-support log medians' in motivation
    diagram=json.loads((PAPER/'evidence/diagram-specifications.json').read_bytes())
    labels=[n[1] for n in diagram['specifications']['proxy-observation']['nodes']]
    assert any('Inference scope: delimited post-proxy visit summary' in s for s in labels)
