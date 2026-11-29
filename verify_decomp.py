"""verify_decomp.py -- перевірка тотожності (2.9): AUC = (1+q+ - q-)/2 + q+ q- (a - 1/2) на даних сценарію A."""
import numpy as np, pandas as pd, sys
from sklearn.metrics import roc_auc_score
from graphs import generate
import evaluate as E, predictors as P

def settings():
    for m, kw in [("ER", {}), ("WS", dict(p=0.1)), ("BA", {}), ("SBM", dict(ratio=20.0))]:
        yield "S1", m, "-", 0, kw
    for p in [0.0, 0.01, 0.03, 0.1, 0.3, 1.0]:
        yield "S2", "WS", "p", p, dict(p=p)
    for r in [1, 3, 10, 30, 100, 300]:
        yield "S2", "SBM", "ratio", r, dict(ratio=float(r))

rows = []
for ser, model, pn, pv, kw in settings():
    for r in range(20):
        A = generate(model, 2000, 10000 + r, **kw)
        rng = np.random.default_rng(20000 + r)
        H, pos = E.split(A, rng); k0 = len(pos)
        neg = E.random_negatives(A, k0, rng)
        y = np.r_[np.ones(k0), np.zeros(k0)]
        pairs = np.vstack([pos, neg])
        for name in ["CN", "JC", "AA", "RA"]:
            s = P.score(name, H, pairs)
            sp_, sn_ = s[:k0], s[k0:]
            qp, qn = (sp_ > 0).mean(), (sn_ > 0).mean()
            a = np.nan
            if (sp_ > 0).any() and (sn_ > 0).any():
                pp, nn = sp_[sp_ > 0][:, None], sn_[sn_ > 0][None, :]
                a = ((pp > nn).mean() + 0.5 * (pp == nn).mean())
            auc = roc_auc_score(y, s)
            pred = 0.5 * (1 + qp - qn) + (qp * qn * (a - 0.5) if not np.isnan(a) else 0.0)
            rows.append(dict(series=ser, group=model, param=pv, repeat=r, algorithm=name,
                             q_pos=qp, q_neg=qn, a=a, auc=auc, auc_formula=pred, abs_err=abs(auc - pred)))
    print(ser, model, pn, pv, flush=True)
    pd.DataFrame(rows).to_csv("decomp_check.csv", index=False)
