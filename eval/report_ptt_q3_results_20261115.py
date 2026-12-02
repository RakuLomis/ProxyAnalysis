"""Plot already sealed Q3 scores; never imports model or traffic readers."""
from pathlib import Path
import hashlib,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'outputs/proxytracer-ptt-full/q3/run-01'
DEST=ROOT/'docs/proxytracer-ptt-full/figures/q3-20261115'


def descriptor(path):
    return dict(path=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def checked(ref):
    path=ROOT/ref['path'];assert descriptor(path)==ref
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    closed=json.loads((RUN/'closeout/complete.json').read_text(encoding='utf-8'))
    assert closed['status']=='complete' and closed['passed']
    coordinator=checked(closed['coordinator_complete'])
    scores={}
    for task,reference in coordinator['modules'].items():
        module=checked(reference);scores[task]=checked(module['score'])
    DEST.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,
        'pdf.fonttype':42,'savefig.bbox':'tight'})
    methods=['SL','PL','SV','PV','STAT178_LR']
    labels=['Q1 S-L','Q2 P-L','Q3 S-V','Q3 P-V','STAT178-LR']
    colors=['#9b9b9b','#81b5d5','#e5a23c','#265a96','#50866a']
    fig,axes=plt.subplots(1,2,figsize=(11,4.1))
    for task,ax in zip(['DOM','URL'],axes):
        values=[100*scores[task]['methods'][m]['macro_F1'] for m in methods]
        ax.bar(np.arange(5),values,color=colors,width=.68)
        ax.set_xticks(np.arange(5),labels,rotation=22,ha='right')
        ax.set_ylabel('Macro-F1 (%)');ax.set_title('Domain (5 classes)' if task=='DOM' else 'URL (30 classes)')
        ax.set_ylim(0,80 if task=='DOM' else 12)
        ax.set_axisbelow(True);ax.grid(axis='y',alpha=.22)
        for i,value in enumerate(values):ax.text(i,value+(.9 if task=='DOM' else .13),f'{value:.2f}',ha='center',fontsize=9)
    fig.suptitle('Q3: same 30 held-out VLESS visits; one outer repeat and one final seed',fontsize=11)
    fig.tight_layout()
    for ext in ['png','pdf']:
        path=DEST/f'macro-f1-overview.{ext}';assert not path.exists();fig.savefig(path,dpi=220)
    plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(10,4.5),constrained_layout=True)
    names=['Bing','MDN','GitHub','Wikipedia','YouTube']
    image=None
    for method,ax in zip(['SV','PV'],axes):
        cm=np.asarray(scores['DOM']['methods'][method]['confusion'])
        image=ax.imshow(cm,cmap='Blues',vmin=0,vmax=10)
        ax.set_xticks(range(5),names,rotation=35,ha='right');ax.set_yticks(range(5),names)
        ax.set_xlabel('Predicted domain');ax.set_ylabel('True domain')
        metric=scores['DOM']['methods'][method]
        ax.set_title(f"{method}: F1 {metric['macro_F1']:.2%}, accuracy {metric['accuracy']:.2%}")
        for i in range(5):
            for j in range(5):ax.text(j,i,str(cm[i,j]),ha='center',va='center',color='white' if cm[i,j]>=6 else 'black')
    fig.colorbar(image,ax=axes,shrink=.8,label='Visits')
    fig.suptitle('Domain confusion: pure-post S-V vs paired P-V')
    for ext in ['png','pdf']:
        path=DEST/f'domain-confusion.{ext}';assert not path.exists();fig.savefig(path,dpi=220)
    plt.close(fig)
    manifest=dict(status='plots_of_sealed_scores',training=False,model_loads=False,new_inference=False,
        original_scores_modified=False,source=descriptor(RUN/'closeout/complete.json'),
        code=descriptor(Path(__file__)),figures=[descriptor(p) for p in sorted(DEST.iterdir()) if p.suffix in ('.png','.pdf')])
    target=RUN/'analysis-20261115/figures.json';target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('x',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
    print(json.dumps({'figures':[r['path'] for r in manifest['figures']],'new_inference':False}))


if __name__=='__main__':main()
