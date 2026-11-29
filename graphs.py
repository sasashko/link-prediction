"""
graphs.py -- генерація мереж чотирьох моделей з однаковими n і m та обчислення їхніх характеристик.

Усі моделі повертають простий неорієнтований граф (без петель і кратних ребер) у вигляді
розрідженої матриці суміжності scipy.sparse.csr_matrix.
Для кожної моделі кількість ребер дорівнює M_TARGET = AVG_DEG * n / 2 ТОЧНО:
  ER   -- рівномірний вибір m різних пар (модель G(n, m));
  WS   -- Watts-Strogatz з k = AVG_DEG (кількість ребер n*k/2 зберігається при перепідключенні);
  BA   -- Barabasi-Albert з m_attach = AVG_DEG/2 дає n*m_attach - m_attach^2 ребер; відсутні
          (m_attach^2 = 25 ребер) додаються за тим самим правилом, пропорційно до ступеня;
  SBM  -- 4 рівні блоки; кількості ребер усередині/між блоками фіксовані (мікроканонічний
          варіант SBM), щоб загальне m збігалося точно. Параметр -- відношення p_in/p_out.
"""
import numpy as np
import scipy.sparse as sp
import networkx as nx
from scipy.sparse.csgraph import connected_components, dijkstra

AVG_DEG = 10          # середній ступінь для всіх синтетичних мереж


def m_target(n):
    return AVG_DEG * n // 2


def to_csr(rows, cols, n):
    A = sp.coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n)).tocsr()
    A = ((A + A.T) > 0).astype(float).tolil()
    A.setdiag(0)
    A = sp.csr_matrix(A)
    A.eliminate_zeros()
    return A


def _unique_pairs(n, m, rng, accept):
    """Вибирає m різних неупорядкованих пар (i<j), для яких accept(i, j) істинне."""
    got = set()
    while len(got) < m:
        need = m - len(got)
        i = rng.integers(0, n, 3 * need + 10)
        j = rng.integers(0, n, 3 * need + 10)
        ok = (i != j) & accept(i, j)
        a, b = np.minimum(i[ok], j[ok]), np.maximum(i[ok], j[ok])
        for x, y in zip(a.tolist(), b.tolist()):
            got.add((x, y))
            if len(got) == m:
                break
    arr = np.array(sorted(got))
    return arr[:, 0], arr[:, 1]


def gen_er(n, rng, m=None):
    m = m or m_target(n)
    r, c = _unique_pairs(n, m, rng, lambda i, j: np.ones(len(i), bool))
    return to_csr(r, c, n)


def gen_ws(n, rng, p=0.1, k=AVG_DEG):
    G = nx.watts_strogatz_graph(n, k, p, seed=int(rng.integers(1 << 31)))
    return sp.csr_matrix(nx.to_scipy_sparse_array(G, format="csr", dtype=float))


def gen_ba(n, rng, m=None, m_attach=AVG_DEG // 2):
    m = m or m_target(n)
    G = nx.barabasi_albert_graph(n, m_attach, seed=int(rng.integers(1 << 31)))
    A = sp.csr_matrix(nx.to_scipy_sparse_array(G, format="csr", dtype=float))
    missing = m - G.number_of_edges()
    if missing > 0:                               # додаємо ребра з імовірністю ~ ступінь
        deg = np.asarray(A.sum(1)).ravel()
        pr = deg / deg.sum()
        add = set()
        while len(add) < missing:
            u = rng.choice(n, size=2 * missing, p=pr)
            v = rng.choice(n, size=2 * missing, p=pr)
            for x, y in zip(u.tolist(), v.tolist()):
                if x != y and A[x, y] == 0:
                    add.add((min(x, y), max(x, y)))
                if len(add) == missing:
                    break
        r = np.array([a for a, _ in add]); c = np.array([b for _, b in add])
        A = A + to_csr(r, c, n)
        A.data[:] = 1.0
    return sp.csr_matrix(A)


def sbm_in_fraction(n, ratio, blocks=4):
    s = n // blocks
    p_in = blocks * s * (s - 1) / 2
    p_out = n * (n - 1) / 2 - p_in
    return ratio * p_in / (ratio * p_in + p_out)


def gen_sbm(n, rng, ratio=20.0, blocks=4, m=None):
    m = m or m_target(n)
    s = n // blocks
    f_in = sbm_in_fraction(n, ratio, blocks)
    m_in = int(round(m * f_in)); m_out = m - m_in
    blk = lambda x: x // s
    ri, ci = _unique_pairs(n, m_in, rng, lambda i, j: blk(i) == blk(j)) if m_in else (np.array([], int),) * 2
    ro, co = _unique_pairs(n, m_out, rng, lambda i, j: blk(i) != blk(j)) if m_out else (np.array([], int),) * 2
    return to_csr(np.r_[ri, ro], np.r_[ci, co], n)


def generate(model, n, seed, **kw):
    rng = np.random.default_rng(seed)
    return {"ER": gen_er, "WS": gen_ws, "BA": gen_ba, "SBM": gen_sbm}[model](n, rng, **kw)


# ----------------------------------------------------------------- характеристики
def largest_component(A):
    k, lab = connected_components(A, directed=False)
    big = np.argmax(np.bincount(lab))
    idx = np.where(lab == big)[0]
    return A[idx][:, idx].tocsr(), len(idx) / A.shape[0]


def gini(x):
    s = np.sort(x.astype(float)); n = len(s)
    return float((2 * np.sum(np.arange(1, n + 1) * s) / (n * s.sum())) - (n + 1) / n)


def characterize(A, seed=0, path_sources=300, heavy=True):
    """Характеристики графа. Довжину шляху рахуємо лише на НАЙБІЛЬШІЙ КОМПОНЕНТІ ЗВ'ЯЗНОСТІ."""
    n = A.shape[0]
    deg = np.asarray(A.sum(1)).ravel()
    m = int(A.nnz // 2)
    out = {"n": n, "m": m, "density": 2 * m / (n * (n - 1)), "avg_deg": float(deg.mean()),
           "std_deg": float(deg.std()), "max_deg": int(deg.max()), "gini_deg": gini(deg)}
    # кластеризація: точно, якщо обчислення дешеве, інакше за вибіркою вузлів
    s2 = float((deg ** 2).sum())
    if s2 < 3e7:
        tri = np.asarray((A @ A).multiply(A).sum(1)).ravel() / 2.0
        with np.errstate(divide="ignore", invalid="ignore"):
            c_loc = np.where(deg >= 2, 2 * tri / (deg * (deg - 1)), 0.0)
        out["avg_clustering"] = float(c_loc.mean())
        out["transitivity"] = float(tri.sum() / np.maximum((deg * (deg - 1) / 2).sum(), 1))
        out["clustering_exact"] = True
    else:
        G = nx.from_scipy_sparse_array(A)
        rng = np.random.default_rng(seed)
        nodes = rng.choice(n, size=3000, replace=False).tolist()
        out["avg_clustering"] = float(nx.average_clustering(G, nodes=nodes))
        out["transitivity"] = float("nan")
        out["clustering_exact"] = False
    r, c = A.nonzero()
    out["assortativity"] = float(np.corrcoef(deg[r], deg[c])[0, 1])
    # найбільша компонента зв'язності і довжина шляху
    L, share = largest_component(A)
    out["lcc_share"] = float(share); out["lcc_n"] = L.shape[0]
    if not heavy:
        return out
    rng = np.random.default_rng(seed)
    if L.shape[0] <= 2500:
        D = dijkstra(L, directed=False, unweighted=True)
        out["avg_path_lcc"] = float(D[np.isfinite(D) & (D > 0)].mean()); out["path_exact"] = True
    else:
        src = rng.choice(L.shape[0], size=path_sources, replace=False)
        D = dijkstra(L, directed=False, unweighted=True, indices=src)
        out["avg_path_lcc"] = float(D[np.isfinite(D) & (D > 0)].mean()); out["path_exact"] = False
    G = nx.from_scipy_sparse_array(A)
    parts = nx.community.louvain_communities(G, seed=seed)
    out["modularity"] = float(nx.community.modularity(G, parts))
    return out
