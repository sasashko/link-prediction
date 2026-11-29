"""Модульні тести генераторів графів ER, WS, BA, SBM."""
import unittest
import numpy as np
from graphs import generate, m_target, gini, largest_component
from tests.helpers import from_edges


class TestGenerators(unittest.TestCase):
    N = 400

    def check_simple(self, A):
        self.assertEqual((A != A.T).nnz, 0)                    # неорієнтований
        self.assertEqual(A.diagonal().sum(), 0)                # без петель
        self.assertTrue(set(np.unique(A.data)) <= {1.0})       # без кратних ребер

    def test_edge_count_is_identical_for_all_models(self):
        for model, kw in [("ER", {}), ("WS", dict(p=0.1)), ("BA", {}), ("SBM", dict(ratio=20.0))]:
            A = generate(model, self.N, 1, **kw)
            self.check_simple(A)
            self.assertEqual(A.nnz // 2, m_target(self.N), model)

    def test_same_seed_is_deterministic(self):
        for model in ("ER", "BA", "SBM"):
            a = generate(model, self.N, 5); b = generate(model, self.N, 5); c = generate(model, self.N, 6)
            self.assertEqual((a != b).nnz, 0, model)
            self.assertGreater((a != c).nnz, 0, model)

    def test_ws_without_rewiring_is_regular(self):
        A = generate("WS", self.N, 0, p=0.0)
        deg = np.diff(A.indptr)
        self.assertTrue((deg == 10).all())

    def test_ba_has_hubs(self):
        deg = np.diff(generate("BA", 2000, 1).indptr)
        self.assertGreater(deg.max(), 5 * deg.mean())

    def test_sbm_ratio_one_has_no_block_structure_in_edges(self):
        A = generate("SBM", 800, 2, ratio=1.0)
        self.assertEqual(A.nnz // 2, m_target(800))


class TestHelpers(unittest.TestCase):
    def test_gini_bounds(self):
        self.assertAlmostEqual(gini(np.ones(100)), 0.0, places=9)
        x = np.zeros(100); x[0] = 1.0
        self.assertGreater(gini(x), 0.95)

    def test_largest_component(self):
        A = from_edges([(0, 1), (1, 2), (3, 4)], 6)
        sub, frac = largest_component(A)
        self.assertEqual(sub.shape[0], 3); self.assertAlmostEqual(frac, 0.5)


if __name__ == "__main__":
    unittest.main()
