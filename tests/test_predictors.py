"""Модульні тести індексів CN, JC, AA, RA, PA: типові, граничні та вироджені випадки."""
import math
import unittest
import numpy as np
import networkx as nx
from tests.helpers import toy, from_edges, pairs
import predictors as P


class TestTypical(unittest.TestCase):
    """Типові випадки: ручний розрахунок на навчальному графі (підрозділ 2.7)."""

    def setUp(self):
        self.H = toy()

    def test_pair_1_5_hand_computed(self):
        pr = pairs((0, 4))                       # пара (1, 5): спільні сусіди 2 і 3, ступені 3 і 4
        self.assertEqual(P.score("CN", self.H, pr)[0], 2)
        self.assertAlmostEqual(P.score("JC", self.H, pr)[0], 2 / 5)
        self.assertAlmostEqual(P.score("AA", self.H, pr)[0], 1 / math.log(3) + 1 / math.log(4))
        self.assertAlmostEqual(P.score("RA", self.H, pr)[0], 1 / 3 + 1 / 4)
        self.assertEqual(P.score("PA", self.H, pr)[0], 3 * 4)

    def test_pairs_1_6_and_2_7_differ_in_jc_and_aa(self):
        pr = pairs((0, 5), (1, 6))               # (1, 6) і (2, 7): CN = 1 в обох
        cn = P.score("CN", self.H, pr); jc = P.score("JC", self.H, pr); aa = P.score("AA", self.H, pr)
        self.assertEqual(list(cn), [1, 1])
        self.assertAlmostEqual(aa[0], 1 / math.log(3)); self.assertAlmostEqual(aa[1], 1 / math.log(4))
        self.assertGreater(aa[0], aa[1])         # спільний сусід меншого ступеня важить більше
        self.assertAlmostEqual(jc[0], 1 / 5); self.assertAlmostEqual(jc[1], 1 / 4)

    def test_symmetry(self):
        a = P.score("AA", self.H, pairs((0, 5), (2, 7))); b = P.score("AA", self.H, pairs((5, 0), (7, 2)))
        np.testing.assert_allclose(a, b)

    def test_matches_networkx_on_random_graph(self):
        G = nx.gnm_random_graph(60, 180, seed=3)
        A = nx.to_scipy_sparse_array(G, format="csr", dtype=float)
        import scipy.sparse as sp
        A = sp.csr_matrix(A)
        nonedges = np.array(list(nx.non_edges(G)))
        ref = {"CN": lambda u, v: len(list(nx.common_neighbors(G, u, v))),
               "JC": lambda u, v: next(nx.jaccard_coefficient(G, [(u, v)]))[2],
               "AA": lambda u, v: next(nx.adamic_adar_index(G, [(u, v)]))[2],
               "RA": lambda u, v: next(nx.resource_allocation_index(G, [(u, v)]))[2],
               "PA": lambda u, v: next(nx.preferential_attachment(G, [(u, v)]))[2]}
        for name, f in ref.items():
            got = P.score(name, A, nonedges)
            want = np.array([f(int(u), int(v)) for u, v in nonedges])
            np.testing.assert_allclose(got, want, rtol=1e-12, atol=1e-12, err_msg=name)

    def test_chunking_does_not_change_scores(self):
        G = nx.gnm_random_graph(80, 300, seed=5)
        import scipy.sparse as sp
        A = sp.csr_matrix(nx.to_scipy_sparse_array(G, format="csr", dtype=float))
        pr = np.array(list(nx.non_edges(G)))[:500]
        base = {k: P.score(k, A, pr) for k in P.ALGOS}
        old = P.CHUNK
        try:
            P.CHUNK = 7
            for k in P.ALGOS:
                np.testing.assert_allclose(P.score(k, A, pr), base[k], err_msg=k)
        finally:
            P.CHUNK = old


class TestBoundary(unittest.TestCase):
    """Граничні випадки."""

    def test_no_common_neighbour_gives_zero_except_pa(self):
        H = toy(); pr = pairs((0, 7))            # (1, 8): спільних сусідів немає
        for k in ("CN", "JC", "AA", "RA"):
            self.assertEqual(P.score(k, H, pr)[0], 0.0, k)
        self.assertEqual(P.score("PA", H, pr)[0], 3 * 2)

    def test_path_of_length_two_uses_degree_two_weight(self):
        H = from_edges([(0, 1), (1, 2)], 3)      # u = 0, w = 1 (ступінь 2), v = 2
        pr = pairs((0, 2))
        self.assertAlmostEqual(P.score("AA", H, pr)[0], 1 / math.log(2))
        self.assertAlmostEqual(P.score("RA", H, pr)[0], 1 / 2)
        self.assertAlmostEqual(P.score("JC", H, pr)[0], 1.0)   # Γ(0) = Γ(2) = {1}

    def test_twins_have_jaccard_one(self):
        H = from_edges([(0, 2), (0, 3), (0, 4), (1, 2), (1, 3), (1, 4)], 5)   # K_{2,3}
        self.assertAlmostEqual(P.score("JC", H, pairs((0, 1)))[0], 1.0)

    def test_star_center_degree_defines_aa(self):
        k = 6
        H = from_edges([(0, i) for i in range(1, k + 1)], k + 1)
        self.assertAlmostEqual(P.score("AA", H, pairs((1, 2)))[0], 1 / math.log(k))

    def test_complete_graph_common_neighbours(self):
        n = 7
        H = from_edges([(i, j) for i in range(n) for j in range(i + 1, n)], n)
        self.assertEqual(P.score("CN", H, pairs((0, 1)))[0], n - 2)

    def test_jc_in_unit_interval(self):
        import scipy.sparse as sp
        G = nx.gnm_random_graph(50, 200, seed=1)
        A = sp.csr_matrix(nx.to_scipy_sparse_array(G, format="csr", dtype=float))
        s = P.score("JC", A, np.array(list(nx.non_edges(G))))
        self.assertTrue((s >= 0).all() and (s <= 1).all())


class TestDegenerate(unittest.TestCase):
    """Вироджені випадки."""

    def test_graph_without_edges(self):
        H = from_edges([], 5); pr = pairs((0, 1), (2, 3))
        for k in P.ALGOS:
            s = P.score(k, H, pr)
            self.assertFalse(np.isnan(s).any(), k)
            np.testing.assert_array_equal(s, [0, 0], err_msg=k)

    def test_isolated_vertices_do_not_produce_nan(self):
        H = from_edges([(0, 1)], 4)
        for k in P.ALGOS:
            s = P.score(k, H, pairs((2, 3), (0, 3)))
            self.assertFalse(np.isnan(s).any() or np.isinf(s).any(), k)

    def test_empty_set_of_pairs(self):
        for k in P.ALGOS:
            self.assertEqual(len(P.score(k, toy(), np.zeros((0, 2), dtype=int))), 0)


if __name__ == "__main__":
    unittest.main()
