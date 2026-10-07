# 역할: 2.7절 단계 0~②: 합성 기본 신경망, 관측 가시성, 실패학습(LfF) 신경망
"""EXP-015 stage A: three source networks and the GCE teacher, re-coded in torch.

Re-implements the equations of the pinned LfF sources (configs/paper_sources.json)
without downloading them: generalized cross-entropy (q=.7) for the biased
teacher, per-sample loss EMAs (alpha=.7, float32 state), class-wise max-loss
normalization and the ratio w = l_b / (l_b + l_d + 1e-8) for SYN-OLFF; plain CE
for SYN-OCE; CE with zero mass on unchanged positive prefixes for SYN-OVCE.

Each network is 15->16 tanh->2 logits in float64. Initialization follows the
published LfF MLP constructor: the generator is seeded, the original image
layers (2352-100-100-100-2) are created and then replaced by the 15-16-2 layers,
so the replacement layers receive the same initial draws as the G4 run.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.nn import functional as F

from kamp.synthetic_nn_train.common import FIT, NS, PROTOCOL, SEEDS, SOURCE_MODES, PrefixNet, matched_b, normal_matrix, prefix_features

EPOCHS = PROTOCOL["source_training_epochs"]
LR = PROTOCOL["source_training_lr"]
DECAY = PROTOCOL["source_training_weight_decay_all_coefficients"]
GCE_Q, EMA_ALPHA, BATCH = 0.7, 0.7, 64
HISTORY_EPOCHS = (0, 29, 59, 119)


class SourceNet(nn.Module):
    def __init__(self, seed: int):
        super().__init__()
        torch.manual_seed(seed)
        for fan_in, fan_out in ((3 * 28 * 28, 100), (100, 100), (100, 100), (100, 2)):
            nn.Linear(fan_in, fan_out)  # published constructor's layers; replaced below
        self.feature = nn.Sequential(nn.Linear(15, 16, dtype=torch.float64), nn.Tanh())
        self.classifier = nn.Linear(16, 2, dtype=torch.float64)

    def forward(self, x):
        return self.classifier(self.feature(x.view(x.size(0), -1)))

    def inference(self, mu, sd) -> PrefixNet:
        """Two-logit softmax equals a sigmoid of the logit difference."""
        w = self.classifier.weight.detach().numpy()
        b = self.classifier.bias.detach().numpy()
        return PrefixNet(self.feature[0].weight.detach().numpy().T.copy(), self.feature[0].bias.detach().numpy().copy(),
                         w[1] - w[0], b[1] - b[0], mu, sd)


def gce_loss(logits, targets, q=GCE_Q):
    p = F.softmax(logits, dim=1)
    if np.isnan(p.mean().item()):
        raise FloatingPointError("GCE probability is NaN")
    yg = torch.gather(p, 1, torch.unsqueeze(targets, 1))
    weight = (yg.squeeze().detach() ** q) * q
    return F.cross_entropy(logits, targets, reduction="none") * weight


class LossEMA:
    """Per-sample exponential moving average of a loss (float32 state, as published)."""

    def __init__(self, labels, alpha=EMA_ALPHA):
        self.labels, self.alpha = labels, alpha
        self.value = torch.zeros(labels.size(0))
        self.seen = torch.zeros(labels.size(0))

    def update(self, loss, index):
        self.value[index] = self.alpha * self.value[index] + (1 - self.alpha * self.seen[index]) * loss
        self.seen[index] = 1

    def class_max(self, c):
        return self.value[np.where(self.labels == c)[0]].max()


def debias_weights(ema_b, ema_d, loss_b, loss_d, index, labels):
    ema_b.update(loss_b, index)
    ema_d.update(loss_d, index)
    lb = ema_b.value[index].clone().detach()
    ld = ema_d.value[index].clone().detach()
    if np.isnan(lb.mean().item()) or np.isnan(ld.mean().item()):
        raise FloatingPointError("loss EMA is NaN")
    for c in range(2):
        rows = np.where(labels.cpu() == c)[0]
        lb[rows] /= ema_b.class_max(c)
        ld[rows] /= ema_d.class_max(c)
    weight = lb / (lb + ld + 1e-8)
    if np.isnan(weight.mean().item()):
        raise FloatingPointError("debias weight is NaN")
    return weight


def train_source_models(frames, meta, values, fit=FIT, seeds=SEEDS, epochs=EPOCHS):
    """Fit teacher + three learners per seed and prefix on identical balanced batches."""
    torch.set_num_threads(1)
    keep = meta.card_id.isin(["SC-P01", "SC-P02"]).to_numpy()
    pm, pv = meta.loc[keep], values[keep]
    models, history = {("B-MATCHED", 0): matched_b(frames, fit)}, []
    for n in NS:
        X0 = normal_matrix(frames[n], fit)
        X1 = prefix_features(pv, n)
        visible = pm[f"visible_n{n}"].to_numpy(bool)
        mu, sd = X0.mean(0), np.maximum(X0.std(0, ddof=1), 1e-8)
        data = torch.from_numpy(np.concatenate([(X0 - mu) / sd, (X1 - mu) / sd]))
        labels = torch.cat([torch.zeros(len(X0), dtype=torch.long), torch.ones(len(X1), dtype=torch.long)])
        for seed in seeds:
            teacher = SourceNet(seed + 10000)
            learners = {mode: SourceNet(seed) for mode in SOURCE_MODES}
            nets = {"teacher": teacher, **learners}
            optim = {k: torch.optim.Adam(m.parameters(), lr=LR, weight_decay=DECAY) for k, m in nets.items()}
            ce = nn.CrossEntropyLoss(reduction="none")
            ema_b, ema_d = LossEMA(labels), LossEMA(labels)
            rng = np.random.default_rng(seed + 100)
            batches = int(np.ceil(len(X1) / BATCH))
            for epoch in range(epochs):
                mass = np.zeros(2)
                for _ in range(batches):
                    i0 = rng.integers(0, len(X0), BATCH)
                    i1 = rng.integers(0, len(X1), BATCH)
                    index = torch.from_numpy(np.r_[i0, len(X0) + i1])
                    X, y = data[index], labels[index]
                    zb, zd = teacher(X), learners["SYN-OLFF"](X)
                    lb = ce(zb, y).detach().cpu().to(ema_b.value.dtype)
                    ld = ce(zd, y).detach().cpu().to(ema_d.value.dtype)
                    weight = debias_weights(ema_b, ema_d, lb, ld, index, y).double()
                    mass += [float(weight[:BATCH].sum()), float(weight[BATCH:].sum())]
                    losses = {"teacher": gce_loss(zb, y).mean(), "SYN-OLFF": (ce(zd, y) * weight).mean()}
                    losses["SYN-OCE"] = ce(learners["SYN-OCE"](X), y).mean()
                    mask = torch.from_numpy(np.r_[np.ones(BATCH), visible[i1].astype(float)])
                    losses["SYN-OVCE"] = (ce(learners["SYN-OVCE"](X), y) * mask).mean()
                    for name, loss in losses.items():
                        optim[name].zero_grad()
                        loss.backward()
                        optim[name].step()
                if epoch in HISTORY_EPOCHS or epoch == epochs - 1:
                    with torch.no_grad():
                        for name, m in nets.items():
                            p = m(data).softmax(1)[:, 1].numpy()
                            history.append(dict(detector=name, seed=seed, prefix=n, epoch=epoch + 1,
                                                normal_mean_probability=float(p[:len(X0)].mean()),
                                                positive_mean_probability=float(p[len(X0):].mean()),
                                                olff_negative_weight_mass=float(mass[0]),
                                                olff_positive_weight_mass=float(mass[1])))
                    print(f"g4r source fit seed={seed} n={n} epoch={epoch + 1}", flush=True)
            teacher_net = teacher.inference(mu, sd)
            for mode, m in learners.items():
                net = m.inference(mu, sd)
                with torch.no_grad():
                    expected = m(data).softmax(1)[:, 1].numpy()
                if not np.allclose(net.score(np.concatenate([X0, X1])), expected, rtol=1e-10, atol=1e-12):
                    raise AssertionError("torch-to-NumPy inference bridge differs")
                models[(mode, seed)] = models.get((mode, seed), {})
                models[(mode, seed)][n] = net
                if mode == "SYN-OLFF":
                    models[("TEACHER", seed)] = models.get(("TEACHER", seed), {})
                    models[("TEACHER", seed)][n] = teacher_net
    return models, pd.DataFrame(history)
