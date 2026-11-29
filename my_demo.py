import numpy as np
import scipy.sparse as sp
import predictors as P

EDGES = [(1, 2), (1, 3), (2, 3), (3, 4), (4, 5)]   
PAIRS = [(1, 4), (2, 4), (3, 5)]                   

n = max(max(e) for e in EDGES)
r = [u - 1 for u, v in EDGES] + [v - 1 for u, v in EDGES]
c = [v - 1 for u, v in EDGES] + [u - 1 for u, v in EDGES]
H = sp.csr_matrix((np.ones(len(r)), (r, c)), shape=(n, n))
pairs = np.array([(u - 1, v - 1) for u, v in PAIRS])
print("Ступені вершин:", {u + 1: int(d) for u, d in enumerate(np.diff(H.indptr))})
print("пара    " + "".join(f"{k:>8}" for k in P.ALGOS))
sc = {k: P.score(k, H, pairs) for k in P.ALGOS}
for i, p in enumerate(PAIRS):
    print(f"{str(p):8}" + "".join(f"{sc[k][i]:8.3f}" for k in P.ALGOS))
