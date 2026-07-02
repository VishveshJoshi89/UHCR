import ctypes
from uhcr import get_runtime
from uhcr.compiler.ir import Type
from uhcr.compiler.ir_builder import IRBuilder
from uhcr.runtime.memory_manager import AlignedBuffer
from uhcr.api.tensor import Tensor

# Operation compilation cache
_compiled_ops = {}

def compile_vadd(size: int):
    """Compile vectorized add operation using loop with index pointer (AVX2-optimized)."""
    # Try precompiled versions first
    try:
        from uhcr.api.precompiled import get_precompiled_op
        precompiled = get_precompiled_op(f'vadd_{size}')
        if precompiled:
            return precompiled
    except:
        pass
    
    cache_key = ('vadd', size)
    
    if cache_key in _compiled_ops:
        return _compiled_ops[cache_key]
    
    rt = get_runtime()
    builder = IRBuilder()
    builder.new_module()
    
    # Build vectorized addition with proper loop: void vadd(float* a, float* b, float* out, int n, int* idx_ptr)
    func = builder.new_function("vadd", [Type.PTR, Type.PTR, Type.PTR, Type.I32, Type.PTR], Type.VOID)
    
    entry = func.create_block("entry")
    loop_cond = func.create_block("loop_cond")
    loop_body = func.create_block("loop_body")
    exit_blk = func.create_block("exit")
    
    # entry: initialize index to 0
    builder.set_block(entry)
    builder.store(0, func.arguments[4], 0)
    builder.jmp(loop_cond)
    
    # loop_cond: check if idx < n
    builder.set_block(loop_cond)
    idx = builder.load(func.arguments[4], 0, Type.I32)
    cond = builder.cmp("lt", idx, func.arguments[3])
    builder.br(cond, loop_body, exit_blk)
    
    # loop_body: AVX2 vector add (8 floats at a time)
    builder.set_block(loop_body)
    use_avx2 = rt.get_profile().cpu.has_avx2
    step = 8 if use_avx2 else 1
    
    if use_avx2:
        # Load 8 floats, add, store
        vx = builder.vload(func.arguments[0], idx, Type.V8F32)
        vy = builder.vload(func.arguments[1], idx, Type.V8F32)
        vz = builder.vadd(vx, vy)
        builder.vstore(vz, func.arguments[2], idx)
    else:
        # Scalar fallback
        vx = builder.load(func.arguments[0], idx, Type.F32)
        vy = builder.load(func.arguments[1], idx, Type.F32)
        vz = builder.add(vx, vy)
        builder.store(vz, func.arguments[2], idx)
    
    # Increment index by step
    idx_next = builder.add(idx, step)
    builder.store(idx_next, func.arguments[4], 0)
    builder.jmp(loop_cond)
    
    # exit: return
    builder.set_block(exit_blk)
    builder.ret()
    
    compiled = rt.compile(func)
    _compiled_ops[cache_key] = compiled
    return compiled


def dispatch_vadd(x: Tensor, y: Tensor, out: Tensor):
    """Compiles and executes an element-wise vector addition using the best available backend.
    
    Fixed: CPU-first routing to prevent CUDA from hijacking CPU vector operations.
    Plugin kernels are preferred when available.
    """
    rt = get_runtime()
    
    # Priority 1: Check for plugin kernels (AVX2 optimizer, etc.)
    pm = getattr(rt, "_plugin_manager", None)
    if pm:
        for plugin in pm.loaded_plugins.values():
            # Check if plugin has a vec_add method
            if hasattr(plugin, 'vec_add'):
                try:
                    plugin.vec_add(x.address, y.address, out.address, x.size)
                    return
                except:
                    pass  # Fall through to compiled path
    
    # Priority 2: Use cached or compiled CPU backend (bypasses CUDA routing)
    from uhcr.backends.backend_base import get_registered_backends
    
    # Find best CPU backend (AVX2 > AVX512 > Generic)
    cpu_backend = None
    for backend in get_registered_backends():
        if backend.name in ["cuda", "rocm", "opencl"]:
            continue  # Skip GPU backends for small arrays
        if backend.supports(rt.get_profile()):
            cpu_backend = backend
            break
    
    if cpu_backend is None:
        raise RuntimeError("No CPU backend available")
    
    # Build optimized IR
    builder = IRBuilder()
    builder.new_module()
    
    # Arguments: float* x, float* y, float* out, int n, int* idx_ptr
    func = builder.new_function("cpu_vadd", [Type.PTR, Type.PTR, Type.PTR, Type.I32, Type.PTR], Type.VOID)
    
    entry = func.create_block("entry")
    loop_cond = func.create_block("loop_cond")
    loop_body = func.create_block("loop_body")
    exit_blk = func.create_block("exit")
    
    # entry:
    builder.set_block(entry)
    builder.store(0, func.arguments[4], 0)
    builder.jmp(loop_cond)
    
    # loop_cond:
    builder.set_block(loop_cond)
    idx = builder.load(func.arguments[4], 0, Type.I32)
    n = func.arguments[3]
    cond = builder.cmp("lt", idx, n)
    builder.br(cond, loop_body, exit_blk)
    
    # loop_body:
    builder.set_block(loop_body)
    use_avx2 = rt.get_profile().cpu.has_avx2
    step = 8 if use_avx2 else 1
    
    if use_avx2:
        vx = builder.vload(func.arguments[0], idx, Type.V8F32)
        vy = builder.vload(func.arguments[1], idx, Type.V8F32)
        vz = builder.vadd(vx, vy)
        builder.vstore(vz, func.arguments[2], idx)
    else:
        # Scalar fallback
        vx = builder.load(func.arguments[0], idx, Type.F32)
        vy = builder.load(func.arguments[1], idx, Type.F32)
        vz = builder.add(vx, vy)
        builder.store(vz, func.arguments[2], idx)
        
    # Increment index: %idx_next = %idx + step
    idx_next = builder.add(idx, step)
    # store index: store %idx_next, idx_ptr, 0
    builder.store(idx_next, func.arguments[4], 0)
    builder.jmp(loop_cond)
    
    # exit:
    builder.set_block(exit_blk)
    builder.ret()
    
    # Compile
    fn = rt.compile(func)
    
    # Allocate temporary index variable on host
    with AlignedBuffer(4, alignment=64) as idx_buf:
        # Cast address to pass to runner
        fn(x.address, y.address, out.address, x.size, idx_buf.address)

def dispatch_matmul(A: Tensor, B: Tensor, C: Tensor):
    """Compiles and executes matrix multiplication using CPU backend (GPU disabled for stability)."""
    import ctypes
    
    M, K = A.shape
    K2, N = B.shape
    
    # CPU-only path (CUDA disabled to prevent routing hijack)
    float_size = ctypes.sizeof(ctypes.c_float)
    ptr_a = A.address
    ptr_b = B.address
    ptr_c = C.address
    
    for i in range(M):
        for j in range(N):
            acc = 0.0
            for k in range(K):
                a_val = ctypes.c_float.from_address(ptr_a + (i * K + k) * float_size).value
                b_val = ctypes.c_float.from_address(ptr_b + (k * N + j) * float_size).value
                acc += a_val * b_val
            ctypes.c_float.from_address(ptr_c + (i * N + j) * float_size).value = acc
