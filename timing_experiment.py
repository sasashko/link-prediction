"""
timing_experiment.py -- вимірювання часу алгоритмів у «тихому» режимі (без паралельних завдань).
Для кожної моделі та розміру n (20 повторів, ті самі seed-и, що й в S3) міряємо час обчислення
балів для пар сценарію A (2*K0 пар) двома реалізаціями:
  sparse   -- наша векторизована реалізація на розріджених матрицях (predictors.py);
  networkx -- готові функції NetworkX (common_neighbors, jaccard_coefficient, adamic_adar_index, ...).
Результат: timing.csv (час усього набору пар і мікросекунди на пару).
"""
import time, numpy as np, pandas as pd, networkx as nx
from graphs import generate
from evaluate import split, random_negatives
import predictors as P

SIZES = [500, 1000, 2000, 4000, 8000, 16000]
MODELS = {"ER": {}, "WS": dict(p=0.1), "BA": {}, "SBM": dict(ratio=20.0)}
REPS = 20
NX = {"CN": lambda G, pl: [len(list(nx.common_neighbors(G, u, v))) for u, v in pl],
      "JC": lambda G, pl: list(nx.jaccard_coefficient(G, pl)),
      "AA": lambda G, pl: list(nx.adamic_adar_index(G, pl)),
      "RA": lambda G, pl: list(nx.resource_allocation_index(G, pl)),
      "PA": lambda G, pl: list(nx.preferential_attachment(G, pl))}
rows = []
for n in SIZES:
    for model, kw in MODELS.items():
        for r in range(REPS):
            A = generate(model, n, 10000 + r, **kw)
            rng = np.random.default_rng(20000 + r)
            H, pos = split(A, rng)
            pairs = np.vstack([pos, random_negatives(A, len(pos), rng)])
            pl = [(int(u), int(v)) for u, v in pairs]
            G = nx.from_scipy_sparse_array(H)
            for name in P.ALGOS:
                P.score(name, H, pairs[:50])                       # «прогрів»
                t = time.perf_counter(); P.score(name, H, pairs); ts = time.perf_counter() - t
                t = time.perf_counter(); NX[name](G, pl); tn = time.perf_counter() - t
                for impl, tt in (("sparse", ts), ("networkx", tn)):
                    rows.append(dict(implementation=impl, algorithm=name, model=model, n=n, repeat=r,
                                     n_pairs=len(pairs), time_s=tt, us_per_pair=1e6 * tt / len(pairs)))
        print("n =", n, "готово", flush=True)
        pd.DataFrame(rows).to_csv("timing.csv", index=False)
