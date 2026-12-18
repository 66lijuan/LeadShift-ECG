"""Aggregate frozen test results across seeds, compute tables and paired bootstrap CIs."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.metrics import class_auroc, binary_auc
from src.data import CLASSES

REGIMES = ['full','random25','random50','no_limb','no_chest','reduced3','single_II']
TABLES = ROOT/'results'/'tables'; TABLES.mkdir(parents=True, exist_ok=True)


def mean_std(vals):
    v=np.asarray(vals,dtype=float); return float(v.mean()), float(v.std(ddof=0))


def main():
    man=json.loads((ROOT/'results'/'final_manifest.json').read_text(encoding='utf-8'))
    groups={**man['main_comparison'], **man['ablation_only']}
    allres={}; long=[]; pcs={}; confs={}; calib={}; risk={}
    for group,tags in groups.items():
        allres[group]={}
        for r in REGIMES:
            runs=[json.loads((ROOT/'results/runs'/t/'test_eval.json').read_text(encoding='utf-8'))['results'][r] for t in tags]
            allres[group][r]={}
            for m in ['auroc','auprc','macro_f1','micro_f1','brier','ece_positive','ece_after_temperature']:
                mu,sd=mean_std([x[m]['mean'] for x in runs]); allres[group][r][m]={'mean':mu,'std':sd}
            allres[group][r]['auroc_per_class']={}; allres[group][r]['auprc_per_class']={}
            for j,c in enumerate(CLASSES):
                mu,sd=mean_std([x['auroc_per_class'][c]['mean'] for x in runs]); allres[group][r]['auroc_per_class'][c]={'mean':mu,'std':sd}
                mu,sd=mean_std([x['auprc_per_class'][c]['mean'] for x in runs]); allres[group][r]['auprc_per_class'][c]={'mean':mu,'std':sd}
            allres[group][r]['conformal']={k:{'mean':mean_std([x['conformal'][k]['mean'] for x in runs])[0],'std':mean_std([x['conformal'][k]['mean'] for x in runs])[1]} for k in ['coverage','set_size']}
            allres[group][r]['temperature']={'mean':mean_std([x['temperature']['mean'] for x in runs])[0],'std':mean_std([x['temperature']['mean'] for x in runs])[1]}
            allres[group][r]['risk_coverage']={k:{'mean':mean_std([x['risk_coverage'][k]['mean'] for x in runs])[0],'std':mean_std([x['risk_coverage'][k]['mean'] for x in runs])[1]} for k in runs[0]['risk_coverage']}
            for t,run in zip(tags,runs):
                cfg=json.loads((ROOT/'results/runs'/t/'config.json').read_text())
                long.append({'group':group,'tag':t,'seed':cfg['seed'],'regime':r,
                             **{m:run[m]['mean'] for m in ['auroc','auprc','macro_f1','micro_f1','brier','ece_positive','ece_after_temperature']},
                             'ece_raw':run['ece_positive']['mean'],'ece_calibrated':run['ece_after_temperature']['mean'],
                             'conf_coverage':run['conformal']['coverage']['mean'],'conf_set_size':run['conformal']['set_size']['mean'],
                             'temperature':run['temperature']['mean']})
    pd.DataFrame(long).to_csv(TABLES/'test_by_seed.csv',index=False,encoding='utf-8-sig')
    # compact wide CSVs for report tables
    for metric in ['auroc','auprc','macro_f1','brier','ece_positive','ece_after_temperature']:
        rows=[]
        for g in groups:
            row={'method':g}
            for r in REGIMES: row[r]=f"{allres[g][r][metric]['mean']:.4f} ± {allres[g][r][metric]['std']:.4f}"
            rows.append(row)
        pd.DataFrame(rows).to_csv(TABLES/f'{metric}_main.csv',index=False,encoding='utf-8-sig')
    for r in REGIMES:
        rows=[]
        for g in groups:
            rows.append({'method':g,'auroc':f"{allres[g][r]['auroc']['mean']:.4f} ± {allres[g][r]['auroc']['std']:.4f}",
                         'auprc':f"{allres[g][r]['auprc']['mean']:.4f} ± {allres[g][r]['auprc']['std']:.4f}",
                         'macro_f1':f"{allres[g][r]['macro_f1']['mean']:.4f} ± {allres[g][r]['macro_f1']['std']:.4f}",
                         'brier':f"{allres[g][r]['brier']['mean']:.4f} ± {allres[g][r]['brier']['std']:.4f}",
                         'ece_raw':f"{allres[g][r]['ece_positive']['mean']:.4f} ± {allres[g][r]['ece_positive']['std']:.4f}",
                         'ece_cal':f"{allres[g][r]['ece_after_temperature']['mean']:.4f} ± {allres[g][r]['ece_after_temperature']['std']:.4f}",
                         'coverage':f"{allres[g][r]['conformal']['coverage']['mean']:.4f}",
                         'set_size':f"{allres[g][r]['conformal']['set_size']['mean']:.3f}"})
        pd.DataFrame(rows).to_csv(TABLES/f'detailed_{r}.csv',index=False,encoding='utf-8-sig')
    # Per-class AUROC and conformal by regime for selected vs ERM.
    for r in REGIMES:
        rows=[]
        for g in man['main_comparison']:
            row={'method':g}
            for c in CLASSES: row[c]=f"{allres[g][r]['auroc_per_class'][c]['mean']:.4f} ± {allres[g][r]['auroc_per_class'][c]['std']:.4f}"
            rows.append(row)
        pd.DataFrame(rows).to_csv(TABLES/f'perclass_auroc_{r}.csv',index=False,encoding='utf-8-sig')
    # Patient-cluster paired bootstrap on the same per-seed, per-mask metrics as the main table.
    meta=pd.read_csv(ROOT/'results'/'metadata_clean.csv',index_col=0)
    proc=np.load(ROOT/'data'/'processed'/'ecg_ids.npy'); split=np.load(ROOT/'data'/'processed'/'split.npy')
    y=np.load(ROOT/'data'/'processed'/'labels.npy')[split==2].astype(int); ids=proc[split==2]
    patients=meta.loc[ids,'patient_id'].to_numpy(); upat,inv=np.unique(patients,return_inverse=True); pat_idx=[np.flatnonzero(inv==j) for j in range(len(upat))]
    rng=np.random.default_rng(20261218); B=int(__import__('os').environ.get('BOOTSTRAP_B','600'))
    compare={}
    for r in REGIMES:
        ps={}
        for g in ['ERM','LeadShift-ECG']:
            tags=man['main_comparison'][g]
            arrs=[np.load(ROOT/'results/runs'/t/'test_predictions.npz')[r] for t in tags]
            ps[g]=np.stack(arrs).astype(np.float32)  # [seed, repetition, record, class]
        R=ps['ERM'].shape[1]
        def delta(idx):
            d=[]
            for s in range(len(ps['ERM'])):
                for k in range(R):
                    a=class_auroc(y[idx],ps['LeadShift-ECG'][s,k][idx]); b=class_auroc(y[idx],ps['ERM'][s,k][idx])
                    d.append(float(np.nanmean(np.asarray(a)-np.asarray(b))))
            return float(np.mean(d))
        obs=delta(np.arange(len(y))); boot=np.empty(B)
        for b in range(B):
            # resample patients as clusters, retaining all their recordings
            sel=rng.integers(0,len(upat),len(upat)); idx=np.concatenate([pat_idx[j] for j in sel]); boot[b]=delta(idx)
        extreme=(1.0 + min(float((boot<=0).sum()),float((boot>=0).sum()))) / (B + 1.0)
        compare[r]={'delta_auroc':obs,'ci95':[float(np.percentile(boot,2.5)),float(np.percentile(boot,97.5))],
                    'bootstrap_mean':float(boot.mean()),'p_two_sided_bootstrap':float(min(1.0,2*extreme)),
                    'positive_fraction':float((boot>0).mean()),'B':B,'n_patients':int(len(upat))}
    out={'groups':allres,'bootstrap_LeadShift_minus_ERM':compare,'notes':'Mean±std across 3 training seeds; per-seed value first averages available mask realizations. Bootstrap uses the same per-seed, per-mask metrics and patient-cluster resampling.'}
    (TABLES/'aggregate.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
    print('MAIN TEST AUROC (mean +/- std across seeds)')
    print(pd.read_csv(TABLES/'auroc_main.csv',encoding='utf-8-sig').to_string(index=False))
    print('\nBOOTSTRAP delta AUROC (paired, per-seed per-mask metrics):')
    for r,v in compare.items(): print(r,round(v['delta_auroc'],4),v['ci95'],'p=',v['p_two_sided_bootstrap'])
    print('\nAUPRC:')
    print(pd.read_csv(TABLES/'auprc_main.csv',encoding='utf-8-sig').to_string(index=False))

if __name__=='__main__': main()
