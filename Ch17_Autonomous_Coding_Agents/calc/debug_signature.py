# Scenario 05 debugging exercise: the signature rule shipped in triage 2.0 compared the raw failure
# line. The line carries the order id and the clock time, so two runs of the same bug never
# matched and the agent answered "not reproducible" on every real regression for two nights.
# 2.0.1 normalises ids, times and hex addresses before comparing; the asserted values stay.
import re

RUN_A = "test_refund FAILED AssertionError: order 8812 at 02:14:07: expected 19.99, got 19.98"
RUN_B = "test_refund FAILED AssertionError: order 9035 at 02:31:44: expected 19.99, got 19.98"
OTHER = "test_refund FAILED TimeoutError: order 9101 at 02:40:12: db fixture not ready"


def sig_v20(line):
    return line


def sig_v201(line):
    line = re.sub(r"\border \d+", "order <id>", line)
    line = re.sub(r"\b\d\d:\d\d:\d\d\b", "<time>", line)
    return re.sub(r"0x[0-9a-f]+", "<addr>", line)


if __name__ == "__main__":
    for name, f in (("2.0  raw line", sig_v20), ("2.0.1 normalised", sig_v201)):
        a, b, o = f(RUN_A), f(RUN_B), f(OTHER)
        print(f"== {name}")
        print(f"   run A : {a}")
        print(f"   run B : {b}")
        print(f"   A == B (same bug)      : {a == b}")
        print(f"   A == timeout (other)   : {a == o}")
        verdict = "bisect starts" if a == b else "STOPPED: not reproducible"
        print(f"   agent at the top commit: {verdict}")
