"""Small NumPy networks for explicitly named paper-equation adaptations.

No Torch/TCN, CAPMix or IMPACT implementation-parity claim. All weights used for
reweighting are detached arrays. No provenance/visibility enters prediction.
"""
from __future__ import annotations

import numpy as np
from scipy.special import expit


def bce_logits(logits, target):
    return np.logaddexp(0., logits) - target * logits


class PrefixMLP:
    def __init__(self, dimensions=15, hidden=16, seed=0, lr=.003, decay=.0001):
        rng = np.random.default_rng(seed)
        self.params = [rng.normal(0, np.sqrt(2/(dimensions+hidden)), (dimensions,hidden)),
                       np.zeros(hidden), rng.normal(0, 1/np.sqrt(hidden), hidden),
                       np.array(0.)]
        self.m = [np.zeros_like(p) for p in self.params]
        self.v = [np.zeros_like(p) for p in self.params]
        self.steps = 0
        self.lr, self.decay = lr, decay

    def forward(self, X):
        h = np.tanh(X @ self.params[0] + self.params[1])
        return h @ self.params[2] + self.params[3], h

    def logits(self, X):
        return self.forward(X)[0]

    def probability(self, X):
        return expit(self.logits(X))

    def gradients(self, X, dz):
        _, h = self.forward(X)
        dh = dz[:,None] * self.params[2] * (1-h*h)
        return [X.T @ dh, dh.sum(0), h.T @ dz, dz.sum()]

    def update(self, X, dz):
        grads = self.gradients(X, dz)
        grads[0] += self.decay*self.params[0]
        grads[2] += self.decay*self.params[2]
        self.steps += 1
        for j,g in enumerate(grads):
            self.m[j] = .9*self.m[j]+.1*g
            self.v[j] = .999*self.v[j]+.001*g*g
            self.params[j] -= self.lr*(self.m[j]/(1-.9**self.steps))/(np.sqrt(self.v[j]/(1-.999**self.steps))+1e-8)

    def state(self):
        return [p.tolist() for p in self.params]


def train_prefix(Xnormal, Xpositive, visible, seed, mode, epochs=120):
    """Identical balanced sampling and architecture for all modes within a seed."""
    mu, sd = Xnormal.mean(0), Xnormal.std(0,ddof=1)
    sd = np.maximum(sd,1e-8)
    Z0, Z1 = (Xnormal-mu)/sd, (Xpositive-mu)/sd
    radius = np.quantile(np.linalg.norm(Z0,axis=1),.95)
    soft_positive = np.where(np.linalg.norm(Z1,axis=1)<=radius,.5,1.)
    model = PrefixMLP(seed=seed)
    bias = PrefixMLP(seed=seed+10000) if mode in {"SYN-LFF","SYN-VLFF"} else None
    rng = np.random.default_rng(seed+100)
    history = []
    batches = int(np.ceil(len(Z1)/64))
    for epoch in range(epochs):
        masses = np.zeros(2)
        for _ in range(batches):
            i0 = rng.integers(0,len(Z0),64)
            i1 = rng.integers(0,len(Z1),64)
            X = np.concatenate([Z0[i0],Z1[i1]])
            y = np.r_[np.zeros(64),np.ones(64)]
            target = np.r_[np.zeros(64),soft_positive[i1]] if mode=="SYN-LR" else y
            z = model.logits(X)
            weights = np.ones(128)
            if bias is not None:
                zb = bias.logits(X)
                lb, ld = bce_logits(zb,y), bce_logits(z,y)
                weights = lb/(lb+ld+1e-8)
                py = np.where(y==1, expit(zb),expit(-zb))
                bias.update(X,py**.7*(expit(zb)-y)/128)
                if mode=="SYN-VLFF":
                    weights = np.maximum(weights,.25)
            if mode in {"SYN-VCE","SYN-VLFF"}:
                weights[64:] *= visible[i1]
            masses += [weights[:64].sum(),weights[64:].sum()]
            model.update(X, weights*(expit(z)-target)/128)
        if epoch in {0,29,59,119} or epoch==epochs-1:
            row = {"epoch":epoch+1,"negative_weight_mass":float(masses[0]),
                   "positive_weight_mass":float(masses[1]),
                   "normal_mean_probability":float(model.probability(Z0).mean()),
                   "positive_mean_probability":float(model.probability(Z1).mean()),
                   "absent_mean_probability":float(model.probability(Z1[~visible]).mean()) if (~visible).any() else None,
                   "visible_mean_probability":float(model.probability(Z1[visible]).mean()) if visible.any() else None}
            if bias is not None:
                row.update(bias_normal_mean=float(bias.probability(Z0).mean()),
                           bias_absent_mean=float(bias.probability(Z1[~visible]).mean()) if (~visible).any() else None,
                           bias_visible_mean=float(bias.probability(Z1[visible]).mean()))
            history.append(row)
    return {"model":model,"bias":bias,"mu":mu,"sd":sd,"history":history,"radius":float(radius)}


def predict(fit, X):
    return fit["model"].probability((X-fit["mu"])/fit["sd"])
