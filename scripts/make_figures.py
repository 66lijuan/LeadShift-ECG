"""Generate all report figures exclusively from frozen, saved experiment artifacts."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Patch
from matplotlib.colors import ListedColormap
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.masks import make_eval_masks, LEADS, EVAL_REGIMES

FIG = ROOT/'figures'; FIG.mkdir(exist_ok=True)
TAB = ROOT/'results'/'tables'
REG_CHINESE = ['完整12导联', '随机缺25%', '随机缺50%', '仅胸导联', '仅肢体导联', '精简3导联', '单导联II']
COLORS = {'ERM': '#7F7F7F', 'LeadShift-ECG': '#0072B2', 'LeadDrop-IID': '#E69F00',
          'LeadDrop-MVC (consistency weight 0.2)': '#CC79A7'}
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':9,'axes.unicode_minus':False,
                     'axes.spines.top':False,'axes.spines.right':False,'axes.titlesize':10,
                     'axes.labelsize':9,'legend.fontsize':8,'xtick.labelsize':8,'ytick.labelsize':8,
                     'figure.facecolor':'white','savefig.facecolor':'white'})


def save(fig, name):
    fig.savefig(FIG/name, dpi=300, bbox_inches='tight')
    plt.close(fig)
    print('saved', name, flush=True)


def data_overview():
    audit=json.loads((ROOT/'results/preprocessing_audit.json').read_text(encoding='utf-8'))
    lab=np.load(ROOT/'data/processed/labels.npy'); sp=np.load(ROOT/'data/processed/split.npy')
    cls=['NORM','MI','STTC','CD','HYP']
    fig,axs=plt.subplots(1,3,figsize=(13.3,4.0),gridspec_kw={'width_ratios':[1.15,0.8,0.9]})
    ax=axs[0]; x=np.arange(5); w=0.25
    for k,(key,name,col) in enumerate([('train','训练 (fold 1–8)','#0072B2'),('val','验证 (fold 9)','#E69F00'),('test','测试 (fold 10)','#009E73')]):
        vals=[audit['split_class_prevalence'][key][c]*100 for c in cls]
        ax.bar(x+(k-1)*w,vals,w,label=name,color=col,edgecolor='white',linewidth=.3)
    ax.set_xticks(x); ax.set_xticklabels(['NORM\n正常','MI\n心肌梗死','STTC\nST-T改变','CD\n传导障碍','HYP\n肥大'])
    ax.set_ylabel('有标签记录中的阳性率 (%)'); ax.set_ylim(0,53); ax.grid(axis='y',alpha=.25,ls='--')
    ax.legend(fontsize=7.3,frameon=False,ncol=3,loc='upper center',bbox_to_anchor=(.5,1.14),handlelength=1)
    ax.set_title('(a) 三类划分的诊断标签分布',loc='left',fontweight='bold')
    ax=axs[1]; card=lab[sp>=0].sum(1); vals=np.bincount(card,minlength=5)[1:5]; bars=ax.bar(np.arange(1,5),vals,color='#56B4E9',edgecolor='white')
    for b,v in zip(bars,vals): ax.text(b.get_x()+b.get_width()/2,v+120,f'{v}\n({v/len(card)*100:.1f}%)',ha='center',va='bottom',fontsize=7.5)
    ax.set_xticks(np.arange(1,5)); ax.set_xlabel('每条记录的超类标签数'); ax.set_ylabel('记录数'); ax.set_ylim(0,18800); ax.grid(axis='y',alpha=.25,ls='--')
    ax.set_title('(b) 多标签构成：24.1% 为多标签',loc='left',fontweight='bold')
    ax=axs[2]; Y=lab[sp>=0]; M=Y.T.astype(float)@Y.astype(float); diag=np.diag(M).copy(); R=M/diag[:,None]; np.fill_diagonal(R,np.nan)
    im=ax.imshow(R*100,cmap='Blues',vmin=0,vmax=65)
    for i in range(5):
        for j in range(5):
            if i!=j: ax.text(j,i,f'{R[i,j]*100:.1f}',ha='center',va='center',color='white' if R[i,j]>.45 else '#222',fontsize=7.2)
            else: ax.text(j,i,'—',ha='center',va='center',color='#777',fontsize=8)
    ax.set_xticks(range(5)); ax.set_yticks(range(5)); ax.set_xticklabels(cls); ax.set_yticklabels(cls)
    ax.set_xlabel('共现标签'); ax.set_ylabel('条件于行标签'); cb=fig.colorbar(im,ax=ax,fraction=.046,pad=.03); cb.set_label('条件共现率 (%)',fontsize=8); cb.ax.tick_params(labelsize=7)
    ax.set_title('(c) 诊断共现结构（对角不展示）',loc='left',fontweight='bold')
    fig.tight_layout(w_pad=2.0)
    save(fig,'fig01_data_overview.png')


def lead_protocols():
    n=1
    rows=[]
    for r in EVAL_REGIMES:
        rows.append(make_eval_masks(r,n,seed=20260101,repeats=1)[0].numpy()[0])
    mat=np.stack(rows)
    fig,ax=plt.subplots(figsize=(8.1,3.55))
    cmap=ListedColormap(['#E3E7ED','#1F77B4'])
    ax.imshow(mat,cmap=cmap,vmin=0,vmax=1,aspect='auto')
    ax.set_xticks(range(12)); ax.set_xticklabels(LEADS,fontsize=8.5); ax.set_yticks(range(7)); ax.set_yticklabels(REG_CHINESE,fontsize=9)
    for i in range(7):
        for j in range(12):
            if mat[i,j]<.5: ax.text(j,i,'×',ha='center',va='center',color='#6B7280',fontsize=9)
        ax.text(12.15,i,f'保留 {int(mat[i].sum())}/12',va='center',fontsize=8,color='#333')
    ax.set_xticks(np.arange(-.5,12,1),minor=True); ax.set_yticks(np.arange(-.5,7,1),minor=True); ax.grid(which='minor',color='white',lw=1.5); ax.tick_params(which='minor',length=0)
    for s in ax.spines.values(): s.set_visible(False)
    ax.legend(handles=[Patch(facecolor='#1F77B4',label='导联可用'),Patch(facecolor='#E3E7ED',label='导联缺失（输入置零且指示位为0）')],loc='upper center',bbox_to_anchor=(.43,-.16),ncol=2,frameon=False,fontsize=8)
    ax.set_xlim(-.5,13.7)
    save(fig,'fig02_lead_protocols.png')


def architecture():
    fig,ax=plt.subplots(figsize=(13.0,3.9)); ax.set_xlim(0,100); ax.set_ylim(0,100); ax.axis('off')
    boxes=[
      (1.0,29,16.0,54,'输入\n\n12 导联 × 1000 点\n+ 12 维可用性掩码\n\n[B, 24, 1000]','#E8F1FA','#1F5A8A'),
      (20.0,29,16.0,54,'卷积主干\n\nConv1d(k=7, s=2)\nBatchNorm + ReLU\nMaxPool(k=3, s=2)\n\n32 通道，250 点','#E8F1FA','#1F5A8A'),
      (39.0,24,25.5,64,'4 个残差阶段\n\n32 → 64 → 128 → 256\n每阶段 1 个 BasicBlock\nConv–BN–ReLU 两次\n+ 恒等/投影捷径\n\n输出 [B, 256, 32]','#EAF5EA','#38733E'),
      (67.6,29,14.5,54,'时域汇聚\n\n全局平均池化\n全局最大池化\n\n拼接为 512 维','#FFF4E3','#9B5E00'),
      (85.0,29,14.0,54,'分类头\n\nDropout 0.25\nLinear(512→5)\n\n5 类 logits','#F4EAF7','#713387'),
    ]
    for x,y,w,h,txt,fc,ec in boxes:
        p=FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.45,rounding_size=1.4',fc=fc,ec=ec,lw=1.2); ax.add_patch(p); ax.text(x+w/2,y+h/2,txt,ha='center',va='center',fontsize=8.5,color='#1F2937',linespacing=1.4)
    for x1,x2 in [(17.5,19.4),(36.4,38.4),(64.8,67.0),(82.7,84.6)]:
        ax.add_patch(FancyArrowPatch((x1,56),(x2,56),arrowstyle='-|>',mutation_scale=13,lw=1.5,color='#374151',shrinkA=2,shrinkB=2))
    ax.text(50,11,'掩码 m ∈ {0,1}¹²：缺失导联信号置零，同时显式输入 0 指示；归一化统计量仅在训练集计算。',ha='center',fontsize=8.5,color='#374151')
    ax.text(50,3,'单模型支持任意非空导联集合  ·  可训练参数 447,045  ·  结构化 LeadDrop 仅在训练时采样缺失视图',ha='center',fontsize=8.5,color='#111827',fontweight='bold')
    save(fig,'fig03_architecture.png')


def training_curves():
    tags=[('ERM','erm_s42','ERM'),('LeadDrop-IID','ld_iid_s42','LeadDrop-IID'),('LeadDrop-S','ld_struct_s42','LeadShift-ECG（最终）'),('LeadDrop-S+MVC','leadshift_s42','LeadShift-ECG + MVC')]
    fig,axs=plt.subplots(1,2,figsize=(12.0,3.85))
    ax=axs[0]
    for name,tag,label in tags:
        h=json.loads((ROOT/'results/runs'/tag/'history.json').read_text())
        col=COLORS[{'ERM':'ERM','LeadDrop-IID':'LeadDrop-IID','LeadDrop-S':'LeadShift-ECG','LeadDrop-S+MVC':'LeadDrop-MVC (consistency weight 0.2)'}[name]]
        ax.plot([r['epoch'] for r in h],[r['train_loss'] for r in h],lw=1.9,label=label,color=col)
    ax.set_yscale('log'); ax.set_xlabel('训练轮次 (epoch)'); ax.set_ylabel('训练损失（对数轴）'); ax.grid(alpha=.22,ls='--'); ax.legend(frameon=False,fontsize=7.5,loc='upper right'); ax.set_title('(a) 训练损失（seed=42）',loc='left',fontweight='bold')
    ax=axs[1]
    for name,tag,label in tags:
        h=json.loads((ROOT/'results/runs'/tag/'history.json').read_text()); xs=[r['epoch'] for r in h if r['val']]; ys=[r['val']['mean4'] for r in h if r['val']]
        col=COLORS[{'ERM':'ERM','LeadDrop-IID':'LeadDrop-IID','LeadDrop-S':'LeadShift-ECG','LeadDrop-S+MVC':'LeadDrop-MVC (consistency weight 0.2)'}[name]]
        ax.plot(xs,ys,lw=1.9,marker='o',ms=3,label=label,color=col)
        bi=int(np.argmax(ys)); ax.scatter([xs[bi]],[ys[bi]],marker='*',s=95,color=col,zorder=5,edgecolor='white',linewidth=.5)
    ax.set_xlabel('训练轮次 (epoch)'); ax.set_ylabel('验证集四视图平均 AUROC'); ax.grid(alpha=.22,ls='--'); ax.set_title('(b) 验证表现与选中的检查点（★）',loc='left',fontweight='bold')
    fig.tight_layout(w_pad=2.0); save(fig,'fig04_training_curves.png')


def main_auroc():
    agg=json.loads((TAB/'aggregate.json').read_text(encoding='utf-8'))['groups']; x=np.arange(7)
    fig,ax=plt.subplots(figsize=(9.0,4.15))
    y0=np.array([agg['ERM'][r]['auroc']['mean'] for r in EVAL_REGIMES]); e0=np.array([agg['ERM'][r]['auroc']['std'] for r in EVAL_REGIMES])
    y1=np.array([agg['LeadShift-ECG'][r]['auroc']['mean'] for r in EVAL_REGIMES]); e1=np.array([agg['LeadShift-ECG'][r]['auroc']['std'] for r in EVAL_REGIMES])
    ax.fill_between(x,y0,y1,color='#56B4E9',alpha=.12)
    ax.errorbar(x,y0,yerr=e0,marker='o',ms=5,lw=2,capsize=3,color=COLORS['ERM'],label='ERM（仅完整导联训练）')
    ax.errorbar(x,y1,yerr=e1,marker='s',ms=5,lw=2,capsize=3,color=COLORS['LeadShift-ECG'],label='LeadShift-ECG（结构化 LeadDrop）')
    for i in range(7): ax.annotate(f'+{(y1[i]-y0[i])*100:.1f}',xy=(i,(y1[i]+y0[i])/2),xytext=(0,0),textcoords='offset points',ha='center',va='center',fontsize=7.5,color='#075985',bbox=dict(boxstyle='round,pad=.15',fc='white',ec='none',alpha=.75))
    ax.set_xticks(x); ax.set_xticklabels(REG_CHINESE); ax.set_ylabel('测试集宏平均 AUROC（均值 ± 标准差，3 seeds）'); ax.set_ylim(.50,.97); ax.grid(axis='y',alpha=.25,ls='--')
    ax.legend(frameon=False,loc='lower center',bbox_to_anchor=(.5,1.01),ncol=2,fontsize=8.3); fig.tight_layout(); save(fig,'fig05_main_auroc.png')


def ablation_heatmap():
    agg=json.loads((TAB/'aggregate.json').read_text(encoding='utf-8'))['groups']; rows=['ERM','LeadDrop-IID','LeadShift-ECG','LeadDrop-MVC (consistency weight 0.2)']; labs=['ERM','LeadDrop-IID','LeadShift-ECG\n（最终）','LeadShift-ECG\n+ MVC']
    A=np.array([[agg[g][r]['auroc']['mean'] for r in EVAL_REGIMES] for g in rows])
    fig,ax=plt.subplots(figsize=(9.1,3.75)); im=ax.imshow(A,cmap='YlGnBu',vmin=.55,vmax=.935,aspect='auto')
    for i in range(4):
        for j in range(7):
            ax.text(j,i,f'{A[i,j]:.3f}',ha='center',va='center',color='white' if A[i,j]>.84 else '#172554',fontsize=9,fontweight='bold' if i==2 else 'normal')
    ax.set_xticks(range(7)); ax.set_xticklabels(REG_CHINESE); ax.set_yticks(range(4)); ax.set_yticklabels(labs)
    ax.add_patch(plt.Rectangle((-.5,1.5),7,1,fill=False,edgecolor='#D55E00',lw=2.5,clip_on=False))
    ax.set_xticks(np.arange(-.5,7,1),minor=True); ax.set_yticks(np.arange(-.5,4,1),minor=True); ax.grid(which='minor',color='white',lw=1.3); ax.tick_params(which='minor',length=0)
    for s in ax.spines.values(): s.set_visible(False)
    cb=fig.colorbar(im,ax=ax,fraction=.03,pad=.025); cb.set_label('测试宏平均 AUROC（3 seeds 均值）',fontsize=8); cb.ax.tick_params(labelsize=7)
    fig.tight_layout(); save(fig,'fig06_ablation_heatmap.png')


def calibration_uncertainty():
    agg=json.loads((TAB/'aggregate.json').read_text(encoding='utf-8'))['groups']
    man=json.loads((ROOT/'results/final_manifest.json').read_text(encoding='utf-8'))
    y=np.load(ROOT/'data/processed/labels.npy')[np.load(ROOT/'data/processed/split.npy')==2].astype(int)
    fig,axs=plt.subplots(1,3,figsize=(11.8,4.85))
    # (a) reliability diagram under random50
    ax=axs[0]
    ax.plot([0,1],[0,1],ls='--',color='#9CA3AF',lw=1,label='理想校准')
    for g,label,col in [('ERM','ERM',COLORS['ERM']),('LeadShift-ECG','LeadShift-ECG',COLORS['LeadShift-ECG'])]:
        arrs=[np.load(ROOT/'results/runs'/t/'test_predictions.npz')['random50'] for t in man['main_comparison'][g]]
        p=np.mean(np.stack(arrs),axis=(0,1)).ravel()
        # p from mean over masks/seeds keeps shape [n,5]; y.ravel() matches row-major [n,5]
        yy=y.reshape(-1)
        bins=np.linspace(0,1,11); xs=[]; ys=[]
        for a,b in zip(bins[:-1],bins[1:]):
            m=(p>a)&(p<=b)
            if m.sum()>=20: xs.append(p[m].mean()); ys.append(yy[m].mean())
        ax.plot(xs,ys,'-o',ms=4,lw=1.8,color=col,label=label)
    ax.set_xlabel('预测阳性概率'); ax.set_ylabel('实际阳性率'); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.legend(frameon=False,fontsize=7.5); ax.grid(alpha=.2,ls='--'); ax.set_title('(a) 可靠性曲线（随机缺50%）',loc='left',fontweight='bold')
    # (b) ECE across regimes before/after temperature scaling
    ax=axs[1]
    for g,label,col,ls in [('ERM','ERM',COLORS['ERM'],'--'),('LeadShift-ECG','LeadShift',COLORS['LeadShift-ECG'],'--')]:
        raw=[agg[g][r]['ece_positive']['mean'] for r in EVAL_REGIMES]; cal=[agg[g][r]['ece_after_temperature']['mean'] for r in EVAL_REGIMES]
        ax.plot(range(7),raw,ls=ls,marker='o',ms=4,color=col,lw=1.6,label=label+' 原始')
        ax.plot(range(7),cal,ls='-',marker='s',ms=3.8,color=col,lw=1.6,label=label+' 温度缩放')
    ax.set_xticks(range(7)); ax.set_xticklabels(['完整','缺25%','缺50%','仅胸','仅肢体','3导','单II']); ax.set_ylabel('期望校准误差 ECE（越低越好）'); ax.grid(alpha=.2,ls='--'); ax.legend(frameon=False,fontsize=6.8,ncol=2,loc='upper left'); ax.set_title('(b) 不同导联状态下的概率校准',loc='left',fontweight='bold')
    # (c) risk-coverage under random50
    ax=axs[2]; cov=[.5,.6,.7,.8,.9,.95,1.0]
    for g,label,col in [('ERM','ERM',COLORS['ERM']),('LeadShift-ECG','LeadShift-ECG',COLORS['LeadShift-ECG'])]:
        risk=[agg[g]['random50']['risk_coverage'][str(c)]['mean']*100 for c in cov]
        ax.plot(np.array(cov)*100,risk,'-o',ms=4,lw=1.8,color=col,label=label)
    ax.set_xlabel('保留的样本比例 (%)'); ax.set_ylabel('被保留样本的平均汉明错误率 (%)'); ax.grid(alpha=.2,ls='--'); ax.legend(frameon=False,fontsize=8); ax.set_title('(c) 选择性预测：风险–覆盖率（缺50%）',loc='left',fontweight='bold')
    fig.tight_layout(w_pad=1.8); save(fig,'fig07_calibration_risk.png')


def conformal():
    agg=json.loads((TAB/'aggregate.json').read_text(encoding='utf-8'))['groups']; x=np.arange(7)
    fig,axs=plt.subplots(1,2,figsize=(11.2,3.9))
    for g,label,col,m in [('ERM','ERM',COLORS['ERM'],'o'),('LeadShift-ECG','LeadShift-ECG',COLORS['LeadShift-ECG'],'s')]:
        y=np.array([agg[g][r]['conformal']['coverage']['mean'] for r in EVAL_REGIMES]); e=np.array([agg[g][r]['conformal']['coverage']['std'] for r in EVAL_REGIMES])
        axs[0].errorbar(x,y,yerr=e,marker=m,ms=4.5,lw=1.7,capsize=2.5,color=col,label=label)
    axs[0].axhline(.9,color='#D55E00',ls='--',lw=1.3,label='名义覆盖率 90%'); axs[0].set_xticks(x); axs[0].set_xticklabels(REG_CHINESE); axs[0].set_ylim(.875,.915); axs[0].set_ylabel('实际边际覆盖率（3 seeds）'); axs[0].legend(frameon=False,fontsize=7.5,ncol=3,loc='lower center',bbox_to_anchor=(.5,-.34)); axs[0].grid(axis='y',alpha=.2,ls='--'); axs[0].set_title('(a) 保形预测覆盖率',loc='left',fontweight='bold')
    for g,label,col,m in [('ERM','ERM',COLORS['ERM'],'o'),('LeadShift-ECG','LeadShift-ECG',COLORS['LeadShift-ECG'],'s')]:
        y=np.array([agg[g][r]['conformal']['set_size']['mean'] for r in EVAL_REGIMES]); e=np.array([agg[g][r]['conformal']['set_size']['std'] for r in EVAL_REGIMES])
        axs[1].errorbar(x,y,yerr=e,marker=m,ms=4.5,lw=1.7,capsize=2.5,color=col,label=label)
    axs[1].set_xticks(x); axs[1].set_xticklabels(REG_CHINESE); axs[1].set_ylabel('平均预测集合大小（越小越高效）'); axs[1].legend(frameon=False,fontsize=8,loc='upper left'); axs[1].grid(axis='y',alpha=.2,ls='--'); axs[1].set_title('(b) 相同覆盖率下的预测集合大小',loc='left',fontweight='bold')
    fig.tight_layout(w_pad=1.8); save(fig,'fig08_conformal.png')


if __name__=='__main__':
    data_overview(); lead_protocols(); architecture(); training_curves(); main_auroc(); ablation_heatmap(); calibration_uncertainty(); conformal()
