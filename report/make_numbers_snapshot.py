# -*- coding: utf-8 -*-
"""Create a compact snapshot of headline numbers used in the report from frozen artifacts."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
A=json.loads((ROOT/'results/tables/aggregate.json').read_text(encoding='utf-8'))['groups']
P=json.loads((ROOT/'results/preprocessing_audit.json').read_text(encoding='utf-8'))
M=json.loads((ROOT/'results/metadata_audit.json').read_text(encoding='utf-8'))
out={'dataset':{'records':M['n_records'],'patients':M['n_patients'],'excluded_zero_superclass':P['n_excluded_zero_superclass'],'split_counts':P['split_counts'],'classes':P['class_counts_labeled']},'headline_test':{}}
for r in ['full','random25','random50','single_II']:
    out['headline_test'][r]={k:{'auroc_mean':A[k][r]['auroc']['mean'],'auroc_std':A[k][r]['auroc']['std'],'auprc_mean':A[k][r]['auprc']['mean'],'macro_f1_mean':A[k][r]['macro_f1']['mean'],'brier_mean':A[k][r]['brier']['mean'],'ece_raw':A[k][r]['ece_positive']['mean'],'ece_temperature':A[k][r]['ece_after_temperature']['mean'],'conformal_coverage':A[k][r]['conformal']['coverage']['mean'],'conformal_set_size':A[k][r]['conformal']['set_size']['mean']} for k in ['ERM','LeadShift-ECG']}
(ROOT/'report/report_numbers.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print('saved report/report_numbers.json')
