"""Demographic subgroup and thresholded error analyses for the frozen test predictions."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.metrics import class_auroc, point_metrics

CLASSES=['NORM','MI','STTC','CD','HYP']

def main():
    man=json.loads((ROOT/'results/final_manifest.json').read_text(encoding='utf-8'))
    meta=pd.read_csv(ROOT/'results/metadata_clean.csv',index_col=0)
    ids=np.load(ROOT/'data/processed/ecg_ids.npy'); sp=np.load(ROOT/'data/processed/split.npy'); y=np.load(ROOT/'data/processed/labels.npy')[sp==2].astype(int)
    mr=meta.loc[ids[sp==2]].copy(); age=mr.age.where(mr.age<=120)
    masks={'sex_0':mr.sex==0,'sex_1':mr.sex==1,'age_lt50':age<=49,'age_50_64':(age>=50)&(age<=64),'age_65plus':age>=65}
    groups={**man['main_comparison']}
    rows=[]
    for g,tags in groups.items():
        for r in ['full','random50']:
            arrays=[np.load(ROOT/'results/runs'/t/'test_predictions.npz')[r] for t in tags]
            for name,m in masks.items():
                m=m.to_numpy(); vals=[]
                for arr in arrays:
                    # each seed: average metric over fixed mask repetitions
                    vals.append(np.mean([np.nanmean(class_auroc(y[m],arr[k][m])) for k in range(arr.shape[0])]))
                rows.append({'group':g,'regime':r,'subgroup':name,'n':int(m.sum()),'auroc_mean':float(np.mean(vals)),'auroc_std':float(np.std(vals))})
    pd.DataFrame(rows).to_csv(ROOT/'results/tables/subgroup_auroc.csv',index=False,encoding='utf-8-sig')
    # thresholded detection errors for ERM and selected model, seed-averaged probabilities per rep
    erows=[]
    for g,tags in groups.items():
        for r in ['full','random25','random50','no_limb','no_chest','single_II']:
            arr=np.mean(np.stack([np.load(ROOT/'results/runs'/t/'test_predictions.npz')[r] for t in tags]),axis=0)
            pred=arr.mean(axis=0)>=0.5
            for j,c in enumerate(CLASSES):
                yt=y[:,j]==1; yp=pred[:,j]
                erows.append({'group':g,'regime':r,'class':c,'n_positive':int(yt.sum()),'TP':int((yt&yp).sum()),'FP':int((~yt&yp).sum()),'FN':int((yt&~yp).sum()),'TN':int((~yt&~yp).sum()),
                              'recall':float((yt&yp).sum()/max(1,yt.sum())),'precision':float((yt&yp).sum()/max(1,(yt&yp).sum()+(~yt&yp).sum()))})
    pd.DataFrame(erows).to_csv(ROOT/'results/tables/error_counts.csv',index=False,encoding='utf-8-sig')
    print('Subgroup AUROC:')
    print(pd.DataFrame(rows).to_string(index=False))
    print('\nError counts saved:',len(erows),'rows')

if __name__=='__main__': main()
