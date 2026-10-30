"""Render the final local TeX PDFs with bundled PDFium, never an experiment."""
from pathlib import Path
import json
import re
import hashlib
import pypdfium2 as pdfium
from pypdf import PdfReader
from PIL import Image,ImageDraw

ROOT=Path(__file__).absolute().parents[2]
PAPER=ROOT/'docs/paper/feasible-proxy-drift-20261023'
OUT=PAPER/'build/qa'

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    report={}
    for name in ['main','supplement']:
        path=PAPER/'build'/(name+'.pdf')
        reader=PdfReader(path);pdf=pdfium.PdfDocument(path);tiles=[];texts=[]
        for i in range(len(pdf)):
            texts.append(reader.pages[i].extract_text() or '')
            with pdf[i].render(scale=1.5).to_pil() as rendered:
                img=rendered.convert('RGB');img.save(OUT/f'{name}-{i+1:02}.png')
                img.thumbnail((430,570))
                tile=Image.new('RGB',(450,610),'#eaeaea');tile.paste(img,((450-img.width)//2,10))
                ImageDraw.Draw(tile).text((12,590),f'{name}, page {i+1}',fill='black');tiles.append(tile)
        for start in range(0,len(tiles),6):
            items=tiles[start:start+6];sheet=Image.new('RGB',(1350,610*((len(items)+2)//3)),'white')
            for i,tile in enumerate(items):sheet.paste(tile,((i%3)*450,(i//3)*610))
            sheet.save(OUT/f'{name}-contact-{start//6+1}.png')
        text='\n'.join(texts);(OUT/f'{name}-text.txt').write_text(text,encoding='utf-8')
        log=(PAPER/'build'/(name+'.log')).read_text(encoding='utf-8',errors='replace')
        bad=re.findall(r'Overfull \\[hv]box[^\n]*',log)
        report[name]={'pages':len(pdf),'words':len(text.split()),'sha256':digest(path),
            'empty_pages':[i+1 for i,t in enumerate(texts) if not t.strip()],
            'unresolved_markers':'??' in text,'undefined_citation_or_reference':bool(re.search(r'(Citation|Reference).*undefined',log)),
            'overfull_boxes':bad,'underfull_notices':log.count('Underfull'),
            'manual_visual_review_required':True}
    (OUT/'qa.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
