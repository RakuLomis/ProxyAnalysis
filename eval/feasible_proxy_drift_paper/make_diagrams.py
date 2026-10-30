"""Editable draw.io sources and vector previews from one explicit specification.

Only authorship assets are generated. No experiment or traffic data are loaded.
"""
from pathlib import Path
import json
import hashlib
import xml.etree.ElementTree as ET
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT=Path(__file__).absolute().parents[2]
PAPER=ROOT/'docs/paper/feasible-proxy-drift-20261023'
SPECS={
 'proxy-observation':dict(size=(1300,380),nodes=[
  ('app','Browser / application\nregistered business visit',20,45,210,90,'#e7eff9'),
  ('pre','Pre observation\nconnection primitives',275,45,210,90,'#e7eff9'),
  ('proxy','Audited proxy deployment\nframing / encryption / scheduling\ntransport and retransmission',530,25,280,130,'#ece4f3'),
  ('post','Post observation\nencapsulated traffic',855,45,210,90,'#e7eff9'),
  ('observer','Frozen post classifier\nno test pre\nno generator',1110,45,170,90,'#e4f1e7'),
  ('train','Development only: paired measurements + content-grouped labels\nMetadata qualifies the cohort; it is not a classifier coordinate',260,245,560,80,'#fff3d8'),
  ('test','Inference scope: delimited post-proxy visit summary\nStrictly post-only input without identity metadata',855,245,425,80,'#fff3d8')],
  edges=[('app','pre',False),('pre','proxy',False),('proxy','post',False),('post','observer',False)],
  custom=[((380,135),(380,245),True),((960,135),(960,245),True)]),
 'system-framework':dict(size=(1320,610),nodes=[
  ('source','Source library\nall six activities\npre / post numeric data',20,205,230,105,'#e7eff9'),
  ('C','Target calibration C\nfour activities, paired\n16 contents / 64 visits',20,55,230,105,'#e7eff9'),
  ('kernel','Connection codec + Ridge center\n13 pre-only inputs, 12 outputs\nC-only LOCO residual pool',330,55,300,105,'#ece4f3'),
  ('sample','Local donor sampler\n8 nearby C contents\n8 decoded views / pre visit',330,205,300,105,'#ece4f3'),
  ('summary','Generated-side aggregation\nH96 + T11 + Q60-POS\nno real-post zero mask',700,205,275,105,'#e4f1e7'),
  ('risk','Four-slot weighted training\nsource post: 1/3\nCORAL: 0.3; generated: 1/30\ntarget C post: 1/3',1045,105,255,170,'#e4f1e7'),
  ('barrier','All models sealed before H post; all predictions sealed before scoring labels',330,355,970,55,'#fff3d8'),
  ('H','Held-out H post only\n24 visits / role\nno H pre',20,465,230,100,'#e7eff9'),
  ('rep','Post numeric summary\n167 dimensions\nno IP / port / SNI / identity',330,465,300,100,'#e7eff9'),
  ('scale','Frozen training scale\nno test restandardization',700,465,275,100,'#e4f1e7'),
  ('classify','Frozen linear classifier\nsix-class probabilities\nno inference-time generator',1045,465,255,100,'#e4f1e7')],
  edges=[('C','kernel',False),('source','sample',False),('kernel','sample',False),('sample','summary',False),('summary','risk',False),
         ('H','rep',False),('rep','scale',False),('scale','classify',False)],
  custom=[((1300,275),(1300,350),True),((1173,410),(1173,465),True)])}

def make(name,spec):
    width,height=spec['size']; nodes={n[0]:n for n in spec['nodes']}
    fig,ax=plt.subplots(figsize=(width/120,height/120));ax.set_xlim(0,width);ax.set_ylim(height,0);ax.axis('off')
    for _,label,x,y,w,h,color in spec['nodes']:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=7',facecolor=color,edgecolor='#466077',linewidth=1))
        ax.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=9.2,linespacing=1.35,color='#182d40')
    doc=ET.Element('mxfile',host='app.diagrams.net',type='device');page=ET.SubElement(doc,'diagram',id=name,name=name)
    model=ET.SubElement(page,'mxGraphModel',grid='1',gridSize='10',page='0',math='0');tree=ET.SubElement(model,'root')
    ET.SubElement(tree,'mxCell',id='0');ET.SubElement(tree,'mxCell',id='1',parent='0')
    for nid,label,x,y,w,h,color in spec['nodes']:
        c=ET.SubElement(tree,'mxCell',id=nid,value=label,vertex='1',parent='1',style=f'rounded=1;whiteSpace=wrap;html=0;fillColor={color};strokeColor=#466077;fontSize=17;fontFamily=Helvetica;')
        ET.SubElement(c,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),**{'as':'geometry'})
    edges=[]
    for src,dst,dashed in spec['edges']:
        a,b=nodes[src],nodes[dst];x,y,w,h=a[2:6];xx,yy,ww,hh=b[2:6]
        if abs((x+w/2)-(xx+ww/2))<5: start,end=(x+w/2,y+h),(xx+ww/2,yy)
        else:start,end=(x+w,y+h/2),(xx,yy+hh/2)
        edges.append((start,end,dashed,src,dst))
    edges.extend((a,b,d,None,None) for a,b,d in spec['custom'])
    for i,(start,end,dashed,src,dst) in enumerate(edges):
        ax.add_patch(FancyArrowPatch(start,end,arrowstyle='-|>',mutation_scale=12,color='#466077',linewidth=1.1,linestyle='--' if dashed else '-'))
        attrs=dict(id=f'e{i}',edge='1',parent='1',style=f'edgeStyle=orthogonalEdgeStyle;endArrow=block;strokeColor=#466077;dashed={int(dashed)};')
        if src:attrs.update(source=src,target=dst)
        cell=ET.SubElement(tree,'mxCell',**attrs);g=ET.SubElement(cell,'mxGeometry',relative='1',**{'as':'geometry'})
        if not src:
            ET.SubElement(g,'mxPoint',x=str(start[0]),y=str(start[1]),**{'as':'sourcePoint'})
            ET.SubElement(g,'mxPoint',x=str(end[0]),y=str(end[1]),**{'as':'targetPoint'})
    out=PAPER/'figures/generated';source=PAPER/'figures/source';out.mkdir(parents=True,exist_ok=True);source.mkdir(parents=True,exist_ok=True)
    ET.indent(doc);ET.ElementTree(doc).write(source/(name+'.drawio'),encoding='utf-8',xml_declaration=True)
    fig.subplots_adjust(left=0,right=1,bottom=0,top=1)
    fig.savefig(out/(name+'.pdf'),bbox_inches='tight',pad_inches=.03)
    fig.savefig(out/(name+'.png'),bbox_inches='tight',pad_inches=.03,dpi=180);plt.close(fig)

if __name__=='__main__':
    for name,spec in SPECS.items():make(name,spec)
    manifest={'schema':'paper-diagram-specification-v1','not_drawio_desktop_export':True,'specifications':SPECS,
      'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (PAPER/'evidence/diagram-specifications.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('Two editable draw.io sources and matching vector previews generated; no experiment data loaded.')
