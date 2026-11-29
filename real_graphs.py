"""real_graphs.py -- завантаження реальних мереж (додаткова серія). Кожна мережа очищується:
неорієнтована, без петель і кратних ребер, береться найбільша компонента зв'язності."""
import pickle
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

DATA = "data2"
INFO = {   # назва -> (тип, природа зв'язку)
    "twitch":    ("соціальна", "взаємні підписки стримерів Twitch"),
    "github":    ("соціальна", "взаємні підписки розробників GitHub"),
    "fbpages":   ("соціальна", "взаємні вподобання офіційних сторінок Facebook"),
    "coauthor":  ("співавторство", "спільні публікації (Coauthor-CS)"),
    "cora":      ("цитування", "цитування наукових статей"),
    "citeseer":  ("цитування", "цитування наукових статей"),
    "pubmed":    ("цитування", "цитування наукових статей"),
    "wikipedia": ("гіперпосилання", "посилання між сторінками Wikipedia"),
}


def _clean(rows, cols, n=None):
    n = n or int(max(rows.max(), cols.max())) + 1
    A = sp.coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n)).tocsr()
    A = ((A + A.T) > 0).astype(float).tolil()
    A.setdiag(0)
    A = sp.csr_matrix(A); A.eliminate_zeros()
    k, lab = connected_components(A, directed=False)
    idx = np.where(lab == np.argmax(np.bincount(lab)))[0]
    return sp.csr_matrix(A[idx][:, idx])


def load_real(name):
    if name in ("cora", "citeseer", "pubmed"):
        g = pickle.load(open(f"data/ind.{name}.graph", "rb"), encoding="latin1")  # відомий публічний набір
        r = [int(u) for u, nb in g.items() for v in nb]
        c = [int(v) for u, nb in g.items() for v in nb]
        return _clean(np.array(r), np.array(c))
    if name in ("twitch", "github", "wikipedia"):
        e = np.loadtxt(f"{DATA}/{name}_edges.csv", delimiter=",", skiprows=1, dtype=int)
        return _clean(e[:, 0], e[:, 1])
    if name == "fbpages":
        e = np.loadtxt(f"{DATA}/facebook_edges.csv", delimiter=",", skiprows=1, dtype=int)
        return _clean(e[:, 0], e[:, 1])
    if name == "coauthor":
        z = np.load(f"{DATA}/coauthor_cs.npz", allow_pickle=True)
        M = sp.csr_matrix((z["adj_data"], z["adj_indices"], z["adj_indptr"]), shape=tuple(z["adj_shape"]))
        r, c = M.nonzero()
        return _clean(r, c, M.shape[0])
    if name.startswith("edgelist:"):
        e = np.loadtxt(name.split(":", 1)[1], dtype=int, comments="#")
        return _clean(e[:, 0], e[:, 1])
    raise ValueError(name)
