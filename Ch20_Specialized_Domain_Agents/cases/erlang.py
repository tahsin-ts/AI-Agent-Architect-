"""Erlang C helpers shared by the case-study calculations (M/M/c queue)."""
import math

def erlang_c(a, n):
    """Probability that an arrival waits, offered load a Erlangs, n servers (n > a)."""
    if n <= a:
        return 1.0
    s = sum(a ** k / math.factorial(k) for k in range(n))
    top = a ** n / math.factorial(n) * n / (n - a)
    return top / (s + top)

def service_level(a, n, aht, t):
    """Share of calls answered within t (same unit as aht)."""
    if n <= a:
        return 0.0
    return 1 - erlang_c(a, n) * math.exp(-(n - a) * t / aht)

def staff_for(a, aht, t, target):
    n = int(a) + 1
    while service_level(a, n, aht, t) < target:
        n += 1
    return n
