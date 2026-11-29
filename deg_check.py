"""deg_check.py -- середній ступінь кінців пар у H (S1): позитиви/негативи сценаріїв A і B."""
import numpy as np, pandas as pd
from graphs import generate
import evaluate as E, predictors as P
rows = []
for m, kw in [("ER", {}), ("WS", dict(p=0.1)), ("BA", {}), ("SBM", dict(ratio=20.0))]:
    for r in range(20):
        A = generate(m, 2000, 10000 + r, **kw)
        rng = np.random.default_rng(20000 + r)
        H, pos = E.split(A, rng); k0 = len(pos)
        negA = E.random_negatives(A, k0, rng)
        deg = np.diff(H.indptr).astype(float)
        cnp = P.score("CN", H, pos); posB = pos[cnp > 0]
        negB = E.twohop_negatives(H, A, len(posB), rng)
        nB = min(len(posB), len(negB)); posB, negB = posB[:nB], negB[:nB]
        f = lambda pr: float(np.mean((deg[pr[:, 0]] + deg[pr[:, 1]]) / 2))
        g = lambda pr: float(np.mean(deg[pr[:, 0]] * deg[pr[:, 1]]))
        Ga = np.diff(A.indptr).astype(float)
        rows.append(dict(group=m, repeat=r, kG_pos=float(np.mean((Ga[pos[:,0]]+Ga[pos[:,1]])/2)),
                         kH_posA=f(pos), kH_negA=f(negA), kH_posB=f(posB), kH_negB=f(negB),
                         pa_posA=g(pos), pa_negA=g(negA), pa_posB=g(posB), pa_negB=g(negB), nB=nB))
    print(m, flush=True)
pd.DataFrame(rows).to_csv("deg_check.csv", index=False)
