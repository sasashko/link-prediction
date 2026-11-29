"""
predictors.py -- алгоритми прогнозування зв'язків на розріджених матрицях.

Для кожної пари (u, v) повертається бал: чим вищий, тим імовірніше ребро.
  CN   : |Γ(u) ∩ Γ(v)|
  JC   : |Γ(u) ∩ Γ(v)| / |Γ(u) ∪ Γ(v)|
  AA   : Σ_{w ∈ Γ(u) ∩ Γ(v)} 1 / ln k(w)
  RA   : Σ_{w ∈ Γ(u) ∩ Γ(v)} 1 / k(w)        (контрольний метод)
  PA   : k(u) · k(v)                            (контрольний метод)
Кожна функція самодостатня (сама рахує спільних сусідів), тому час можна вимірювати окремо.
"""
import numpy as np

CHUNK = 4000


def _common(H, us, vs):
    """Розріджена матриця: рядок = пара, ненульові стовпці = спільні сусіди."""
    return H[us].multiply(H[vs]).tocsr()


def _by_chunks(fn, H, pairs):
    out = np.zeros(len(pairs))
    for s in range(0, len(pairs), CHUNK):
        p = pairs[s:s + CHUNK]
        out[s:s + len(p)] = fn(H, p[:, 0], p[:, 1])
    return out


def cn(H, us, vs):
    return np.asarray(_common(H, us, vs).sum(1)).ravel()


def jc(H, us, vs):
    deg = np.diff(H.indptr).astype(float)
    c = np.asarray(_common(H, us, vs).sum(1)).ravel()
    return c / np.maximum(deg[us] + deg[vs] - c, 1.0)


def aa(H, us, vs):
    deg = np.diff(H.indptr).astype(float)
    w = np.where(deg > 1, 1.0 / np.log(np.where(deg > 1, deg, 2.0)), 0.0)
    return _common(H, us, vs) @ w


def ra(H, us, vs):
    deg = np.diff(H.indptr).astype(float)
    return _common(H, us, vs) @ (1.0 / np.maximum(deg, 1.0))


def pa(H, us, vs):
    deg = np.diff(H.indptr).astype(float)
    return deg[us] * deg[vs]


ALGOS = {"CN": cn, "JC": jc, "AA": aa, "RA": ra, "PA": pa}
MAIN = ["CN", "JC", "AA"]
CONTROL = ["RA", "PA"]


def score(name, H, pairs):
    return _by_chunks(ALGOS[name], H, pairs)
