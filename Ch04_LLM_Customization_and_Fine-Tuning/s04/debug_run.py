# Runs the 5.6 investigation: what the base eval saw, what the tenants saw, and the fix. The tenant's style is
# a change in OUTPUT space (what replies look like), so it is the same target whatever the base's insides are.
import numpy as np
from debug_base import two_layer, hidden, upgrade, style_error, fit
from lora import mse

W1, W2, dW, X = two_layer()
rng = np.random.default_rng(13)
style = lambda X: hidden(X, W1) @ dW.T                     # the tenant's house style, as seen in replies
want = lambda X, W1b, W2b: hidden(X, W1b) @ W2b.T + style(X) + rng.normal(0, 0.02, (len(X), W2b.shape[0]))
Xt, Xv = X[:500], X[500:]
ad = fit(W1, W2, Xt, want(Xt, W1, W2))
print(f"old base alone, no adapter         style error {mse(hidden(Xv, W1) @ W2.T, want(Xv, W1, W2)):.5f}")
print(f"adapter on the base it was trained on  error {style_error(W1, W2, ad, Xv, want(Xv, W1, W2)):.5f}")
for noise, label in ((0.0, "units reordered only"), (0.02, "reordered + small drift")):
    W1n, W2n = upgrade(W1, W2, noise)
    base_diff = np.abs(hidden(Xv, W1) @ W2.T - hidden(Xv, W1n) @ W2n.T).max()
    Yv2, Yt2 = want(Xv, W1n, W2n), want(Xt, W1n, W2n)
    print(f"new base ({label}): max change in base output {base_diff:.1e}")
    print(f"   new base alone, no adapter      style error {mse(hidden(Xv, W1n) @ W2n.T, Yv2):.5f}")
    print(f"   OLD adapter on NEW base         style error {style_error(W1n, W2n, ad, Xv, Yv2):.5f}")
    print(f"   adapter retrained on new base   style error {style_error(W1n, W2n, fit(W1n, W2n, Xt, Yt2), Xv, Yv2):.5f}")
print("the shapes match, so loading never fails: A is", ad.A.shape, "and B is", ad.B.shape, "on both bases")
# The fix in the server: the adapter's recorded base must match the base this server runs.
import asyncio, hashlib
from prod_server import AdapterServer
A, B = ad.A.astype(np.float32), ad.B.astype(np.float32)
b = np.concatenate([A.ravel(), B.ravel()]).tobytes()
meta = {"tenant": "T05", "base_hash": "b1", "sha256": hashlib.sha256(b).hexdigest(), "size_mb": 21, "rank": 4}
W1n, W2n = upgrade(W1, W2)
srv = AdapterServer("b2", W2n, {7: (b, meta)}, {"tok-T05": "T05"}, {"T05": 7})
out = asyncio.run(srv.handle([{"token": "tok-T05", "x": hidden(Xv[:1], W1n)}]))
print("fixed server on base b2, adapter recorded as b1 ->", out[0][1])
