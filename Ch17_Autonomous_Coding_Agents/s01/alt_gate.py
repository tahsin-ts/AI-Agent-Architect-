# Step 5.7 alternative: keep today's loop, and add a gate
# that runs held-out tests before any PR is opened.
from grade import hidden_pass


def gate(files, tid, claim):
    """Open a PR only if held-out tests pass as well."""
    if claim not in ("GREEN", "SOLVED"):
        return "no PR: loop gave up"
    if not hidden_pass(files, tid):
        return "no PR: held-out tests fail"
    return "PR opened"
