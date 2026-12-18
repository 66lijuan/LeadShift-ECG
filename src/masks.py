"""Lead-availability masks for LeadShift-ECG.

A mask is a float tensor of shape [..., 12] with 1=lead observed and 0=missing.
Training masks are sampled; evaluation masks are generated deterministically from
explicit seeds so every model sees exactly the same missing-lead realizations.
"""
from __future__ import annotations
import torch

LEADS = ['I', 'II', 'III', 'aVR', 'aVL', 'aVF', 'V1', 'V2', 'V3', 'V4', 'V5', 'V6']
CHEST = list(range(6, 12))
LIMB = list(range(0, 6))
REDUCED3 = [0, 1, 7]
EVAL_REGIMES = ['full', 'random25', 'random50', 'no_limb', 'no_chest', 'reduced3', 'single_II']


def all_mask(n: int, device=None) -> torch.Tensor:
    return torch.ones(n, 12, device=device)


def make_eval_masks(regime: str, n: int, seed: int = 20260101, repeats: int = 5) -> list[torch.Tensor]:
    """Return a list of R binary masks, each [n,12], for an evaluation regime."""
    g = torch.Generator().manual_seed(seed)
    if regime == 'full':
        return [all_mask(n)]
    if regime in ('random25', 'random50'):
        p = 0.25 if regime == 'random25' else 0.50
        out = []
        for _ in range(repeats):
            m = (torch.rand((n, 12), generator=g) >= p).float()
            empty = m.sum(1) == 0
            if empty.any():
                j = torch.randint(0, 12, (int(empty.sum()),), generator=g)
                m[empty, j] = 1.0
            out.append(m)
        return out
    if regime == 'no_limb':
        m = torch.zeros(n, 12); m[:, CHEST] = 1; return [m]
    if regime == 'no_chest':
        m = torch.zeros(n, 12); m[:, LIMB] = 1; return [m]
    if regime == 'reduced3':
        m = torch.zeros(n, 12); m[:, REDUCED3] = 1; return [m]
    if regime == 'single_II':
        m = torch.zeros(n, 12); m[:, 1] = 1; return [m]
    if regime == 'leave_one_out':
        out = []
        for j in range(12):
            m = torch.ones(n, 12); m[:, j] = 0; out.append(m)
        return out
    if regime.startswith('single_'):
        j = LEADS.index(regime.split('_', 1)[1])
        m = torch.zeros(n, 12); m[:, j] = 1; return [m]
    raise KeyError(regime)


def sample_train_masks(n: int, generator: torch.Generator, mode: str = 'structured') -> torch.Tensor:
    """Random lead availability for one training batch.

    `iid`: 25% clean + independent Bernoulli dropping with p~U[0.05,0.50].
    `structured`: 25% clean, 35% iid, 15% chest-only, 15% limb-only, 10% single-lead.
    At least one lead is always observed.
    """
    u = torch.rand(n, generator=generator)
    out = torch.ones(n, 12)
    if mode == 'iid':
        rand_idx = torch.where(u >= 0.25)[0]
        for i in rand_idx.tolist():
            p = 0.05 + 0.45 * float(torch.rand(1, generator=generator))
            m = (torch.rand(12, generator=generator) >= p).float()
            if m.sum() == 0:
                m[int(torch.randint(0, 12, (1,), generator=generator))] = 1.0
            out[i] = m
        return out
    if mode != 'structured':
        raise KeyError(mode)
    for i, v in enumerate(u.tolist()):
        if v < 0.25:
            continue
        if v < 0.60:
            p = 0.05 + 0.45 * float(torch.rand(1, generator=generator))
            m = (torch.rand(12, generator=generator) >= p).float()
            if m.sum() == 0:
                m[int(torch.randint(0, 12, (1,), generator=generator))] = 1.0
            out[i] = m
        elif v < 0.75:
            m = torch.zeros(12); m[CHEST] = 1.0; out[i] = m
        elif v < 0.90:
            m = torch.zeros(12); m[LIMB] = 1.0; out[i] = m
        else:
            m = torch.zeros(12)
            m[int(torch.randint(0, 12, (1,), generator=generator))] = 1.0
            out[i] = m
    return out
