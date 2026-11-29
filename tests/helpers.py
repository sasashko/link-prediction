"""Спільні допоміжні засоби тестів: шлях до модулів проєкту та навчальний граф із записки (підрозділ 2.7)."""
import os, sys
import numpy as np
import scipy.sparse as sp

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Навчальний граф із записки (вершини 1..8 -> індекси 0..7)
TOY_EDGES = [(1, 2), (1, 3), (1, 4), (2, 3), (2, 5), (3, 4), (3, 5), (4, 6), (5, 6), (5, 7), (6, 8), (7, 8)]


def from_edges(edges, n, one_based=False):
    """Матриця суміжності CSR простого неорієнтованого графа."""
    off = 1 if one_based else 0
    r = [u - off for u, v in edges] + [v - off for u, v in edges]
    c = [v - off for u, v in edges] + [u - off for u, v in edges]
    A = sp.csr_matrix((np.ones(len(r)), (r, c)), shape=(n, n))
    A.sum_duplicates()
    return A


def toy():
    return from_edges(TOY_EDGES, 8, one_based=True)


def pairs(*ps):
    return np.array(ps, dtype=int)
