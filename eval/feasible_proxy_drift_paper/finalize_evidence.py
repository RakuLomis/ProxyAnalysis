"""Freeze manuscript publication hashes after visual QA; no scientific execution."""
from pathlib import Path
import hashlib
import json
import re

ROOT=Path(__file__).absolute().parents[2]
PAPER=ROOT/'docs/paper/feasible-proxy-drift-20261023'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    figure=json.loads((PAPER/'evidence/figure-manifest.json').read_bytes())
    for name,info in figure['inputs'].items():
        assert digest(ROOT/name)==info['sha256'],name
    qa=json.loads((PAPER/'build/qa/qa.json').read_bytes())
    for name,info in qa.items():
        assert not info['empty_pages'] and not info['unresolved_markers']
        assert not info['undefined_citation_or_reference'] and not info['overfull_boxes']
        assert digest(PAPER/'build'/(name+'.pdf'))==info['sha256']
    claims=(PAPER/'evidence/claim-map.md').read_text(encoding='utf-8')
    source_paths={x for x in re.findall(r'`([^`]+)`',claims) if x.startswith(('docs/','outputs/','eval/')) and (ROOT/x).is_file()}
    revision=PAPER/'revisions/r1-original-20261023'
    old_pdfs={'main.pdf':'70b4cbbbd5bd40f2d17d8b58aec31ce5e98f17acc6ebf71f3db9da3e395950b1',
              'supplement.pdf':'cf120bbb4a6030e087066370510afbc9bfaae0089ec261bf735ca18dabc41f74'}
    for name,expected in old_pdfs.items():assert digest(revision/'build'/name)==expected
    r2=PAPER/'revisions/r2-before-polish-20261023'
    r2_pdfs={'main.pdf':'9e77cd356fc9fc6efd55fc99b6f0317748d593a2a3d1b40551364a3404f6f498',
             'supplement.pdf':'6c5ec854495a25aa1b775e01e21ee13bd43c9898522cc5a1b642dbb5dfb5eddb'}
    for name,expected in r2_pdfs.items():assert digest(r2/'build'/name)==expected
    record=dict(schema='feasible-proxy-drift-paper-publication-v3',revision='r3-final-polish',date='2026-10-23',
        training_performed=False,inference_performed=False,new_bootstrap_performed=False,
        restricted_numeric_reads=False,manual_visual_review_completed=True,
        original_manuscript_preserved=True,primary_families_reused_without_changes=True,
        previous_revision={'path':r2.relative_to(ROOT).as_posix(),'pdf_sha256':r2_pdfs},
        original_revision={'path':revision.relative_to(ROOT).as_posix(),'pdf_sha256':old_pdfs},
        manuscript_sources={p.relative_to(PAPER).as_posix():digest(p) for p in PAPER.rglob('*')
            if p.is_file() and not {'build','revisions'}&set(p.relative_to(PAPER).parts) and p.name!='publication-manifest.json'},
        code={p.relative_to(ROOT).as_posix():digest(p) for p in Path(__file__).parent.glob('*') if p.is_file()},
        scientific_inputs=figure['inputs'],claim_sources={x:digest(ROOT/x) for x in sorted(source_paths)},
        pdfs={name:dict(path=(PAPER/'build'/(name+'.pdf')).relative_to(ROOT).as_posix(),**info) for name,info in qa.items()})
    target=PAPER/'evidence/publication-manifest.json'
    target.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'passed':True,'source_files':len(record['manuscript_sources']),
        'claim_sources':len(source_paths),'pages':{k:v['pages'] for k,v in qa.items()},'manifest':str(target)}))
if __name__=='__main__':main()
