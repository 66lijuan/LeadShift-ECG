"""Train one LeadShift-ECG model. Test data are never loaded in this script."""
from __future__ import annotations
import argparse, copy, json, os, random, sys, time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.data import load_splits, CLASSES
from src.masks import all_mask, make_eval_masks, sample_train_masks
from src.metrics import class_auroc, point_metrics
from src.model import LeadAwareECGNet, count_parameters


def seed_everything(seed: int):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


@torch.no_grad()
def predict_prob(model, x, masks, device, batch_size=256):
    model.eval()
    out = []
    for mask in masks:
        m = mask.to(device)
        preds = []
        for a in range(0, x.shape[0], batch_size):
            logits = model(x[a:a+batch_size], m[a:a+batch_size])
            preds.append(torch.sigmoid(logits).cpu().numpy())
        out.append(np.concatenate(preds, axis=0))
    return np.stack(out, axis=0)


def validation_views(n):
    # A fixed, pre-specified validation mix used only for checkpoint selection.
    return [
        ('full', make_eval_masks('full', n)),
        ('random25', make_eval_masks('random25', n, seed=901, repeats=1)),
        ('no_limb', make_eval_masks('no_limb', n)),
        ('no_chest', make_eval_masks('no_chest', n)),
    ]


def val_summary(model, x, y, device):
    per = {}
    for name, masks in validation_views(len(y)):
        p = predict_prob(model, x, masks, device)[0]
        per[name] = float(np.nanmean(class_auroc(y.cpu().numpy(), p)))
    per['mean4'] = float(np.mean(list(per.values())))
    return per


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--method', choices=['erm','leaddrop','leadshift'], required=True)
    ap.add_argument('--mask-mode', choices=['iid','structured'], default='structured')
    ap.add_argument('--consistency-weight', type=float, default=0.2)
    ap.add_argument('--seed', type=int, default=42)
    ap.add_argument('--epochs', type=int, default=22)
    ap.add_argument('--batch-size', type=int, default=128)
    ap.add_argument('--lr', type=float, default=1e-3)
    ap.add_argument('--weight-decay', type=float, default=1e-4)
    ap.add_argument('--dropout', type=float, default=0.25)
    ap.add_argument('--tag', type=str, required=True)
    ap.add_argument('--device', type=str, default='cuda')
    ap.add_argument('--max-steps', type=int, default=0, help='pilot debugging only')
    args = ap.parse_args()
    out = ROOT/'results'/'runs'/args.tag; out.mkdir(parents=True, exist_ok=True)
    if (out/'model_best.pt').exists() and not args.max_steps:
        raise SystemExit(f'refusing to overwrite finished run {out}')
    seed_everything(args.seed)
    device = args.device
    assert torch.cuda.is_available(), 'CUDA is required for the reported experiments'
    print('cuda', torch.cuda.get_device_name(0), flush=True)
    # The test partition is deliberately not loaded during training/selection.
    d = load_splits(device, norm='trainlead', parts=('train', 'val'))
    x_tr,y_tr=d['x_train'],d['y_train']; x_va,y_va=d['x_val'],d['y_val']
    n=len(y_tr); y_va_np=y_va.cpu().numpy()
    model=LeadAwareECGNet(dropout=args.dropout).to(device)
    opt=torch.optim.AdamW(model.parameters(),lr=args.lr,weight_decay=args.weight_decay)
    sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=args.epochs,eta_min=1e-5)
    g=torch.Generator(device='cpu').manual_seed(args.seed+100003)
    steps_per_epoch=(n+args.batch_size-1)//args.batch_size
    if args.max_steps: steps_per_epoch=min(steps_per_epoch,args.max_steps)
    config=vars(args).copy(); config.update({'n_train':int(n),'n_val':int(len(y_va)),'parameters':count_parameters(model),'classes':CLASSES,'device_name':torch.cuda.get_device_name(0),'torch':torch.__version__})
    (out/'config.json').write_text(json.dumps(config,indent=2),encoding='utf-8')
    hist=[]; best=(-1.0,0,None); t0=time.time()
    for epoch in range(1,args.epochs+1):
        model.train(); tot=0.0; nb=0; te=time.time()
        for _ in range(steps_per_epoch):
            idx=torch.randint(0,n,(args.batch_size,),generator=g).to(device)
            xb=x_tr[idx]; yb=y_tr[idx]; b=len(idx)
            if args.method=='erm':
                logits=model(xb,all_mask(b,device)); loss=F.binary_cross_entropy_with_logits(logits,yb)
            else:
                m=sample_train_masks(b,g,args.mask_mode).to(device)
                logits=model(xb,m); loss=F.binary_cross_entropy_with_logits(logits,yb)
                if args.method=='leadshift':
                    logits_full=model(xb,all_mask(b,device))
                    loss_full=F.binary_cross_entropy_with_logits(logits_full,yb)
                    cons=F.mse_loss(torch.sigmoid(logits),torch.sigmoid(logits_full))
                    loss=0.5*(loss+loss_full)+args.consistency_weight*cons
            if not torch.isfinite(loss):
                raise FloatingPointError(f'non-finite loss at epoch {epoch}')
            opt.zero_grad(set_to_none=True); loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.0)
            opt.step(); tot+=float(loss.detach()); nb+=1
        sched.step()
        if epoch==1 or epoch%2==0 or epoch==args.epochs:
            vm=val_summary(model,x_va,y_va,device)
        else:
            vm=None
        row={'epoch':epoch,'train_loss':tot/max(nb,1),'lr':opt.param_groups[0]['lr'],'seconds':round(time.time()-te,1),'val':vm}
        hist.append(row)
        if vm is not None and vm['mean4']>best[0]:
            best=(vm['mean4'],epoch,copy.deepcopy({k:v.detach().cpu() for k,v in model.state_dict().items()}))
            torch.save({'state_dict':best[2],'epoch':epoch,'val_mean4':best[0],'config':config},out/'model_best.pt')
        print(f"ep {epoch:02d} loss {tot/max(nb,1):.4f} " + (f"val {vm['mean4']:.4f} full {vm['full']:.4f}" if vm else ''),flush=True)
        (out/'history.json').write_text(json.dumps(hist,indent=2),encoding='utf-8')
    if best[2] is not None:
        model.load_state_dict(best[2])
    torch.save({'state_dict':{k:v.detach().cpu() for k,v in model.state_dict().items()},'epoch':args.epochs,'config':config},out/'model_last.pt')
    # Final validation predictions for the selected checkpoint, over all regimes.
    val_masks={r:make_eval_masks(r,len(y_va),seed=20260101,repeats=5) for r in ['full','random25','random50','no_limb','no_chest','reduced3','single_II']}
    valp={r:predict_prob(model,x_va,m,device) for r,m in val_masks.items()}
    np.savez_compressed(out/'val_predictions.npz',**valp)
    valmetrics={r:point_metrics(y_va_np,p.mean(axis=0)) for r,p in valp.items()}
    cv={}
    for r,p in valp.items():
        pm=p.mean(axis=0)
        if r!='full': cv[r]=float(np.nanmean(class_auroc(y_va_np,pm)))
    summary={'tag':args.tag,'config':config,'best_epoch':best[1],'best_val_mean4':best[0],'last_epoch':args.epochs,'seconds':round(time.time()-t0,1),'val':valmetrics}
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print('DONE',args.tag,'best_epoch',best[1],'seconds',summary['seconds'],flush=True)

if __name__=='__main__': main()
