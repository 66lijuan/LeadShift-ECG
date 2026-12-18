"""Build a validated, memory-mappable ECG tensor from the raw PTB-XL WFDB files.

Outputs (under data/processed):
  signals.npy  float16 [21799, 12, 1000] in mV, original ecg_id order
  labels.npy   uint8   [21799, 5] diagnostic-superclass multi-labels
  split.npy    int8    [21799] 0=train(folds1-8), 1=val(fold9), 2=test(fold10), -1=no superclass
  lead_stats.npz train-only per-lead mean/std
  preprocessing_audit.json
"""
from __future__ import annotations
import ast, hashlib, json, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np
import pandas as pd

DAY = "https://physionet.org/files/ptb-xl/1.0.3/"
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data'/'ptbxl'
OUT = ROOT/'data'/'processed'; OUT.mkdir(parents=True, exist_ok=True)
RES = ROOT/'results'; RES.mkdir(exist_ok=True)
CLASSES = ['NORM','MI','STTC','CD','HYP']
N = 21799

def main():
    t0=time.time()
    df=pd.read_csv(DATA/'ptbxl_database.csv',index_col='ecg_id').sort_index()
    assert len(df)==N and df.index.is_monotonic_increasing and df.index.is_unique
    ecg_ids=df.index.to_numpy(dtype=np.int32)
    df['scp_codes']=df.scp_codes.apply(ast.literal_eval)
    scp=pd.read_csv(DATA/'scp_statements.csv',index_col=0)
    diag=scp[scp.diagnostic==1]
    def aggregate(c):
        return sorted({diag.loc[k,'diagnostic_class'] for k in c if k in diag.index})
    classes=df.scp_codes.apply(aggregate)
    Y=np.zeros((N,5),dtype=np.uint8)
    for i,cs in enumerate(classes):
        for j,c in enumerate(CLASSES): Y[i,j]=int(c in cs)
    split=np.full(N,-1,dtype=np.int8)
    fold=df.strat_fold.to_numpy()
    for i,f in enumerate(fold):
        if Y[i].sum()==0: continue
        split[i]=0 if f<=8 else (1 if f==9 else 2)
    sig=np.lib.format.open_memmap(OUT/'signals.npy',mode='w+',dtype=np.float16,shape=(N,12,1000))
    hashes=[]; bad=[]; hdr_variants=defaultdict(int); flat_counts=np.zeros(12,dtype=np.int64)
    minv=1e9; maxv=-1e9
    for i in range(N):
        ecg_id=int(ecg_ids[i])
        rec=str(df.iloc[i]['filename_lr'])
        dat=DATA/(rec+'.dat'); hea=DATA/(rec+'.hea')
        first=hea.read_text().splitlines()[0].split()
        hdr_variants[' '.join(first[1:4])]+=1
        lines=hea.read_text().splitlines()[1:]
        if len(lines)!=12: bad.append((ecg_id,'lead_count')); continue
        gains=[]; baselines=[]; names=[]
        for ln in lines:
            p=ln.split()
            names.append(p[-1]); gains.append(float(p[2].split('(')[0].split('/')[0]))
            baselines.append(float(p[2].split('(')[1].split(')')[0]) if '(' in p[2] else 0.0)
        if len(set(gains))!=1 or len(set(baselines))!=1 or any(abs(g-1000.0)>1e-6 for g in gains) or any(abs(b)>.01 for b in baselines):
            bad.append((ecg_id,f'gain/baseline {set(gains)} {set(baselines)}')); continue
        raw=dat.read_bytes(); hashes.append(hashlib.blake2b(raw,digest_size=16).hexdigest())
        x=np.frombuffer(raw,dtype='<i2').reshape(1000,12).T.astype(np.float32)/1000.0
        if x.shape!=(12,1000) or not np.isfinite(x).all(): bad.append((ecg_id,'bad shape/values')); continue
        flat_counts+=(x.std(axis=1)<1e-6)
        minv=min(minv,float(x.min())); maxv=max(maxv,float(x.max()))
        sig[i]=x.astype(np.float16)
        if (i+1)%2000==0: print(i+1,'records',round(time.time()-t0,1),'s',flush=True)
    sig.flush(); del sig
    # exact duplicate waveforms, including records without a superclass
    groups=defaultdict(list)
    for i,h in enumerate(hashes): groups[h].append(int(ecg_ids[i]))
    dups=[v for v in groups.values() if len(v)>1]
    dup_cross=[]; dup_same=0
    for g in dups:
        fs={int(fold[i-1]) for i in g}
        if len(fs)>1: dup_cross.append(g)
        else: dup_same+=1
    # Train-only standardization (labeled records only).
    trinds=np.flatnonzero(split==0)
    arr=np.load(OUT/'signals.npy',mmap_mode='r')
    s=0.0; ss=0.0; count=0
    for a in range(0,len(trinds),1024):
        idx=trinds[a:a+1024]; z=arr[idx].astype(np.float32)
        s+=z.sum(axis=(0,2),dtype=np.float64); ss+=(z*z).sum(axis=(0,2),dtype=np.float64); count+=z.shape[0]*z.shape[2]
    mean=s/count; std=np.sqrt(ss/count-mean*mean)
    np.savez(OUT/'lead_stats.npz',mean=mean.astype(np.float32),std=std.astype(np.float32))
    np.save(OUT/'labels.npy',Y); np.save(OUT/'split.npy',split); np.save(OUT/'ecg_ids.npy',ecg_ids)
    audit={
      'n_records':N,'n_excluded_zero_superclass':int((split<0).sum()),
      'split_counts':{'train':int((split==0).sum()),'val':int((split==1).sum()),'test':int((split==2).sum())},
      'split_counts_by_fold':{str(k):int(v) for k,v in pd.Series(split).value_counts().sort_index().items()},
      'header_variants':dict(hdr_variants),'bad_headers_or_signals':bad,
      'value_range_mV':[minv,maxv],
      'flat_lead_fraction_per_lead':{str(j):float(flat_counts[j]/N) for j in range(12)},
      'exact_duplicate_groups':dups,'n_duplicate_groups':len(dups),
      'n_records_in_duplicate_groups':int(sum(len(g) for g in dups)),
      'n_duplicate_groups_same_fold':dup_same,'duplicate_groups_cross_fold':dup_cross,
      'train_only_lead_mean_mV':mean.tolist(),'train_only_lead_std_mV':std.tolist(),
      'class_counts_labeled':{c:int(Y[split>=0,j].sum()) for j,c in enumerate(CLASSES)},
      'split_class_prevalence':{name:{c:float(Y[split==k,j].mean()) for j,c in enumerate(CLASSES)} for name,k in [('train',0),('val',1),('test',2)]},
      'split_class_counts':{name:{c:int(Y[split==k,j].sum()) for j,c in enumerate(CLASSES)} for name,k in [('train',0),('val',1),('test',2)]},
      'elapsed_s':round(time.time()-t0,1),
    }
    (RES/'preprocessing_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:audit[k] for k in ['bad_headers_or_signals','duplicate_groups_cross_fold','n_duplicate_groups','n_records_in_duplicate_groups','split_counts','value_range_mV','class_counts_labeled']},ensure_ascii=False,indent=2))

if __name__=='__main__': main()
