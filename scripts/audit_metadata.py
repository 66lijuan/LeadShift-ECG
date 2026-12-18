"""Audit the PTB-XL metadata and write deterministic summary artifacts."""
from __future__ import annotations
import ast, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'ptbxl'
OUT = ROOT / 'results'
OUT.mkdir(exist_ok=True)
CLASSES = ['NORM', 'MI', 'STTC', 'CD', 'HYP']

df = pd.read_csv(DATA/'ptbxl_database.csv', index_col='ecg_id')
df['scp_codes'] = df['scp_codes'].apply(ast.literal_eval)
scp = pd.read_csv(DATA/'scp_statements.csv', index_col=0)
diag = scp[scp['diagnostic'] == 1].copy()

def aggregate(codes):
    return sorted({diag.loc[k, 'diagnostic_class'] for k in codes if k in diag.index})

df['classes'] = df['scp_codes'].apply(aggregate)
for c in CLASSES:
    df['y_'+c] = df['classes'].apply(lambda x: int(c in x))
Y = df[['y_'+c for c in CLASSES]]
report = {
 'n_records': int(len(df)),
 'n_patients': int(df['patient_id'].nunique()),
 'records_per_patient': {str(k): int(v) for k,v in df.groupby('patient_id').size().value_counts().sort_index().items()},
 'missing': {c: int(df[c].isna().sum()) for c in ['age','sex','height','weight','site','device','report']},
 'sex_counts': {str(k): int(v) for k,v in df['sex'].value_counts(dropna=False).items()},
 'age_summary': {k: float(v) for k,v in df['age'].describe().items()},
 'fold_counts': {str(k): int(v) for k,v in df['strat_fold'].value_counts().sort_index().items()},
 'site_counts': {str(k): int(v) for k,v in df['site'].value_counts(dropna=False).items()},
 'device_counts': {str(k): int(v) for k,v in df['device'].value_counts(dropna=False).items()},
 'class_counts': {c: int(Y['y_'+c].sum()) for c in CLASSES},
 'class_prevalence': {c: float(Y['y_'+c].mean()) for c in CLASSES},
 'n_labels_per_record': {str(k): int(v) for k,v in Y.sum(axis=1).value_counts().sort_index().items()},
 'cooccurrence': Y.T.dot(Y).astype(int).to_dict(),
 'n_diagnostic_statements': int(len(diag)),
 'unmapped_nonempty': int((Y.sum(axis=1)==0).sum()),
 'fold_patient_overlap': {},
 'fold_prevalence': {},
 'age_sex_missing_by_class': {},
}
# Any patient appearing in >1 official fold would make a patient-disjoint evaluation essential.
pf = df.groupby('patient_id')['strat_fold'].nunique()
report['n_patients_in_multiple_folds'] = int((pf>1).sum())
report['n_patients_in_one_fold'] = int((pf==1).sum())
report['records_with_zero_classes'] = int((Y.sum(axis=1)==0).sum())
for fold in range(1,11):
    m=df['strat_fold']==fold
    report['fold_patient_overlap'][str(fold)] = {
        'records':int(m.sum()),
        'patients':int(df.loc[m,'patient_id'].nunique()),
        'prevalence':{c:round(float(Y.loc[m,'y_'+c].mean()),6) for c in CLASSES},
    }
for c in CLASSES:
    for sex in [0,1]:
        m=(df['sex']==sex)
        report['age_sex_missing_by_class'].setdefault(c,{})['sex_'+str(sex)] = {'n':int(m.sum()),'prevalence':round(float(Y.loc[m,'y_'+c].mean()),4)}
report['age_sex_missing_by_class']['age_missing']={'n':int(df['age'].isna().sum())}
# Deterministic sample record ids for visual/qualitative examples (no cherry-picking later).
report['example_ids'] = {c: int(df.loc[df['y_'+c]==1].sort_values(['strat_fold','age']).iloc[0].name) for c in CLASSES}
(OUT/'metadata_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
df[['patient_id','age','sex','site','device','strat_fold','filename_lr','classes'] + ['y_'+c for c in CLASSES]].to_csv(OUT/'metadata_clean.csv',index=True)
print(json.dumps({k:report[k] for k in ['n_records','n_patients','records_per_patient','missing','class_counts','class_prevalence','n_labels_per_record','n_patients_in_multiple_folds','records_with_zero_classes','fold_counts']},ensure_ascii=False,indent=2))
print('\nFold prevalence:')
print(pd.DataFrame({k:v['prevalence'] for k,v in report['fold_patient_overlap'].items()}).T.round(3).to_string())
