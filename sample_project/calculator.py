"""
Basic calculator module.
Contains intentional bugs for demo/testing purposes.
"""


def add(a, b):
    """Add two numbers."""
    return a + b


def subtract(a, b):
    """Subtract b from a."""
    return a - b


def multiply(a, b):
    """Multiply two numbers.

    BUG: uses range(1, b) instead of range(b) — result is off by one factor of `a`.
    e.g. multiply(3, 4) returns 9 instead of 12.
    """
    result = 0
    for _ in range(1, b):          # BUG: should be range(b)
        result += a
    return result


def divide(a, b):
    """Divide a by b.

    BUG: no guard against b == 0 → raises ZeroDivisionError at runtime.
    """
    return a / b                   # BUG: missing `if b == 0: raise ValueError(...)`


def power(base, exp):
    """Return base raised to the power exp (non-negative integers)."""
    if exp == 0:
        return 1
    result = base
    for _ in range(exp - 1):
        result *= base
    return result


def factorial(n):
    """Return n! recursively.

    BUG: no guard for negative n → infinite recursion / RecursionError.
    """
    if n == 0:
        return 1
    return n * factorial(n - 1)   # BUG: negative n never terminates


def percentage(value, total):
    """Return what percentage `value` is of `total`.

    BUG: no guard for total == 0 → ZeroDivisionError.
    """
    return (value / total) * 100  # BUG: missing zero check
