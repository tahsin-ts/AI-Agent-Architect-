# 13 checks for LoRA, merging, serving, the registry and the 5.6 fix. Run: python3 test_v2.py
import sqlite3, unittest
import numpy as np
from lora import LoRALinear, train_lora, mse
from tenants import tenant_task
from merge import quant4, merge, unmerge, qlora_options
from serve import make_adapters, forward_mixed, forward_merged, cache_run
from registry import build, queries, promote, rollback, point
from debug_base import two_layer, hidden, upgrade, fit, style_error
import memory

W, X, Y, Xv, Yv = tenant_task()
L4 = train_lora(W, X, Y, r=4, alpha=8)

class Q1Lora(unittest.TestCase):
    def test_starts_at_base(self): self.assertTrue(np.allclose(LoRALinear(W, 4, 8).forward(Xv), Xv @ W.T))
    def test_param_count(self): self.assertEqual(LoRALinear(np.zeros((30, 50)), 3, 6).trainable(), 3 * 80)
    def test_gradient_check(self):
        L = LoRALinear(W, 2, 4, seed=3); L.B = np.random.default_rng(0).normal(0, 0.1, L.B.shape)
        f = lambda: float(np.sum((L.forward(X[:20]) - Y[:20]) ** 2))
        dA, dB = L.backward(2 * (L.forward(X[:20]) - Y[:20])); e = 1e-6
        for M, G in [(L.A, dA), (L.B, dB)]:
            M[0, 0] += e; up = f(); M[0, 0] -= 2 * e; dn = f(); M[0, 0] += e
            self.assertLess(abs((up - dn) / (2 * e) - G[0, 0]), 1e-4)
    def test_base_frozen_and_rank_matters(self):
        self.assertTrue(np.array_equal(L4.W, W))
        self.assertLess(mse(L4.forward(Xv), Yv), 1e-3)
        self.assertGreater(mse(train_lora(W, X, Y, 1, 2).forward(Xv), Yv), 0.1)

class Q2Merge(unittest.TestCase):
    def test_merge_equal_and_unmerge(self):
        self.assertTrue(np.allclose(L4.forward(Xv), Xv @ merge(W, L4).T, atol=1e-10))
        self.assertTrue(np.allclose(unmerge(merge(W, L4), L4), W))
    def test_quant_levels(self): self.assertLessEqual(max(len(np.unique(r)) for r in quant4(W)), 16)
    def test_requantising_a_qlora_merge_is_worst(self):
        o = qlora_options(W, train_lora(quant4(W), X, Y, 4, 8), Xv, Yv)
        self.assertEqual(max(o, key=o.get), "merged, then re-quantised")

class Q3Serve(unittest.TestCase):
    def test_mixed_batch_equals_merged(self):
        rng = np.random.default_rng(1); D = 128; Wb = rng.normal(0, .1, (D, D)); ad = make_adapters(10, D, 8)
        X2 = rng.normal(0, 1, (64, D)); t = np.arange(64) % 10
        self.assertTrue(np.allclose(forward_mixed(X2, t, Wb, ad), forward_merged(X2, t, Wb, ad), atol=1e-9))
    def test_cache_and_sizes(self):
        self.assertEqual(cache_run(40), 40); self.assertEqual(memory.lora_params(16, ["q"]), 32 * 16 * 8192)

class Q4Registry(unittest.TestCase):
    def setUp(self):
        self.db = build()
    def tearDown(self):
        self.db.close()
    def test_gate_and_rollback(self):
        db = self.db
        self.assertTrue(promote(db, "T13", "2026-12-02").startswith("refused"))
        self.assertEqual(promote(db, "T12", "2026-12-02"), "promoted")
        self.assertTrue(rollback(db, "T00", "2026-12-03").startswith("prod -> adapter"))
    def test_cross_tenant_alias_rejected(self):
        db = self.db
        with self.assertRaises(sqlite3.IntegrityError): point(db, "T05", "prod", 1, "2026-12-03", "x")
    def test_needs_retrain_counts_old_base(self):
        self.assertEqual(len(self.db.execute(queries()["needs_retrain"]).fetchall()), 28)

class Debug56(unittest.TestCase):
    def test_old_adapter_on_new_base_is_worse_than_none_and_retrain_fixes(self):
        W1, W2, dW, Xs = two_layer(); Xt, Xe = Xs[:500], Xs[500:]
        want = lambda X, a, b: hidden(X, a) @ b.T + hidden(X, W1) @ dW.T
        ad = fit(W1, W2, Xt, want(Xt, W1, W2)); W1n, W2n = upgrade(W1, W2)
        none = mse(hidden(Xe, W1n) @ W2n.T, want(Xe, W1n, W2n))
        self.assertGreater(style_error(W1n, W2n, ad, Xe, want(Xe, W1n, W2n)), none)
        self.assertLess(style_error(W1n, W2n, fit(W1n, W2n, Xt, want(Xt, W1n, W2n)), Xe, want(Xe, W1n, W2n)), 1e-3)

if __name__ == "__main__":
    unittest.main(verbosity=2)
