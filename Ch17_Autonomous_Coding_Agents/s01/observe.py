# Q1: what the model is shown after a failing test run.
import re


def head(out, n=600):
    """Today's loop: the first n characters of the output."""
    return out[:n]


def compress(out, limit=400):
    """What a person would read: the last frame of the last
    traceback, the failing line and the error message."""
    if out.startswith("TIMEOUT"):
        return out + " (the code probably never finishes)"
    lines = [l for l in out.strip().splitlines()
             if l.strip(" ^~")]              # drop caret marks
    tb = [i for i, l in enumerate(lines)
          if l.startswith("Traceback")]
    start = tb[-1] + 1 if tb else 0
    tail = "\n".join(lines[start:][-3:])
    tail = re.sub(r'File ".*/', 'File "', tail)  # no tmp paths
    return tail[:limit]


if __name__ == "__main__":
    from sandbox import run_tests
    from tasks import T
    files = {"solution.py": T["T5"]["buggy"],
             "test_visible.py": T["T5"]["visible"]}
    out = run_tests(files, ["test_visible.py"], 5.0)[0][2]
    h = head(out)
    print(f"full output: {len(out.splitlines())} lines, "
          f"{len(out):,} characters")
    print(f"head(): {len(h)} characters, holds the error: "
          f"{'AssertionError' in h}")
    print("  first line: " + h.splitlines()[0])
    print("  last line:  " + h.splitlines()[-1])
    c = compress(out)
    print(f"compress(): {len(c)} characters")
    print("\n".join("  " + l for l in c.splitlines()))
