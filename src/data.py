"""Dataset access and tensor preparation shared by training and evaluation."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / 'data' / 'processed'
CLASSES = ['NORM', 'MI', 'STTC', 'CD', 'HYP']


def load_splits(device: str = 'cuda', norm: str = 'trainlead', parts=('train', 'val', 'test')):
    signals = np.load(PROC / 'signals.npy', mmap_mode='r')
    labels = np.load(PROC / 'labels.npy')
    split = np.load(PROC / 'split.npy')
    stats = np.load(PROC / 'lead_stats.npz')
    mean = torch.tensor(stats['mean'], device=device).view(1, 12, 1)
    std = torch.tensor(stats['std'], device=device).view(1, 12, 1)
    out = {}
    for name, k in [('train', 0), ('val', 1), ('test', 2)]:
        if name not in parts:
            continue
        idx = np.flatnonzero(split == k)
        arr = np.array(signals[idx], dtype=np.float32)
        x = torch.from_numpy(arr).to(device)
        if norm == 'trainlead':
            x = (x - mean) / std
        elif norm == 'perrecord':
            x = (x - x.mean(dim=-1, keepdim=True)) / x.std(dim=-1, keepdim=True).clamp_min(1e-4)
        elif norm == 'none':
            pass
        else:
            raise KeyError(norm)
        out['x_' + name] = x
        out['y_' + name] = torch.from_numpy(labels[idx].astype(np.float32)).to(device)
        out['idx_' + name] = idx
    out['ids_'] = np.load(PROC / 'ecg_ids.npy')
    out['mean'] = mean
    out['std'] = std
    return out
