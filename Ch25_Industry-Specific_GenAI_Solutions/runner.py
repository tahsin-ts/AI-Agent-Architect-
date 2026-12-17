"""Prints one line per test, like the listings show (not a listing)."""
import unittest

def run(module):
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    res = unittest.TestResult()
    tests = sorted((t for case in suite for t in case),
                   key=lambda t: t._testMethodName)
    for t in tests:
        if True:
            n = len(res.failures) + len(res.errors)
            t.run(res)
            ok = n == len(res.failures) + len(res.errors)
            name = t._testMethodName[5:].replace("_", " ")
            print(f"{type(t).__name__:9} {name:42} "
                  f"{'ok' if ok else 'FAIL'}")
    for t, tb in res.failures + res.errors:
        print(tb)
    bad = len(res.failures) + len(res.errors)
    print(f"{res.testsRun} tests, {res.testsRun - bad} passed")
