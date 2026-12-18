"""Print multi-seed validation AUROC (used only for method selection; test is untouched)."""
import json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    'ERM': ['erm_s42', 'erm_s2024', 'erm_s2025'],
    'LD-IID': ['ld_iid_s42', 'ld_iid_s2024', 'ld_iid_s2025'],
    'LD-S': ['ld_struct_s42', 'ld_struct_s2024', 'ld_struct_s2025'],
    'MVC': ['leadshift_s42', 'leadshift_s2024', 'leadshift_s2025'],
}
REGIMES = ['full', 'random25', 'random50', 'no_limb', 'no_chest', 'reduced3', 'single_II']
print('regime'.ljust(12), *[g.center(19) for g in GROUPS])
for r in REGIMES:
    cols = []
    for tags in GROUPS.values():
        vals = [json.load(open(ROOT / 'results/runs' / t / 'summary.json', encoding='utf-8'))['val'][r]['auroc'] for t in tags]
        cols.append(f'{np.mean(vals):.4f} +/- {np.std(vals):.4f}'.center(19))
    print(r.ljust(12), *cols)
print('\nMean validation AUROC across seven regimes:')
for g, tags in GROUPS.items():
    vals = [np.mean([json.load(open(ROOT / 'results/runs' / t / 'summary.json', encoding='utf-8'))['val'][r]['auroc'] for r in REGIMES]) for t in tags]
    print(g, round(float(np.mean(vals)), 5), 'std', round(float(np.std(vals)), 5), 'best_epochs', [json.load(open(ROOT / 'results/runs' / t / 'summary.json', encoding='utf-8'))['best_epoch'] for t in tags])
