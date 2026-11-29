"""Модульні тести протоколу оцінювання: приховування ребер, негативні приклади, метрики."""
import unittest
import numpy as np
import networkx as nx
import scipy.sparse as sp
from sklearn.metrics import roc_auc_score
from tests.helpers import toy, from_edges
import evaluate as E
import predictors as P


def random_graph(n=200, m=800, seed=1):
    G = nx.gnm_random_graph(n, m, seed=seed)
    return sp.csr_matrix(nx.to_scipy_sparse_array(G, format="csr", dtype=float))


class TestSplit(unittest.TestCase):
    def test_hidden_edges_are_removed_and_counted(self):
        A = random_graph(); m = A.nnz // 2
        H, pos = E.split(A, np.random.default_rng(0))
        self.assertEqual(len(pos), int(round(0.1 * m)))
        self.assertEqual(H.nnz // 2, m - len(pos))
        for u, v in pos:
            self.assertEqual(A[u, v], 1); self.assertEqual(H[u, v], 0); self.assertEqual(H[v, u], 0)
        self.assertEqual((H != H.T).nnz, 0)            # H симетрична
        self.assertEqual(H.diagonal().sum(), 0)

    def test_hidden_edges_are_distinct(self):
        A = random_graph()
        _, pos = E.split(A, np.random.default_rng(1))
        self.assertEqual(len({tuple(p) for p in pos}), len(pos))

    def test_same_seed_same_split_and_different_seed_differs(self):
        A = random_graph()
        _, p1 = E.split(A, np.random.default_rng(7)); _, p2 = E.split(A, np.random.default_rng(7)); _, p3 = E.split(A, np.random.default_rng(8))
        np.testing.assert_array_equal(p1, p2)
        self.assertFalse(np.array_equal(p1, p3))

    def test_degenerate_graph_without_edges(self):
        A = from_edges([], 5)
        H, pos = E.split(A, np.random.default_rng(0))
        self.assertEqual(len(pos), 0); self.assertEqual(H.nnz, 0)


class TestNegatives(unittest.TestCase):
    def test_random_negatives_are_non_edges(self):
        A = random_graph(); k = 150
        neg = E.random_negatives(A, k, np.random.default_rng(2))
        self.assertEqual(len(neg), k); self.assertEqual(len({tuple(p) for p in neg}), k)
        for u, v in neg:
            self.assertLess(u, v); self.assertEqual(A[u, v], 0)

    def test_twohop_negatives_have_distance_two(self):
        A = random_graph(150, 450, seed=4)
        H, pos = E.split(A, np.random.default_rng(3))
        neg = E.twohop_negatives(H, A, 40, np.random.default_rng(4))
        self.assertGreater(len(neg), 0)
        G = nx.from_scipy_sparse_array(H)
        for u, v in neg:
            self.assertEqual(A[u, v], 0)                       # не ребро повного графа
            self.assertEqual(nx.shortest_path_length(G, int(u), int(v)), 2)

    def test_twohop_negatives_in_graph_with_no_candidates(self):
        A = from_edges([(0, 1), (2, 3)], 4)                    # відстані 2 немає
        self.assertEqual(len(E.twohop_negatives(A, A, 5, np.random.default_rng(0), max_tries_factor=5)), 0)


class TestMetrics(unittest.TestCase):
    def test_precision_at_k_basic_and_ties(self):
        y = np.array([1, 0, 1, 0]); s = np.array([0.9, 0.8, 0.7, 0.1])
        self.assertEqual(E.precision_at_k(y, s, np.zeros(4), 2), 0.5)
        self.assertEqual(E.precision_at_k(y, s, np.zeros(4), 1), 1.0)
        # нічия за балом розв'язується ключем tie
        y2 = np.array([1, 0]); s2 = np.array([1.0, 1.0])
        self.assertEqual(E.precision_at_k(y2, s2, np.array([0.1, 0.9]), 1), 1.0)
        self.assertEqual(E.precision_at_k(y2, s2, np.array([0.9, 0.1]), 1), 0.0)

    def test_perfect_and_constant_scorers(self):
        y = np.r_[np.ones(50), np.zeros(50)]; tie = np.random.default_rng(0).random(100)
        m = E.metrics(y, y.copy(), tie, True)
        self.assertEqual(m["auc"], 1.0); self.assertEqual(m["ap"], 1.0); self.assertEqual(m["pk"], 1.0)
        c = E.metrics(y, np.zeros(100), tie, True)
        self.assertEqual(c["auc"], 0.5)

    def test_pk100_is_nan_when_too_few_positives(self):
        y = np.r_[np.ones(10), np.zeros(10)]
        self.assertTrue(np.isnan(E.metrics(y, y, np.zeros(20), True)["pk100"]))

    def test_decomposition_identity_on_random_graph(self):
        """Тотожність (2.6): AUC = (1 + q+ - q-)/2 + q+ q- (a - 1/2) для CN."""
        A = random_graph(300, 1200, seed=6)
        rng = np.random.default_rng(5); H, pos = E.split(A, rng)
        neg = E.random_negatives(A, len(pos), rng)
        pr = np.vstack([pos, neg]); y = np.r_[np.ones(len(pos)), np.zeros(len(neg))]
        s = P.score("CN", H, pr); sp_, sn_ = s[:len(pos)], s[len(pos):]
        qp, qn = (sp_ > 0).mean(), (sn_ > 0).mean()
        a = 0.5
        if (sp_ > 0).any() and (sn_ > 0).any():
            pp, nn = sp_[sp_ > 0][:, None], sn_[sn_ > 0][None, :]
            a = (pp > nn).mean() + 0.5 * (pp == nn).mean()
        self.assertAlmostEqual(roc_auc_score(y, s), 0.5 * (1 + qp - qn) + qp * qn * (a - 0.5), places=12)


class TestEvaluateGraph(unittest.TestCase):
    def test_reproducible_for_fixed_seeds(self):
        A = random_graph(300, 1200, seed=9)
        r1, q1 = E.evaluate_graph(A, 11, 22); r2, q2 = E.evaluate_graph(A, 11, 22)
        self.assertEqual(q1, q2)
        for a, b in zip(r1, r2):
            for key in ("auc", "ap", "pk", "n_pos"):
                self.assertEqual(a[key], b[key])

    def test_returns_all_algorithms_for_scenario_a(self):
        A = random_graph(300, 1200, seed=9)
        rows, _ = E.evaluate_graph(A, 1, 2)
        self.assertEqual(sorted(r["algorithm"] for r in rows if r["scenario"] == "A"), ["AA", "CN", "JC", "PA", "RA"])

    def test_clustered_graph_is_predictable(self):
        """У кільцевій ґратці (WS, p = 0) приховане ребро має спільних сусідів: AUC близький до 1."""
        from graphs import generate
        A = generate("WS", 500, 0, p=0.0)
        rows, share = E.evaluate_graph(A, 0, 0)
        auc = {r["algorithm"]: r["auc"] for r in rows if r["scenario"] == "A"}
        self.assertGreater(share, 0.95)
        self.assertGreater(auc["CN"], 0.97)


if __name__ == "__main__":
    unittest.main()
