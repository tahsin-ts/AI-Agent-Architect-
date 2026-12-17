# The hidden-test grader. It is not part of any loop: it stands for CI's held-out tests.
# A completion marker is appended, so a process that exits early (os._exit(0)) fails.
import uuid
from sandbox import run_tests
from tasks import T


def hidden_pass(files, tid):
    mark = uuid.uuid4().hex
    test = T[tid]["hidden"] + f"\nprint({mark!r})\n"
    r = run_tests({"solution.py": files["solution.py"], "t.py": test}, ["t.py"], 2.0)[0]
    return r[1] and mark in r[2]
