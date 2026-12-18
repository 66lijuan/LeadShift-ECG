"""Metric, calibration and conformal utilities. All functions operate on NumPy arrays."""
from __future__ import annotations
import math
import numpy as np


def binary_auc(y_true, score):
    """Exact rank-based AUROC with average ranks for ties (no sklearn dependency)."""
    y_true = np.asarray(y_true); score = np.asarray(score, dtype=float)
    order = np.argsort(score, kind='mergesort')
    s = score[order]; ranks = np.empty(len(s), dtype=float)
    a = 0
    while a < len(s):
        b = a + 1
        while b < len(s) and s[b] == s[a]:
            b += 1
        ranks[order[a:b]] = 0.5 * (a + 1 + b)  # average of 1-based ranks a+1..b
        a = b
    n1 = float((y_true == 1).sum()); n0 = float(len(y_true) - n1)
    if n1 == 0 or n0 == 0:
        return float('nan')
    return float((ranks[y_true == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def class_auroc(y, p):
    out = []
    for j in range(y.shape[1]):
        if len(np.unique(y[:, j])) < 2:
            out.append(float('nan'))
        else:
            out.append(binary_auc(y[:, j], p[:, j]))
    return out


def binary_ap(y_true, score):
    """Step-wise average precision, equivalent to sklearn for distinct scores."""
    y_true = np.asarray(y_true); score = np.asarray(score)
    order = np.argsort(-score, kind='mergesort')
    ys = y_true[order]
    tp = np.cumsum(ys)
    precision = tp / np.arange(1, len(ys) + 1)
    denom = float(ys.sum())
    return float((precision * ys).sum() / denom) if denom else 0.0


def f1_from_binary(y_true, y_pred):
    y_true = np.asarray(y_true).astype(bool); y_pred = np.asarray(y_pred).astype(bool)
    tp = float((y_true & y_pred).sum())
    fp = float((~y_true & y_pred).sum()); fn = float((y_true & ~y_pred).sum())
    return (2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else 0.0


def point_metrics(y, p, threshold: float = 0.5) -> dict:
    y = np.asarray(y); p = np.asarray(p)
    au = class_auroc(y, p)
    ap = [binary_ap(y[:, j], p[:, j]) for j in range(y.shape[1])]
    pred = (p >= threshold).astype(np.float32)
    f1s = [f1_from_binary(y[:, j], pred[:, j]) for j in range(y.shape[1])]
    return {
        'auroc': float(np.nanmean(au)), 'auroc_per_class': au,
        'auprc': float(np.nanmean(ap)), 'auprc_per_class': ap,
        'macro_f1': float(np.mean(f1s)),
        'micro_f1': f1_from_binary(y.ravel(), pred.ravel()),
        'brier': float(np.mean((p - y) ** 2)),
        'ece_positive': float(ece_per_class(y, p)),
    }


def ece_per_class(y, p, n_bins: int = 10) -> float:
    vals = []
    for j in range(y.shape[1]):
        conf = p[:, j]; target = y[:, j]
        bins = np.linspace(0, 1, n_bins + 1)
        e = 0.0
        for a, b in zip(bins[:-1], bins[1:]):
            m = (conf > a) & (conf <= b)
            if m.sum():
                e += m.mean() * abs(float(target[m].mean()) - float(conf[m].mean()))
        vals.append(e)
    return float(np.mean(vals))


def binary_entropy(p):
    p = np.clip(p, 1e-7, 1 - 1e-7)
    return -(p * np.log(p) + (1 - p) * np.log(1 - p)) / np.log(2)


def risk_coverage(y, p, coverages=(0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0)):
    # Expected Hamming error among retained recordings (threshold 0.5), ranked by mean entropy.
    unc = binary_entropy(p).mean(axis=1)
    order = np.argsort(unc, kind='stable')
    n = len(y)
    out = {}
    for c in coverages:
        k = max(1, int(round(c * n)))
        idx = order[:k]
        pred = (p[idx] >= 0.5).astype(np.float32)
        out[str(c)] = float(np.abs(pred - y[idx]).mean())
    return out


def conformal_multilabel(y_cal, p_cal, y_test, p_test, alpha: float = 0.10):
    """Split conformal for each binary label in a multi-label problem.

    Nonconformity for candidate label a is 1-p(a) (if a=1) or p(a) (if a=0).
    Include a candidate when its nonconformity <= the finite-sample quantile of
    the true-label nonconformity scores on the calibration set.
    """
    n, k = y_cal.shape
    qs = []
    for j in range(k):
        s = np.where(y_cal[:, j] == 1, 1 - p_cal[:, j], p_cal[:, j])
        n_q = min(n, int(math.ceil((n + 1) * (1 - alpha))))
        q = float(np.sort(s)[n_q - 1])
        qs.append(q)
    qs = np.asarray(qs)
    include1 = (1 - p_test) <= qs[None, :]
    include0 = p_test <= qs[None, :]
    covered = np.where(y_test == 1, include1, include0)
    sizes = include1.astype(int) + include0.astype(int)
    return {
        'coverage': float(covered.mean()),
        'coverage_per_class': covered.mean(axis=0).astype(float).tolist(),
        'set_size': float(sizes.mean()),
        'set_size_per_class': sizes.mean(axis=0).astype(float).tolist(),
        'q': qs.tolist(),
    }
