"""Qualitative case figure: one recovered case and one residual failure, chosen by explicit rules.

Case A was the test recording with true MI+CD for which seed/mask-averaged ERM missed both
labels under random50 while LeadShift-ECG recovered both. Case B is a CD recording correctly
classified on full leads by LeadShift-ECG but misclassified as NORM with single-lead II.
These are illustrative examples, not a random sample and not evidence of average performance.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT=Path(__file__).resolve().parents[1]
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':8.5,'axes.unicode_minus':False,
                     'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'white'})
CLS=['NORM','MI','STTC','CD','HYP']; CASES=[('A',15203,['MI','CD']),('B',950,['CD'])]
CONDS=[('full','完整 12 导联'),('random50','随机缺 50%'),('single_II','单导联 II')]
COL={'ERM':'#7F7F7F','LeadShift-ECG':'#0072B2'}
# Standard 3x4 ECG layout: rows I/II/III along the left, then aVR/aVL/aVF, V1/V2/V3, V4/V5/V6.
LEAD_GRID=[[0,3,6,9],[1,4,7,10],[2,5,8,11]]


def get_prob(man,g,r,i):
    arr=np.stack([np.load(ROOT/'results/runs'/t/'test_predictions.npz')[r] for t in man['main_comparison'][g]])
    return arr.mean(axis=(0,1))[i]


def main():
    man=json.loads((ROOT/'results/final_manifest.json').read_text(encoding='utf-8'))
    ids=np.load(ROOT/'data/processed/ecg_ids.npy'); sp=np.load(ROOT/'data/processed/split.npy'); sig=np.load(ROOT/'data/processed/signals.npy',mmap_mode='r')
    fig=plt.figure(figsize=(15.2,7.8))
    outer=fig.add_gridspec(2,1,hspace=.46,top=.91,bottom=.10)
    for row,(letter,eid,truth) in enumerate(CASES):
        gi=int(np.where(ids==eid)[0][0]); i=int(np.where(ids[sp==2]==eid)[0][0]); t=np.arange(1000)/100
        gs=outer[row].subgridspec(1,4,width_ratios=[4.3,1.30,1.30,1.30],wspace=.28)
        ax=fig.add_subplot(gs[0,0]); x=np.asarray(sig[gi],dtype=np.float32)
        for r in range(3):
            offset=(1-r)*3.1
            for c in range(4):
                j=LEAD_GRID[r][c]; a=int(c*250); b=int((c+1)*250)
                ax.plot(np.arange(a,b)/100,x[j,a:b]+offset,color='#243746',lw=.55)
                ax.text(a/100+0.06,offset+1.52,['I','II','III','aVR','aVL','aVF','V1','V2','V3','V4','V5','V6'][j],fontsize=7.3,color='#9B1C1C',fontweight='bold')
                if c>0: ax.axvline(a/100,color='#F3B6B6',lw=.45)
        ax.set_xlim(0,10); ax.set_ylim(-4.7,5.0); ax.set_yticks([]); ax.set_yticklabels([])
        ax.set_xticks([0,2.5,5,7.5,10]); ax.set_xticklabels(['0','2.5','5','7.5','10 s'],fontsize=7)
        ax.set_title(f"病例 {letter} · ecg_id {eid} · 参考超类：{' + '.join(truth)}",loc='left',fontweight='bold')
        for c,(regime,title) in enumerate(CONDS):
            a=fig.add_subplot(gs[0,c+1]); xx=np.arange(5); w=.36
            pe=get_prob(man,'ERM',regime,i); pl=get_prob(man,'LeadShift-ECG',regime,i)
            a.bar(xx-w/2,pe,w,color=COL['ERM'],label='ERM')
            a.bar(xx+w/2,pl,w,color=COL['LeadShift-ECG'],label='LeadShift-ECG')
            a.axhline(.5,color='#D55E00',ls='--',lw=.9)
            a.set_ylim(0,1.08); a.set_xticks(xx); a.set_xticklabels(CLS,rotation=50,ha='right',fontsize=6.8)
            for tick,name in zip(a.get_xticklabels(),CLS):
                if name in truth: tick.set_fontweight('bold'); tick.set_color('#9B1C1C')
            if c>0: a.set_yticklabels([])
            else: a.set_ylabel('预测概率')
            a.grid(axis='y',alpha=.18,ls=':')
            a.set_title(title,fontsize=8.2,pad=5)
            if letter=='A' and regime=='random50':
                # mark the two ERM false negatives
                for k,c in enumerate(CLS):
                    if c in truth: a.annotate(f'{pe[k]:.2f}',xy=(k-w/2,pe[k]),xytext=(0,2),textcoords='offset points',ha='center',fontsize=6.2,color='#4B5563')
            if letter=='B' and regime=='single_II':
                a.annotate(f'{pl[0]:.2f}',xy=(0+w/2,pl[0]),xytext=(0,2),textcoords='offset points',ha='center',fontsize=6.2,color='#0072B2')
                a.annotate(f'{pl[3]:.2f}',xy=(3+w/2,pl[3]),xytext=(0,2),textcoords='offset points',ha='center',fontsize=6.2,color='#0072B2')
    handles=[Patch(facecolor=COL['ERM'],label='ERM（仅完整导联训练）'),Patch(facecolor=COL['LeadShift-ECG'],label='LeadShift-ECG（结构化 LeadDrop）'),plt.Line2D([0],[0],color='#D55E00',ls='--',label='0.5 判别阈值')]
    fig.legend(handles=handles,loc='upper center',bbox_to_anchor=(.5,.985),ncol=3,frameon=False,fontsize=9)
    fig.text(.5,.015,'左：原始 12 导联波形（每个格子为 2.5 s）。右：3 个训练种子的平均预测概率；随机缺 50% 再对 5 个固定掩码重复平均。粗体红色刻度表示参考阳性。',ha='center',fontsize=8.2,color='#374151')
    fig.savefig(ROOT/'figures/fig09_case_studies.png',dpi=300,bbox_inches='tight'); print('saved fig09_case_studies.png')

if __name__=='__main__': main()
