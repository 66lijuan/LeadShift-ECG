"""Evaluate a frozen checkpoint on validation and test masks; includes calibration/conformal."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.data import load_splits, CLASSES
from src.masks import make_eval_masks, EVAL_REGIMES
from src.metrics import point_metrics, risk_coverage, conformal_multilabel, ece_per_class
from src.model import LeadAwareECGNet, count_parameters
from src.train import predict_prob


def _expit(z):
    return np.where(z >= 0, 1.0 / (1.0 + np.exp(-np.clip(z, -60, 60))),
                    np.exp(np.clip(z, -60, 60)) / (1.0 + np.exp(np.clip(z, -60, 60))))


def _logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def fit_temperature(y, p):
    z = _logit(p).ravel(); t = y.ravel()
    grid = np.exp(np.linspace(np.log(0.2), np.log(5.0), 501))
    best_t, best_nll = 1.0, float('inf')
    for T in grid:
        zz = z / T
        nll = float(np.mean(np.logaddexp(0, zz) - t * zz))
        if nll < best_nll:
            best_t, best_nll = float(T), nll
    return best_t


def aggregate(vals):
    a = np.asarray(vals, dtype=float)
    return {'mean': float(np.mean(a)), 'std': float(np.std(a, ddof=0)), 'values': a.tolist()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-dir', type=Path, required=True)
    ap.add_argument('--split', choices=['val','test'], default='test')
    args = ap.parse_args()
    run = args.run_dir.resolve()
    cfg = json.loads((run/'config.json').read_text())
    ck = torch.load(run/'model_best.pt', map_location='cpu', weights_only=False)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = LeadAwareECGNet(dropout=cfg['dropout']).to(device)
    model.load_state_dict(ck['state_dict']); model.eval()
    parts = ('val',) if args.split == 'val' else ('val', 'test')
    d = load_splits(device, norm='trainlead', parts=parts)
    x = d['x_'+args.split]; y = d['y_'+args.split].cpu().numpy().astype(int); n=len(y)
    val_y = d['y_val'].cpu().numpy().astype(int)
    # For test evaluation, masks are independent of any validation-based choices.
    mask_seed = 20260101 if args.split=='test' else 20260317
    # Validation masks already stored by train.py; reusing them is exact.
    if args.split=='val':
        vp = np.load(run/'val_predictions.npz')
    results={}; prob_store={}
    for regime in EVAL_REGIMES:
        masks=make_eval_masks(regime,n,seed=mask_seed,repeats=5)
        p=predict_prob(model,x,masks,device)
        prob_store[regime]=p
        if args.split=='test':
            valp=np.load(run/'val_predictions.npz')[regime]
        else:
            valp=p
            val_y=y
        point=[point_metrics(y,p[r]) for r in range(len(p))]
        # one temperature per regime fitted on validation, then frozen for each test mask replicate
        temps=[]; calibrated=[]
        for r in range(len(p)):
            T=fit_temperature(val_y, valp[r]); temps.append(T)
            pc=_expit(_logit(p[r])/T)
            calibrated.append(point_metrics(y,pc))
        rr={k:aggregate([m[k] for m in point]) for k in point[0] if k not in ('auroc_per_class','auprc_per_class')}
        rr['auroc_per_class']={c:aggregate([m['auroc_per_class'][j] for m in point]) for j,c in enumerate(CLASSES)}
        rr['auprc_per_class']={c:aggregate([m['auprc_per_class'][j] for m in point]) for j,c in enumerate(CLASSES)}
        rr['temperature']=aggregate(temps)
        rr['calibrated']={k:aggregate([m[k] for m in calibrated]) for k in ['brier','ece_positive']}
        rr['raw_ece']=rr['ece_positive']; rr['ece_after_temperature']=rr['calibrated']['ece_positive']
        rr['risk_coverage']={}
        rc=[risk_coverage(y,p[r]) for r in range(len(p))]
        for k in rc[0]: rr['risk_coverage'][k]=aggregate([m[k] for m in rc])
        conf=[conformal_multilabel(val_y,valp[r],y,p[r],alpha=0.10) for r in range(len(p))]
        rr['conformal']={k:aggregate([m[k] for m in conf]) for k in ['coverage','set_size']}
        rr['conformal_per_class']={c:{'coverage':aggregate([m['coverage_per_class'][j] for m in conf]),'set_size':aggregate([m['set_size_per_class'][j] for m in conf])} for j,c in enumerate(CLASSES)}
        results[regime]=rr
        print(f"{regime:10s} AUROC {rr['auroc']['mean']:.4f}±{rr['auroc']['std']:.4f} F1 {rr['macro_f1']['mean']:.4f} ECE {rr['ece_positive']['mean']:.4f}->{rr['ece_after_temperature']['mean']:.4f} conf_cov {rr['conformal']['coverage']['mean']:.3f} size {rr['conformal']['set_size']['mean']:.2f}",flush=True)
    np.savez_compressed(run/f'{args.split}_predictions.npz',**prob_store)
    (run/f'{args.split}_eval.json').write_text(json.dumps({'tag':cfg['tag'],'split':args.split,'model_parameters':count_parameters(model),'mask_seed':mask_seed,'results':results},indent=2),encoding='utf-8')

if __name__=='__main__': main()
