"""Mechanical Markdown appendix from the verified, frozen-prediction analysis."""
from pathlib import Path
import json,hashlib
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]
RUN=ROOT/'outputs/protocol-quantile-drift-20261019/run-01'
OUT=RUN/'posthoc-analysis-20261019'
DOC=ROOT/'docs/protocol-quantile-drift'
PROTOCOLS=['shadowsocks','vless','trojan','vmess']
P='Q131-P-small'

def tab(d):return d.to_markdown(index=False,floatfmt='.6f')

def main():
    sections=['# PQ1完整结果分项表\n\n日期：2026-10-19。所有表来自完整60角色冻结预测，不新增训练。分项差值为点估计；除主报告列明的四项比较外，不自动附带确认性显著性。\n']
    deployment=pd.read_parquet(OUT/'deployment.parquet')
    for p in PROTOCOLS:
        q=deployment[deployment.target==p]
        sections.append(f'## {p} 全部方法\n\n'+tab(q[['arm','F1_all','F1_U','F1_C','accuracy','CE','Brier']])+'\n')
        sections.append(f'### {p} U行概率指标\n\n'+tab(q[['arm','CE_U','Brier_U','accuracy_U']])+'\n')
    sections.append('## 六业务完整U分项\n')
    business=pd.read_parquet(OUT/'business-U.parquet')
    for name,q in business.groupby('business',sort=False):
        sections.append(f'### {name}\n\n'+tab(q[['arm','F1','precision','recall']])+'\n')
    masks=pd.read_parquet(OUT/'mask-primary-deltas.parquet')
    sections.append('## 部署和遮蔽组的主比较点差\n\n'+tab(masks)+'\n')
    flips=pd.read_parquet(OUT/'error-flips.parquet')
    sections.append('## 错误翻转全部分项\n\nall有1440角色行，U有480行，C有960行；不是这些数量的独立内容。CE_delta和Brier_delta为新P减参照，负数表示改善。\n\n'+tab(flips)+'\n')
    sections.append('## 置信度和损失转移\n\n'+tab(pd.read_parquet(OUT/'confidence-transitions.parquet'))+'\n')
    contents=pd.read_parquet(OUT/'content-flips-U.parquet')
    for ref,q in contents.groupby('reference',sort=False):
        sections.append(f'## 每内容U错误翻转相对 {ref}\n\n每内容16次访问暴露。净正确数不等于宏F1贡献。\n\n'+tab(q.sort_values(['net_correct','content_id'],ascending=[False,True]))+'\n')
    sections.append('## 极端CE案例\n\n'+tab(pd.read_parquet(OUT/'confidence-outliers.parquet').drop(columns=['visit_id']))+'\n')
    sections.append('## 零方向分位数案例\n\n'+tab(pd.read_parquet(OUT/'zero-direction-outliers.parquet'))+'\n')
    selection=pd.read_parquet(OUT/'selection.parquet')
    for p,q in selection.groupby('target',sort=False):
        rows=q.groupby(['representation','t']).size().rename('roles').reset_index()
        sections.append(f'## {p} 源内选择分布\n\n'+tab(rows)+'\n')
    sections.append('## 12个主候选完整六类混淆矩阵\n\n每个部署与遮蔽合并五折，120访问。行是真类、列为预测；业务顺序固定为Bing、MDN、GitHub、Wikipedia、YouTube搜索、YouTube视频。主F1_U来自这些完整六类矩阵，而不是U行单独汇总矩阵。\n')
    scored=pd.read_parquet(RUN/'scores/scored-visits.parquet');labels=['bing.com::search_results_view','developer.mozilla.org::document_view','github.com::repository_view','wikipedia.org::article_view','youtube.com::search_results_view','youtube.com::video_playback']
    import numpy as np
    for p in PROTOCOLS:
        for g in ['G0','G1','G2']:
            d=scored[(scored.target==p)&(scored.group==g)&(scored.arm==P)]
            y=d.label_id.map(dict(zip(labels,range(6)))).to_numpy(int);z=d.prediction.to_numpy(int)
            cm=np.bincount(y*6+z,minlength=36).reshape(6,6)
            frame=pd.DataFrame(cm,columns=['Bing','MDN','GitHub','Wikipedia','YT-search','YT-video'])
            frame.insert(0,'truth',['Bing','MDN','GitHub','Wikipedia','YT-search','YT-video'])
            sections.append(f'### {p} {g}\n\n'+tab(frame)+'\n')
    path=DOC/'detailed-results-tables-20261019.md';path.write_text('\n'.join(sections),encoding='utf-8')
    print(path,'lines',len(path.read_text(encoding='utf-8').splitlines()))

if __name__=='__main__':main()
