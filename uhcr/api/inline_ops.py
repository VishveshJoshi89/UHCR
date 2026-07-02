"""Inline scalar operations that bypass JIT compilation overhead.

For trivial operations (add, multiply, etc.), the JIT overhead is larger than
the operation itself. These inline operations provide direct Python execution
without compilation, achieving sub-100ns performance.
"""

from typing import Union

Number = Union[int, float]


def inline_add(a: Number, b: Number) -> Number:
    """Inline addition - faster than JIT for single operations."""
    return a + b


def inline_sub(a: Number, b: Number) -> Number:
    """Inline subtraction - faster than JIT for single operations."""
    return a - b


def inline_mul(a: Number, b: Number) -> Number:
    """Inline multiplication - faster than JIT for single operations."""
    return a * b


def inline_div(a: Number, b: Number) -> Number:
    """Inline division - faster than JIT for single operations."""
    return a / b


def inline_mod(a: Number, b: Number) -> Number:
    """Inline modulo - faster than JIT for single operations."""
    return a % b


def inline_pow(a: Number, b: Number) -> Number:
    """Inline power - faster than JIT for single operations."""
    return a ** b


def inline_max(a: Number, b: Number) -> Number:
    """Inline max - faster than JIT for single operations."""
    return a if a > b else b


def inline_min(a: Number, b: Number) -> Number:
    """Inline min - faster than JIT for single operations."""
    return a if a < b else b


def inline_abs(a: Number) -> Number:
    """Inline absolute value - faster than JIT for single operations."""
    return a if a >= 0 else -a


def inline_clamp(x: Number, min_val: Number, max_val: Number) -> Number:
    """Inline clamp - faster than JIT for single operations."""
    return max_val if x > max_val else (min_val if x < min_val else x)


def inline_lerp(a: Number, b: Number, t: float) -> float:
    """Inline linear interpolation - faster than JIT for single operations."""
    return a + (b - a) * t


def inline_fused_multiply_add(a: Number, b: Number, c: Number) -> Number:
    """Inline FMA: a * b + c - faster than JIT for single operations."""
    return a * b + c


# Vectorized inline operations (batch processing without JIT overhead)
def inline_add_array(a: list, b: list) -> list:
    """Inline array addition using list comprehension."""
    return [x + y for x, y in zip(a, b)]


def inline_mul_array(a: list, b: list) -> list:
    """Inline array multiplication using list comprehension."""
    return [x * y for x, y in zip(a, b)]


def inline_scale_array(a: list, scalar: Number) -> list:
    """Inline array scaling."""
    return [x * scalar for x in a]


def inline_dot_product(a: list, b: list) -> Number:
    """Inline dot product."""
    return sum(x * y for x, y in zip(a, b))


# Optimized loop operations
def inline_sum_range(n: int) -> int:
    """Inline sum of range(n) - uses closed-form formula."""
    return n * (n - 1) // 2


def inline_sum_list(lst: list) -> Number:
    """Inline list sum."""
    return sum(lst)


def inline_product_list(lst: list) -> Number:
    """Inline list product."""
    result = 1
    for x in lst:
        result *= x
    return result


def inline_accumulate(start: Number, n: int, step: Number = 1) -> Number:
    """Inline accumulation: start + step * (0 + 1 + ... + (n-1))."""
    return start + step * (n * (n - 1) // 2)


# Comparison operations
def inline_eq(a: Number, b: Number) -> bool:
    """Inline equality check."""
    return a == b


def inline_ne(a: Number, b: Number) -> bool:
    """Inline inequality check."""
    return a != b


def inline_lt(a: Number, b: Number) -> bool:
    """Inline less than."""
    return a < b


def inline_le(a: Number, b: Number) -> bool:
    """Inline less than or equal."""
    return a <= b


def inline_gt(a: Number, b: Number) -> bool:
    """Inline greater than."""
    return a > b


def inline_ge(a: Number, b: Number) -> bool:
    """Inline greater than or equal."""
    return a >= b


# Bitwise operations
def inline_and(a: int, b: int) -> int:
    """Inline bitwise AND."""
    return a & b


def inline_or(a: int, b: int) -> int:
    """Inline bitwise OR."""
    return a | b


def inline_xor(a: int, b: int) -> int:
    """Inline bitwise XOR."""
    return a ^ b


def inline_not(a: int) -> int:
    """Inline bitwise NOT."""
    return ~a


def inline_shl(a: int, b: int) -> int:
    """Inline left shift."""
    return a << b


def inline_shr(a: int, b: int) -> int:
    """Inline right shift."""
    return a >> b
