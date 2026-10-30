"""CMA1 static scientific figures, using only sealed score artifacts."""
from common import *
import numpy as np
import pandas as pd


def plot_results():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    verify_seal(OUT/'outer/scores/complete.json')
    verify_seal(OUT/'source/scores/complete.json')
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,
                         'savefig.dpi':180,'figure.constrained_layout.use':True})
    folder = DOC/'figures'; folder.mkdir(parents=True,exist_ok=True); files = []
    names = ['S','Raw','L-P','L-G','P-Align','P-GroupAlign','G-Align']
    a = pd.read_parquet(OUT/'outer/scores/overall.parquet').set_index('arm').loc[names]
    primary = read(OUT/'outer/scores/primary.json')['comparisons']
    fig, axes = plt.subplots(1,2,figsize=(12,4))
    xx=np.arange(len(names)); width=.38
    axes[0].bar(xx-width/2,a.F1_U*100,width,label='U')
    axes[0].bar(xx+width/2,a.F1_C*100,width,label='C')
    axes[0].set_xticks(xx,names,rotation=30,ha='right');axes[0].set_ylabel('Macro F1 (%)')
    axes[0].set_title('Full H: equal deployment / masking groups');axes[0].legend()
    y=np.arange(len(primary));point=np.array([r['point'] for r in primary])*100
    lo=np.array([r['lower'] for r in primary])*100;hi=np.array([r['upper'] for r in primary])*100
    axes[1].errorbar(point,y,xerr=np.stack([point-lo,hi-point]),fmt='o',capsize=4)
    axes[1].axvline(0,color='black',linewidth=.8);axes[1].set_yticks(y,[r['comparison'] for r in primary])
    axes[1].set_xlabel('F1_U difference (percentage points), 99% interval')
    axes[1].set_title('Five pre-registered comparisons')
    path=folder/'H-primary-results.png';fig.savefig(path);plt.close(fig);files.append(path)
    source=pd.read_parquet(OUT/'source/scores/cross-domain-pooled.parquet')
    mats=['R','P','G','P-Align','P-GroupAlign','G-Align']
    real=source[source.domain.eq('R')].set_index('material').loc[mats]
    fig,ax=plt.subplots(figsize=(9,4));ax.bar(mats,real.F1_U*100)
    ax.set_ylabel('F1_U (%)');ax.set_title('Source-only diagnostic: training material → real query')
    ax.tick_params(axis='x',labelrotation=25)
    path=folder/'source-real-transfer.png';fig.savefig(path);plt.close(fig);files.append(path)
    bj=pd.read_parquet(OUT/'source/scores/fixed-teacher-BJ.parquet')
    b=bj[bj.is_U].groupby(['role_id','domain'])[['B','J']].mean().groupby('domain').mean()
    ds=[n for n in ['P','G','P-Align','P-GroupAlign','G-Align'] if n in b.index]
    fig,ax=plt.subplots(figsize=(9,4));pos=np.arange(len(ds))
    ax.bar(pos-.18,b.loc[ds,'B'],.36,label='B: mean-position CE difference')
    ax.bar(pos+.18,b.loc[ds,'J'],.36,label='J: Jensen gap')
    ax.axhline(0,color='black',linewidth=.8);ax.set_xticks(pos,ds,rotation=25,ha='right')
    ax.set_ylabel('Cross-entropy difference');ax.set_title('Fixed S teacher, source-query U only');ax.legend()
    path=folder/'source-fixed-teacher-BJ.png';fig.savefig(path);plt.close(fig);files.append(path)
    return files
