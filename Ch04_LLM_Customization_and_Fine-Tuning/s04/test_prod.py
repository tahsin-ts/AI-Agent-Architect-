# 10 checks for the production adapter server (5.5). Run: python3 test_prod.py
import asyncio, hashlib, unittest
import numpy as np
from prod_server import AdapterServer

D = 16
rng = np.random.default_rng(3); W = rng.normal(0, .2, (D, D))
def blob(r=4):
    return np.concatenate([rng.normal(0, .02, r * D), rng.normal(0, .02, D * r)]).astype(np.float32).tobytes()
def fleet(n=6, mb=100, base="b2"):
    s, g, t = {}, {}, {}
    for i in range(n):
        b = blob(); s[i] = (b, {"tenant": f"T{i}", "base_hash": base, "sha256": hashlib.sha256(b).hexdigest(),
                                "size_mb": mb, "rank": 4})
        g[f"T{i}"], t[f"tok{i}"] = i, f"T{i}"
    return s, g, t
def srv(s, g, t, budget=1000, pinned=()):
    return AdapterServer("b2", W, s, t, g, budget, pinned, load_s=0.001)
run = asyncio.run
x = lambda: rng.normal(0, 1, (1, D))

class Prod(unittest.TestCase):
    def test_tenant_from_token_not_header(self):
        S = srv(*fleet()); out = run(S.handle([{"token": "tok3", "hdr": "T0", "x": x()}]))
        self.assertEqual(out[0][1], "adapter"); self.assertIn(3, S.cache); self.assertNotIn(0, S.cache)
    def test_unknown_token_rejected(self):
        self.assertTrue(run(srv(*fleet()).handle([{"token": "nope", "x": x()}]))[0][1].startswith("rejected"))
    def test_corrupt_file_falls_back_to_base(self):
        s, g, t = fleet(); b, m = s[1]; s[1] = (b[:-8] + b"\x7f" * 8, m)
        S = srv(s, g, t); y, how = run(S.handle([{"token": "tok1", "x": (xx := x())}]))[0]
        self.assertEqual(how, "base: checksum mismatch"); self.assertTrue(np.allclose(y, xx @ W.T))
    def test_bad_file_not_retried(self):
        s, g, t = fleet(); b, m = s[1]; s[1] = (b[:-8] + b"\x7f" * 8, m); S = srv(s, g, t)
        run(S.handle([{"token": "tok1", "x": x()}])); run(S.handle([{"token": "tok1", "x": x()}]))
        self.assertEqual(S.loads, 1)
    def test_old_base_refused(self):
        s, g, t = fleet(base="b1")
        self.assertEqual(run(srv(s, g, t).handle([{"token": "tok0", "x": x()}]))[0][1], "base: trained on another base")
    def test_single_flight(self):
        S = srv(*fleet())
        async def many(): await asyncio.gather(*[S.handle([{"token": "tok2", "x": x()}]) for _ in range(50)])
        run(many()); self.assertEqual(S.loads, 1)
    def test_budget_in_mb(self):
        S = srv(*fleet(mb=300), budget=700); run(S.handle([{"token": f"tok{i}", "x": x()} for i in range(5)]))
        self.assertLessEqual(sum(v[2] for v in S.cache.values()), 700)
    def test_batch_bigger_than_memory_served_in_sub_batches(self):
        S = srv(*fleet(mb=300), budget=700)
        out = run(S.handle([{"token": f"tok{i}", "x": x()} for i in range(5)]))
        self.assertTrue(all(h == "adapter" for _, h in out))
    def test_pinned_tenant_never_evicted(self):
        S = srv(*fleet(mb=300), budget=700, pinned={0})
        run(S.handle([{"token": f"tok{i}", "x": x()} for i in range(6)])); self.assertIn(0, S.cache)
    def test_output_matches_merged_weights(self):
        s, g, t = fleet(); S = srv(s, g, t); xx = x(); y, _ = run(S.handle([{"token": "tok4", "x": xx}]))[0]
        A, B, _ = S.cache[4]; self.assertTrue(np.allclose(y, xx @ (W + 2.0 * B @ A).T, atol=1e-6))

if __name__ == "__main__":
    unittest.main(verbosity=2)
