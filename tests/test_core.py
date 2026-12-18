"""Fast unit checks for masks, model shape, metrics and conformal utilities."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import torch
from src.masks import make_eval_masks, sample_train_masks, CHEST, LIMB
from src.model import LeadAwareECGNet, count_parameters
from src.metrics import point_metrics, conformal_multilabel


def test_masks_and_model():
    m_no_limb = make_eval_masks('no_limb', 3)[0]
    assert bool(m_no_limb[:, CHEST].eq(1).all()) and bool(m_no_limb[:, LIMB].eq(0).all())
    assert bool(make_eval_masks('single_II', 4)[0][:, 1].eq(1).all())
    g = torch.Generator().manual_seed(0)
    m = sample_train_masks(1000, g, 'structured')
    assert m.shape == (1000, 12) and (m.sum(1) >= 1).all()
    model = LeadAwareECGNet().eval()
    with torch.no_grad():
        z = model(torch.randn(2, 12, 1000), torch.ones(2, 12))
    assert z.shape == (2, 5) and count_parameters(model) > 100_000


def test_metrics_and_conformal():
    rng = np.random.default_rng(7)
    n, k = 400, 5
    y_cal = (rng.random((n, k)) < 0.35).astype(int)
    p_cal = np.clip(0.25 + 0.55 * y_cal + rng.normal(0, 0.15, (n, k)), 0.01, 0.99)
    y_te = (rng.random((n, k)) < 0.35).astype(int)
    p_te = np.clip(0.25 + 0.55 * y_te + rng.normal(0, 0.15, (n, k)), 0.01, 0.99)
    m = point_metrics(y_te, p_te)
    assert 0 < m['auroc'] <= 1 and 0 <= m['ece_positive'] <= 1
    c = conformal_multilabel(y_cal, p_cal, y_te, p_te, alpha=0.1)
    assert 0.8 <= c['coverage'] <= 1.0 and c['set_size'] > 0


if __name__ == '__main__':
    test_masks_and_model(); test_metrics_and_conformal(); print('all tests passed')
