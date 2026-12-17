"""Prints one line per unittest method (shared by both test files)."""
import unittest

def run(module):
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    res = unittest.TestResult()
    for case in suite:
        for t in case:
            n = len(res.failures) + len(res.errors)
            t.run(res)
            ok = n == len(res.failures) + len(res.errors)
            name = t._testMethodName[8:].replace("_", " ")
            print(f"{type(t).__name__:10} {t._testMethodName[5:7]} "
                  f"{name:44} {'ok' if ok else 'FAIL'}")
    for t, tb in res.failures + res.errors:
        print(tb)
    bad = len(res.failures) + len(res.errors)
    print(f"{res.testsRun} tests, {res.testsRun - bad} passed")
