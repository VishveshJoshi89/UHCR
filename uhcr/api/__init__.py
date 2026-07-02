"""Developer-facing API — Tensor, operations, high-level interface."""

from uhcr.api.tensor import Tensor
from uhcr.api.ops import compile_vadd, dispatch_vadd, dispatch_matmul
from uhcr.api.inline_ops import (
    inline_add, inline_sub, inline_mul, inline_div,
    inline_max, inline_min, inline_abs,
    inline_fused_multiply_add, inline_dot_product
)

__all__ = [
    'Tensor',
    'compile_vadd',
    'dispatch_vadd', 
    'dispatch_matmul',
    'inline_add',
    'inline_sub',
    'inline_mul',
    'inline_div',
    'inline_max',
    'inline_min',
    'inline_abs',
    'inline_fused_multiply_add',
    'inline_dot_product',
]
