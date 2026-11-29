"""verify.py -- звірка власних реалізацій із готовими функціями NetworkX."""
import numpy as np, networkx as nx, scipy.sparse as sp
import predictors as P
from graphs import generate

rng = np.random.default_rng(0)
for model in ["ER", "WS", "BA", "SBM"]:
    A = generate(model, 400, seed=1)
    G = nx.from_scipy_sparse_array(A)
    nodes = np.arange(400)
    pairs = []
    while len(pairs) < 600:
        u, v = rng.choice(nodes, 2, replace=False)
        if not G.has_edge(u, v): pairs.append((int(u), int(v)))
    pr = np.array(pairs)
    ref = {"CN": [len(list(nx.common_neighbors(G, u, v))) for u, v in pairs],
           "JC": [p for _, _, p in nx.jaccard_coefficient(G, pairs)],
           "AA": [p for _, _, p in nx.adamic_adar_index(G, pairs)],
           "RA": [p for _, _, p in nx.resource_allocation_index(G, pairs)],
           "PA": [p for _, _, p in nx.preferential_attachment(G, pairs)]}
    line = []
    for name in P.ALGOS:
        d = np.max(np.abs(np.array(ref[name], float) - P.score(name, A, pr)))
        line.append(f"{name}: {d:.1e}")
    print(f"{model:4} max|Δ| -> " + "  ".join(line))
