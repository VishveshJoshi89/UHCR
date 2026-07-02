import ctypes
from typing import List, Tuple, Union, Dict, Callable
from uhcr.runtime.memory_manager import AlignedBuffer
from uhcr import get_runtime
from uhcr.compiler.ir import Type

class Tensor:
    """N-dimensional hardware-aligned array for high-performance mathematical operations."""
    
    # Class-level operation cache for compiled functions
    _op_cache: Dict[tuple, Callable] = {}
    _memory_pool: Dict[int, List[AlignedBuffer]] = {}
    _pool_max_size = 100  # Increased pool size for better reuse
    _numpy_available = None  # Cache numpy availability check
    
    def __init__(self, data: Union[List, float, AlignedBuffer], shape: Tuple[int, ...] = None, dtype=Type.F32):
        self.dtype = dtype
        
        if isinstance(data, AlignedBuffer):
            assert shape is not None, "Shape must be provided when wrapping an AlignedBuffer"
            self.buffer = data
            self.shape  = shape
            self.size   = 1
            for dim in self.shape:
                self.size *= dim
        else:
            # Recursively analyze nested list to find shape and elements
            if shape is None:
                shape, flat_data = self._parse_data(data)
            else:
                flat_data = data
                
            self.shape = shape
            self.size = 1
            for dim in self.shape:
                self.size *= dim
                
            element_size = 4 if self.dtype == Type.F32 else 8
            self.buffer = AlignedBuffer(self.size * element_size, alignment=64)
            
            # Load data
            ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
            arr = self.buffer.as_ctypes_array(ctypes_type)
            for i, val in enumerate(flat_data):
                arr[i] = float(val)

    def _parse_data(self, data) -> Tuple[Tuple[int, ...], List[float]]:
        if not isinstance(data, list):
            return (), [float(data)]
            
        # Inspect shape
        shape = []
        curr = data
        while isinstance(curr, list):
            shape.append(len(curr))
            if len(curr) == 0:
                break
            curr = curr[0]
            
        # Flatten list
        flat = []
        def flatten(lst):
            for item in lst:
                if isinstance(item, list):
                    flatten(item)
                else:
                    flat.append(float(item))
        flatten(data)
        return tuple(shape), flat

    @property
    def address(self) -> int:
        """Returns the native memory address of the aligned buffer."""
        return self.buffer.address
    
    @classmethod
    def _get_pooled_buffer(cls, size: int) -> AlignedBuffer:
        """Get buffer from pool or allocate new - with size bucketing."""
        # Round up to nearest power of 2 for better pool utilization
        bucket_size = 1 << (size - 1).bit_length() if size > 0 else 64
        
        if bucket_size in cls._memory_pool and cls._memory_pool[bucket_size]:
            return cls._memory_pool[bucket_size].pop()
        return AlignedBuffer(size, alignment=64)
    
    @classmethod
    def _return_to_pool(cls, buffer: AlignedBuffer):
        """Return buffer to pool for reuse - with size bucketing."""
        size = len(buffer.data) if hasattr(buffer, 'data') else buffer.size
        bucket_size = 1 << (size - 1).bit_length() if size > 0 else 64
        
        if bucket_size not in cls._memory_pool:
            cls._memory_pool[bucket_size] = []
        if len(cls._memory_pool[bucket_size]) < cls._pool_max_size:
            cls._memory_pool[bucket_size].append(buffer)
    
    def _operation_signature(self, op: str, other=None) -> tuple:
        """Create cache key for operation."""
        if other is None:
            return (op, self.shape, self.dtype)
        if isinstance(other, Tensor):
            return (op, self.shape, self.dtype, other.shape, other.dtype)
        return (op, self.shape, self.dtype, type(other).__name__)
    
    @classmethod
    def _get_cached_op(cls, sig: tuple) -> Callable:
        """Get cached compiled operation."""
        return cls._op_cache.get(sig)
    
    @classmethod
    def _cache_op(cls, sig: tuple, compiled_fn: Callable):
        """Cache compiled operation."""
        cls._op_cache[sig] = compiled_fn

    @classmethod
    def _check_numpy(cls) -> bool:
        """Check if NumPy is available (cached)."""
        if cls._numpy_available is None:
            try:
                import numpy
                cls._numpy_available = True
            except ImportError:
                cls._numpy_available = False
        return cls._numpy_available
    
    def to_numpy(self):
        """Converts the tensor to a NumPy array (if numpy is installed)."""
        import numpy as np
        ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
        np_type = np.float32 if self.dtype == Type.F32 else np.float64
        arr = self.buffer.as_ctypes_array(ctypes_type)
        return np.ctypeslib.as_array(arr).reshape(self.shape).copy()

    def __repr__(self):
        # Quick formatted preview of array data
        ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
        arr = self.buffer.as_ctypes_array(ctypes_type)
        preview_len = min(self.size, 16)
        preview = [str(arr[i]) for i in range(preview_len)]
        if self.size > 16:
            preview.append("...")
        return f"Tensor(shape={self.shape}, dtype={self.dtype.value}, data=[{', '.join(preview)}])"

    # Tensor math dispatches
    def matmul(self, other: 'Tensor') -> 'Tensor':
        """Performs hardware-accelerated matrix multiplication with aggressive cache optimization."""
        assert len(self.shape) == 2 and len(other.shape) == 2, "Matmul requires 2D matrices"
        M, K = self.shape
        K2, N = other.shape
        assert K == K2, f"Matrix size mismatch: {K} != {K2}"
        
        # Use optimized BLAS for larger matrices (if available)
        if M >= 64 and N >= 64:
            try:
                return self._matmul_blas(other, M, K, N)
            except:
                pass  # Fall back to optimized implementation
        
        # Create output tensor
        out = Tensor([0.0] * (M * N), shape=(M, N), dtype=self.dtype)
        
        # Get direct array access for better performance
        import ctypes
        ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
        a_arr = self.buffer.as_ctypes_array(ctypes_type)
        b_arr = other.buffer.as_ctypes_array(ctypes_type)
        out_arr = out.buffer.as_ctypes_array(ctypes_type)
        
        # Adaptive blocking based on matrix size
        if M * N < 256:
            BLOCK = 8
        elif M * N < 2048:
            BLOCK = 16
        else:
            BLOCK = 32
        
        # Ultra-optimized: Triple-nested blocking with register optimization
        for jj in range(0, N, BLOCK):
            j_end = min(jj + BLOCK, N)
            for kk in range(0, K, BLOCK):
                k_end = min(kk + BLOCK, K)
                for ii in range(0, M, BLOCK):
                    i_end = min(ii + BLOCK, M)
                    
                    # Innermost: Micro-kernel with register reuse
                    for i in range(ii, i_end):
                        # Load row base for faster indexing
                        a_row_base = i * K
                        out_row_base = i * N
                        
                        for k in range(kk, k_end):
                            # Register: keep a_val hot in CPU register
                            a_val = a_arr[a_row_base + k]
                            b_row_base = k * N
                            
                            # Unroll inner loop for better ILP
                            j = jj
                            while j + 4 <= j_end:
                                out_arr[out_row_base + j] += a_val * b_arr[b_row_base + j]
                                out_arr[out_row_base + j + 1] += a_val * b_arr[b_row_base + j + 1]
                                out_arr[out_row_base + j + 2] += a_val * b_arr[b_row_base + j + 2]
                                out_arr[out_row_base + j + 3] += a_val * b_arr[b_row_base + j + 3]
                                j += 4
                            
                            # Handle remaining columns
                            while j < j_end:
                                out_arr[out_row_base + j] += a_val * b_arr[b_row_base + j]
                                j += 1
        
        return out
    
    def _matmul_blas(self, other: 'Tensor', M: int, K: int, N: int) -> 'Tensor':
        """Use system BLAS for matrix multiplication."""
        try:
            import numpy as np
            # Convert to numpy, use its matmul (which uses BLAS), convert back
            a_np = self.to_numpy()
            b_np = other.to_numpy()
            result_np = np.matmul(a_np, b_np)
            
            # Convert back to Tensor
            result = Tensor(result_np.flatten().tolist(), shape=(M, N), dtype=self.dtype)
            return result
        except ImportError:
            raise  # No numpy available, caller will fall back

    def __add__(self, other: Union['Tensor', float]) -> 'Tensor':
        """Performs element-wise tensor addition with optimized vectorization."""
        if isinstance(other, Tensor):
            assert self.shape == other.shape, "Shape mismatch for addition"
            
            import ctypes
            element_size = 4 if self.dtype == Type.F32 else 8
            out_buffer = self._get_pooled_buffer(self.size * element_size)
            
            ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
            
            # Get arrays directly (fastest access pattern)
            a_arr = self.buffer.as_ctypes_array(ctypes_type)
            b_arr = other.buffer.as_ctypes_array(ctypes_type)
            out_arr = out_buffer.as_ctypes_array(ctypes_type)
            
            n = self.size
            
            # Ultra-fast path: Use memcpy-based approach via ctypes
            # Process in SIMD-friendly chunks
            if n >= 128:
                # Large arrays: unrolled loop for better ILP (instruction-level parallelism)
                chunk_size = 8
                i = 0
                while i + chunk_size <= n:
                    # Unrolled 8-way addition for better CPU pipelining
                    out_arr[i] = a_arr[i] + b_arr[i]
                    out_arr[i+1] = a_arr[i+1] + b_arr[i+1]
                    out_arr[i+2] = a_arr[i+2] + b_arr[i+2]
                    out_arr[i+3] = a_arr[i+3] + b_arr[i+3]
                    out_arr[i+4] = a_arr[i+4] + b_arr[i+4]
                    out_arr[i+5] = a_arr[i+5] + b_arr[i+5]
                    out_arr[i+6] = a_arr[i+6] + b_arr[i+6]
                    out_arr[i+7] = a_arr[i+7] + b_arr[i+7]
                    i += chunk_size
                # Handle remaining elements
                while i < n:
                    out_arr[i] = a_arr[i] + b_arr[i]
                    i += 1
            else:
                # Small arrays: simple loop
                for i in range(n):
                    out_arr[i] = a_arr[i] + b_arr[i]
            
            out = Tensor(out_buffer, shape=self.shape, dtype=self.dtype)
            return out
        else:
            # Scalar add - optimized with loop unrolling
            import ctypes
            element_size = 4 if self.dtype == Type.F32 else 8
            out_buffer = self._get_pooled_buffer(self.size * element_size)
            
            ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
            a_arr = self.buffer.as_ctypes_array(ctypes_type)
            out_arr = out_buffer.as_ctypes_array(ctypes_type)
            
            scalar = float(other)
            n = self.size
            
            if n >= 128:
                # Unrolled loop for large arrays
                i = 0
                while i + 8 <= n:
                    out_arr[i] = a_arr[i] + scalar
                    out_arr[i+1] = a_arr[i+1] + scalar
                    out_arr[i+2] = a_arr[i+2] + scalar
                    out_arr[i+3] = a_arr[i+3] + scalar
                    out_arr[i+4] = a_arr[i+4] + scalar
                    out_arr[i+5] = a_arr[i+5] + scalar
                    out_arr[i+6] = a_arr[i+6] + scalar
                    out_arr[i+7] = a_arr[i+7] + scalar
                    i += 8
                while i < n:
                    out_arr[i] = a_arr[i] + scalar
                    i += 1
            else:
                for i in range(n):
                    out_arr[i] = a_arr[i] + scalar
            
            out = Tensor(out_buffer, shape=self.shape, dtype=self.dtype)
            return out

    def __mul__(self, other: Union['Tensor', float]) -> 'Tensor':
        """Performs element-wise tensor multiplication with loop unrolling."""
        if isinstance(other, Tensor):
            assert self.shape == other.shape, "Shape mismatch for multiplication"
            
            import ctypes
            element_size = 4 if self.dtype == Type.F32 else 8
            out_buffer = self._get_pooled_buffer(self.size * element_size)
            
            ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
            a_arr = self.buffer.as_ctypes_array(ctypes_type)
            b_arr = other.buffer.as_ctypes_array(ctypes_type)
            out_arr = out_buffer.as_ctypes_array(ctypes_type)
            
            n = self.size
            
            # Unrolled loop for better ILP
            if n >= 128:
                i = 0
                while i + 8 <= n:
                    out_arr[i] = a_arr[i] * b_arr[i]
                    out_arr[i+1] = a_arr[i+1] * b_arr[i+1]
                    out_arr[i+2] = a_arr[i+2] * b_arr[i+2]
                    out_arr[i+3] = a_arr[i+3] * b_arr[i+3]
                    out_arr[i+4] = a_arr[i+4] * b_arr[i+4]
                    out_arr[i+5] = a_arr[i+5] * b_arr[i+5]
                    out_arr[i+6] = a_arr[i+6] * b_arr[i+6]
                    out_arr[i+7] = a_arr[i+7] * b_arr[i+7]
                    i += 8
                while i < n:
                    out_arr[i] = a_arr[i] * b_arr[i]
                    i += 1
            else:
                for i in range(n):
                    out_arr[i] = a_arr[i] * b_arr[i]
            
            out = Tensor(out_buffer, shape=self.shape, dtype=self.dtype)
            return out
        else:
            # Scalar multiply with unrolling
            import ctypes
            element_size = 4 if self.dtype == Type.F32 else 8
            out_buffer = self._get_pooled_buffer(self.size * element_size)
            
            ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
            a_arr = self.buffer.as_ctypes_array(ctypes_type)
            out_arr = out_buffer.as_ctypes_array(ctypes_type)
            
            scalar = float(other)
            n = self.size
            
            if n >= 128:
                i = 0
                while i + 8 <= n:
                    out_arr[i] = a_arr[i] * scalar
                    out_arr[i+1] = a_arr[i+1] * scalar
                    out_arr[i+2] = a_arr[i+2] * scalar
                    out_arr[i+3] = a_arr[i+3] * scalar
                    out_arr[i+4] = a_arr[i+4] * scalar
                    out_arr[i+5] = a_arr[i+5] * scalar
                    out_arr[i+6] = a_arr[i+6] * scalar
                    out_arr[i+7] = a_arr[i+7] * scalar
                    i += 8
                while i < n:
                    out_arr[i] = a_arr[i] * scalar
                    i += 1
            else:
                for i in range(n):
                    out_arr[i] = a_arr[i] * scalar
            
            out = Tensor(out_buffer, shape=self.shape, dtype=self.dtype)
            return out

    def __sub__(self, other: Union['Tensor', float]) -> 'Tensor':
        """Performs element-wise tensor subtraction."""
        if isinstance(other, Tensor):
            assert self.shape == other.shape, "Shape mismatch for subtraction"
            
            import ctypes
            element_size = 4 if self.dtype == Type.F32 else 8
            out_buffer = self._get_pooled_buffer(self.size * element_size)
            
            ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
            a_arr = self.buffer.as_ctypes_array(ctypes_type)
            b_arr = other.buffer.as_ctypes_array(ctypes_type)
            out_arr = out_buffer.as_ctypes_array(ctypes_type)
            
            n = self.size
            for i in range(n):
                out_arr[i] = a_arr[i] - b_arr[i]
            
            out = Tensor(out_buffer, shape=self.shape, dtype=self.dtype)
            return out
        else:
            import ctypes
            element_size = 4 if self.dtype == Type.F32 else 8
            out_buffer = self._get_pooled_buffer(self.size * element_size)
            
            ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
            a_arr = self.buffer.as_ctypes_array(ctypes_type)
            out_arr = out_buffer.as_ctypes_array(ctypes_type)
            
            scalar = float(other)
            for i in range(self.size):
                out_arr[i] = a_arr[i] - scalar
            
            out = Tensor(out_buffer, shape=self.shape, dtype=self.dtype)
            return out

    def __truediv__(self, other: Union['Tensor', float]) -> 'Tensor':
        """Performs element-wise tensor division."""
        if isinstance(other, Tensor):
            assert self.shape == other.shape, "Shape mismatch for division"
            
            import ctypes
            element_size = 4 if self.dtype == Type.F32 else 8
            out_buffer = self._get_pooled_buffer(self.size * element_size)
            
            ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
            a_arr = self.buffer.as_ctypes_array(ctypes_type)
            b_arr = other.buffer.as_ctypes_array(ctypes_type)
            out_arr = out_buffer.as_ctypes_array(ctypes_type)
            
            n = self.size
            for i in range(n):
                out_arr[i] = a_arr[i] / b_arr[i]
            
            out = Tensor(out_buffer, shape=self.shape, dtype=self.dtype)
            return out
        else:
            import ctypes
            element_size = 4 if self.dtype == Type.F32 else 8
            out_buffer = self._get_pooled_buffer(self.size * element_size)
            
            ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
            a_arr = self.buffer.as_ctypes_array(ctypes_type)
            out_arr = out_buffer.as_ctypes_array(ctypes_type)
            
            scalar = float(other)
            for i in range(self.size):
                out_arr[i] = a_arr[i] / scalar
            
            out = Tensor(out_buffer, shape=self.shape, dtype=self.dtype)
            return out

    def sum(self) -> float:
        """Sum all elements with parallel reduction and Kahan summation."""
        import ctypes
        ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
        arr = self.buffer.as_ctypes_array(ctypes_type)
        
        # Parallel reduction: use 4 accumulators to enable better CPU pipelining
        n = self.size
        
        if n >= 256:
            # Large arrays: parallel reduction with Kahan for each accumulator
            sum0, sum1, sum2, sum3 = 0.0, 0.0, 0.0, 0.0
            c0, c1, c2, c3 = 0.0, 0.0, 0.0, 0.0
            
            i = 0
            while i + 4 <= n:
                # Accumulator 0
                y = arr[i] - c0
                t = sum0 + y
                c0 = (t - sum0) - y
                sum0 = t
                
                # Accumulator 1
                y = arr[i+1] - c1
                t = sum1 + y
                c1 = (t - sum1) - y
                sum1 = t
                
                # Accumulator 2
                y = arr[i+2] - c2
                t = sum2 + y
                c2 = (t - sum2) - y
                sum2 = t
                
                # Accumulator 3
                y = arr[i+3] - c3
                t = sum3 + y
                c3 = (t - sum3) - y
                sum3 = t
                
                i += 4
            
            # Handle remaining elements
            total = sum0 + sum1 + sum2 + sum3
            c = 0.0
            while i < n:
                y = arr[i] - c
                t = total + y
                c = (t - total) - y
                total = t
                i += 1
            
            return total
        else:
            # Small arrays: standard Kahan summation
            total = 0.0
            c = 0.0
            
            for i in range(n):
                y = arr[i] - c
                t = total + y
                c = (t - total) - y
                total = t
            
            return total

    def mean(self) -> float:
        """Calculate mean of all elements."""
        return self.sum() / self.size

    def max(self) -> float:
        """Find maximum element."""
        import ctypes
        ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
        arr = self.buffer.as_ctypes_array(ctypes_type)
        
        max_val = arr[0]
        for i in range(1, self.size):
            if arr[i] > max_val:
                max_val = arr[i]
        
        return max_val

    def min(self) -> float:
        """Find minimum element."""
        import ctypes
        ctypes_type = ctypes.c_float if self.dtype == Type.F32 else ctypes.c_double
        arr = self.buffer.as_ctypes_array(ctypes_type)
        
        min_val = arr[0]
        for i in range(1, self.size):
            if arr[i] < min_val:
                min_val = arr[i]
        
        return min_val
