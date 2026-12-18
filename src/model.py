"""A compact, lead-availability-aware 1-D ResNet for multi-label ECG diagnosis."""
from __future__ import annotations
import torch
from torch import nn


class BasicBlock1d(nn.Module):
    def __init__(self, in_ch: int, out_ch: int, stride: int = 1):
        super().__init__()
        self.conv1 = nn.Conv1d(in_ch, out_ch, 3, stride=stride, padding=1, bias=False)
        self.bn1 = nn.BatchNorm1d(out_ch)
        self.conv2 = nn.Conv1d(out_ch, out_ch, 3, stride=1, padding=1, bias=False)
        self.bn2 = nn.BatchNorm1d(out_ch)
        self.relu = nn.ReLU(inplace=True)
        self.down = None
        if stride != 1 or in_ch != out_ch:
            self.down = nn.Sequential(nn.Conv1d(in_ch, out_ch, 1, stride=stride, bias=False),
                                      nn.BatchNorm1d(out_ch))

    def forward(self, x):
        identity = x if self.down is None else self.down(x)
        z = self.relu(self.bn1(self.conv1(x)))
        z = self.bn2(self.conv2(z))
        return self.relu(z + identity)


class LeadAwareECGNet(nn.Module):
    """Input: 12 standardized leads and a 12-d binary availability indicator."""
    def __init__(self, n_classes: int = 5, widths=(32, 64, 128, 256), dropout: float = 0.25):
        super().__init__()
        # 12 signal channels + 12 observation-indicator channels
        self.stem = nn.Sequential(
            nn.Conv1d(24, widths[0], 7, stride=2, padding=3, bias=False),
            nn.BatchNorm1d(widths[0]), nn.ReLU(inplace=True),
            nn.MaxPool1d(3, stride=2, padding=1),
        )
        blocks = []
        in_ch = widths[0]
        for k, out_ch in enumerate(widths):
            blocks.append(BasicBlock1d(in_ch, out_ch, stride=1 if k == 0 else 2))
            in_ch = out_ch
        self.encoder = nn.Sequential(*blocks)
        self.head = nn.Sequential(nn.Dropout(dropout), nn.Linear(in_ch * 2, n_classes))

    def forward(self, x: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
        # x: [B,12,T] in mV standardized with training statistics; mask: [B,12]
        m = mask.to(dtype=x.dtype)
        x = x * m.unsqueeze(-1)
        indicator = m.unsqueeze(-1).expand(-1, -1, x.shape[-1])
        z = self.encoder(self.stem(torch.cat([x, indicator], dim=1)))
        z = torch.cat([z.mean(dim=-1), z.amax(dim=-1)], dim=1)
        return self.head(z)


def count_parameters(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


if __name__ == '__main__':
    model = LeadAwareECGNet()
    x = torch.randn(2, 12, 1000); m = torch.ones(2, 12)
    print(model(x, m).shape, count_parameters(model))
