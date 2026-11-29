"""
evaluate.py -- протокол оцінювання відновлення прихованих зв'язків.

Процедура одного повтору (seed-и документуються в результатах):
 1. Із повного графа G випадково ховаємо 10% ребер -> множина позитивів E_pos (|E_pos| = K0).
    Алгоритми бачать лише спостережуваний граф H = G − E_pos.
 2. СЦЕНАРІЙ A ("випадкові негативи"): позитиви -- усі приховані ребра; негативи -- K0 випадкових
    пар, які НЕ є ребрами повного графа G (баланс 1:1).
 3. СЦЕНАРІЙ B ("кандидати на відстані 2"): позитиви -- лише ті приховані ребра, кінці яких мають
    у H хоча б одного спільного сусіда (відстань 2); негативи -- така ж кількість пар на відстані
    рівно 2 у H, які не є ребрами G. Негатив добирається так: вузол u вибирається рівномірно серед
    вузлів зі степенем > 0, а v -- рівномірно серед вузлів на відстані 2 від u.
 4. Для кожного сценарію рахуємо ROC-AUC, AP і Precision@K:
      Кандидати = позитиви ∪ негативи. K1 = |позитивів| (тоді Precision@K1 = R-precision);
      K2 = 100 (лише сценарій A, де |позитивів| >= 100).
      Precision@K = частка справжніх ребер серед K кандидатів із найвищим балом.
      Нічиї при ранжуванні розв'язуються ОДНИМ і тим самим випадковим вектором (seed_tie) для
      всіх алгоритмів. AUC та AP враховують нічиї стандартно (sklearn).
 5. Час: окремо для кожного алгоритму міряється обчислення балів для пар сценарію A
    (2*K0 пар) за допомогою time.perf_counter.
"""
import time
import numpy as np
import scipy.sparse as sp
from sklearn.metrics import roc_auc_score, average_precision_score
import predictors as P

HIDE_FRACTION = 0.10


def upper_edges(A):
    U = sp.triu(A, 1).tocoo()
    return np.c_[U.row, U.col]


def split(A, rng):
    E = upper_edges(A)
    k = int(round(HIDE_FRACTION * len(E)))
    idx = rng.permutation(len(E))[:k]
    pos = E[idx]
    R = sp.csr_matrix((np.ones(k), (pos[:, 0], pos[:, 1])), shape=A.shape)
    H = (A - R - R.T).tocsr()
    H.eliminate_zeros()
    return H, pos


def random_negatives(A, k, rng):
    n = A.shape[0]
    got = set()
    while len(got) < k:
        u = rng.integers(0, n, 2 * k); v = rng.integers(0, n, 2 * k)
        a, b = np.minimum(u, v), np.maximum(u, v)
        ok = (a != b) & (np.asarray(A[a, b]).ravel() == 0)
        for x, y in zip(a[ok].tolist(), b[ok].tolist()):
            got.add((x, y))
            if len(got) == k:
                break
    return np.array(sorted(got))


def twohop_negatives(H, A, k, rng, max_tries_factor=40):
    ptr, ind = H.indptr, H.indices
    fptr, find = A.indptr, A.indices
    deg = np.diff(ptr)
    cand = np.where(deg > 0)[0]
    got = set(); tries = 0
    while len(got) < k and tries < max_tries_factor * k:
        tries += 1
        u = int(rng.choice(cand))
        nb = ind[ptr[u]:ptr[u + 1]]
        two = np.unique(np.concatenate([ind[ptr[w]:ptr[w + 1]] for w in nb]))
        two = two[(two != u) & ~np.isin(two, find[fptr[u]:fptr[u + 1]])]
        if len(two) == 0:
            continue
        v = int(rng.choice(two))
        got.add((min(u, v), max(u, v)))
    return np.array(sorted(got))


def precision_at_k(y, score, tie, K):
    order = np.lexsort((tie, -score))       # спадання за балом, потім за випадковим ключем
    return float(y[order[:K]].mean())


def metrics(y, score, tie, with_100):
    out = {"auc": roc_auc_score(y, score), "ap": average_precision_score(y, score),
           "pk": precision_at_k(y, score, tie, int(y.sum()))}
    out["pk100"] = precision_at_k(y, score, tie, 100) if (with_100 and y.sum() >= 100) else np.nan
    return out


def evaluate_graph(A, seed_split, seed_tie, algos=("CN", "JC", "AA", "RA", "PA")):
    rng = np.random.default_rng(seed_split)
    H, pos = split(A, rng)
    k0 = len(pos)
    negA = random_negatives(A, k0, rng)
    pairsA = np.vstack([pos, negA])
    yA = np.r_[np.ones(k0), np.zeros(k0)]
    tieA = np.random.default_rng(seed_tie).random(len(pairsA))

    # сценарій B
    cn_pos = P.score("CN", H, pos)
    posB = pos[cn_pos > 0]
    negB = twohop_negatives(H, A, len(posB), rng) if len(posB) else np.zeros((0, 2), int)
    nB = min(len(posB), len(negB))
    posB, negB = posB[:nB], negB[:nB]
    pairsB = np.vstack([posB, negB]) if nB else np.zeros((0, 2), int)
    yB = np.r_[np.ones(nB), np.zeros(nB)]
    tieB = np.random.default_rng(seed_tie + 1).random(len(pairsB))

    rows = []
    for name in algos:
        t0 = time.perf_counter()
        sA = P.score(name, H, pairsA)
        t = time.perf_counter() - t0
        rows.append(dict(scenario="A", algorithm=name, n_pos=k0, n_neg=k0, time_s=t, **metrics(yA, sA, tieA, True)))
        if nB >= 20:
            sB = P.score(name, H, pairsB)
            rows.append(dict(scenario="B", algorithm=name, n_pos=nB, n_neg=nB, time_s=np.nan, **metrics(yB, sB, tieB, False)))
    share_cn = float((cn_pos > 0).mean())
    return rows, share_cn
