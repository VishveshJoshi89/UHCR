import hashlib
import threading
from typing import Callable, Dict
from uhcr.hardware.platform_info import detect_platform, HardwareProfile
from uhcr.backends.backend_selector import select_backend
from uhcr.compiler.ir import Function

class UHCRRuntime:
    """The central orchestrator of the Universal Hardware-Aware Compute Runtime."""
    def __init__(self):
        self.profile: HardwareProfile = detect_platform()
        self._cache: Dict[str, Callable] = {}
        self._cache_lock = threading.Lock()
        self._backend_cache = None  # Cache selected backend
        self._backend_map: Dict[str, any] = {}  # Backend cache by type
        self.optimize = True  # Enable IR optimization by default
        self._fast_cache: Dict[int, Callable] = {}  # Ultra-fast ID-based cache

    def get_profile(self) -> HardwareProfile:
        """Returns the detected hardware profile of the host system."""
        return self.profile

    def compile(self, func: Function) -> Callable:
        """Compiles the function using the best available backend and caches the result."""
        # Ultra-fast path: Check ID-based cache (for hot functions)
        func_id = id(func)
        cached = self._fast_cache.get(func_id)
        if cached is not None:
            return cached
        
        # Fast path: name-based cache without lock
        cache_key = f"{func.name}-{func_id}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            self._fast_cache[func_id] = cached  # Promote to fast cache
            return cached
        
        with self._cache_lock:
            # Double-check after acquiring lock
            if cache_key in self._cache:
                cached = self._cache[cache_key]
                self._fast_cache[func_id] = cached
                return cached
            
            # Run optimization passes if enabled
            if self.optimize:
                from uhcr.compiler.passes import run_default_passes
                func = run_default_passes(func)
            
            # Select compatible backend based on function requirements
            backend = self._select_backend_for(func)
            
            # Compile using selected backend
            compiled_fn = backend.compile(func)
            
            # Cache it in both caches
            self._cache[cache_key] = compiled_fn
            self._fast_cache[func_id] = compiled_fn
            return compiled_fn

    def _select_backend_for(self, func: Function):
        """Select the best backend for a specific function based on its IR content."""
        from uhcr.compiler.ir import Opcode, Type
        
        # Analyze what the function needs
        needs_gpu = False
        backend_key = "cpu"  # Default
        
        for block in func.blocks:
            for inst in block.instructions:
                # Only route to CUDA if the function uses GPU-friendly operations
                # with pointer arguments (tensor data)
                if inst.opcode in (Opcode.MATMUL,) and any(
                    a.type == Type.PTR for a in func.arguments
                ):
                    needs_gpu = True
                    backend_key = "gpu"
                    break
                elif inst.opcode in (Opcode.VADD, Opcode.VSUB, Opcode.VMUL, Opcode.VDIV, Opcode.VFMADD):
                    if any(a.type == Type.PTR for a in func.arguments):
                        needs_gpu = True
                        backend_key = "gpu"
                        break
        
        # Check cached backend for this type
        if backend_key in self._backend_map:
            return self._backend_map[backend_key]
        
        # Select and cache backend
        if needs_gpu and self.profile.gpu.cuda_available:
            backend = select_backend(self.profile)
            self._backend_map["gpu"] = backend
            return backend
        
        # For scalar/non-GPU functions, skip CUDA and use CPU backends
        from uhcr.backends.backend_base import get_registered_backends
        backends = get_registered_backends()
        for backend in backends:
            if backend.name == "cuda":
                continue  # Skip CUDA for scalar functions
            if backend.supports(self.profile):
                self._backend_map["cpu"] = backend
                return backend
        
        # Fallback
        backend = select_backend(self.profile)
        self._backend_map[backend_key] = backend
        return backend

    @staticmethod
    def _hash_function(func: Function) -> str:
        """Produces a structural hash of the IR function for cache keying."""
        import hashlib
        h = hashlib.md5()
        h.update(func.name.encode())
        h.update(func.return_type.value.encode())
        for arg in func.arguments:
            h.update(arg.type.value.encode())
        for block in func.blocks:
            h.update(block.label.encode())
            for inst in block.instructions:
                h.update(inst.opcode.value.encode())
                h.update(inst.type.value.encode())
        return h.hexdigest()[:12]

    def clear_cache(self):
        """Clears all compiled function caches."""
        with self._cache_lock:
            # If any native compilation wrapper holds executable memory pointers,
            # letting python garbage-collect the wrappers will free the executable memory.
            self._cache.clear()
            self._fast_cache.clear()
            self._backend_map.clear()
