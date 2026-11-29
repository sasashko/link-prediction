"""demo.py -- коротка демонстрація роботи (до 3 хв): навчальний граф, спільні сусіди, бали індексів і ранжування.

Запуск:  python demo.py            (навчальний граф із записки)
         python demo.py --random   (випадковий граф ER, приховування 10 % ребер, AUC п'яти індексів)
"""
import sys
import numpy as np
import networkx as nx
import scipy.sparse as sp
import predictors as P

TOY = [(1, 2), (1, 3), (1, 4), (2, 3), (2, 5), (3, 4), (3, 5), (4, 6), (5, 6), (5, 7), (6, 8), (7, 8)]


def toy_demo():
    n = 8
    r = [u - 1 for u, v in TOY] + [v - 1 for u, v in TOY]
    c = [v - 1 for u, v in TOY] + [u - 1 for u, v in TOY]
    H = sp.csr_matrix((np.ones(len(r)), (r, c)), shape=(n, n))
    deg = np.diff(H.indptr)
    nb = {u: set(int(x) + 1 for x in H.indices[H.indptr[u]:H.indptr[u + 1]]) for u in range(n)}
    print("Граф: 8 вершин, 12 ребер. Ступені:", {u + 1: int(deg[u]) for u in range(n)})
    cand = [(u, v) for u in range(1, n + 1) for v in range(u + 1, n + 1) if v not in nb[u - 1]]
    pairs = np.array([(u - 1, v - 1) for u, v in cand])
    table = {k: P.score(k, H, pairs) for k in P.ALGOS}
    print("\nКроки для пари (1, 5):")
    common = sorted(nb[0] & nb[4])
    print("  сусіди 1:", sorted(nb[0]), "| сусіди 5:", sorted(nb[4]), "| спільні:", common)
    print("  CN = %d; JC = %d/%d; AA = %s" % (len(common), len(common), len(nb[0] | nb[4]),
          " + ".join("1/ln %d" % deg[w - 1] for w in common)))
    print("\nРанжування неребер за AA (перші 6):")
    order = np.argsort(-table["AA"], kind="stable")[:6]
    print("  пара    CN   JC     AA     RA     PA")
    for i in order:
        print("  %-6s %3d  %.3f  %.3f  %.3f  %3d" % (cand[i], table["CN"][i], table["JC"][i], table["AA"][i], table["RA"][i], table["PA"][i]))


def random_demo():
    import evaluate as E
    G = nx.gnm_random_graph(500, 2500, seed=1)
    A = sp.csr_matrix(nx.to_scipy_sparse_array(G, format="csr", dtype=float))
    rows, share = E.evaluate_graph(A, seed_split=0, seed_tie=0)
    print("Випадковий граф ER (n = 500, m = 2500), приховано 10 %% ребер; частка прихованих ребер зі спільним сусідом = %.3f" % share)
    for r in rows:
        if r["scenario"] == "A":
            print("  %-3s ROC-AUC = %.3f  AP = %.3f" % (r["algorithm"], r["auc"], r["ap"]))


if __name__ == "__main__":
    random_demo() if "--random" in sys.argv else toy_demo()
