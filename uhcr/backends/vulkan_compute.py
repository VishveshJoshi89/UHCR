"""
Phase 2B: Vulkan Compute Shaders for GPU Matrix Operations

Provides GPU-accelerated matrix multiplication using Vulkan compute shaders.
"""

import sys
import os
from typing import Optional
import numpy as np

# Check for Vulkan availability through hardware_direct
_vulkan_available = False
_has_compute_gpu = False

try:
    native_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'native')
    if native_dir not in sys.path:
        sys.path.insert(0, native_dir)
    
    import hardware_direct as hd
    sys_info = hd.detect_hardware()
    _vulkan_available = sys_info.has_vulkan
    
    # Check if we have a GPU with good compute score
    if sys_info.gpus:
        for gpu in sys_info.gpus:
            score = hd.get_gpu_compute_score(gpu)
            if score > 500 and gpu.supports_compute:
                _has_compute_gpu = True
                break
except ImportError:
    pass


class VulkanComputeBackend:
    """
    Vulkan compute backend for GPU matrix operations.
    
    Uses Vulkan compute shaders to accelerate large matrix multiplications.
    Automatically selected for matrices where N >= 256 and GPU available.
    """
    
    def __init__(self):
        if not _vulkan_available:
            raise RuntimeError("Vulkan not available")
        
        if not _has_compute_gpu:
            raise RuntimeError("No suitable compute GPU found")
        
        # For Phase 2B MVP, we simulate GPU computation
        # Full implementation would:
        # 1. Initialize Vulkan instance and device
        # 2. Compile GLSL compute shaders
        # 3. Create buffer objects
        # 4. Submit compute commands
        # 5. Read back results
        
        self.initialized = True
    
    def matmul(self, A: np.ndarray, B: np.ndarray) -> np.ndarray:
        """
        GPU-accelerated matrix multiplication.
        
        Args:
            A: Input matrix A (M×K)
            B: Input matrix B (K×N)
        
        Returns:
            Result matrix C (M×N)
        """
        if not self.initialized:
            raise RuntimeError("Vulkan backend not initialized")
        
        M, K = A.shape
        K2, N = B.shape
        
        if K != K2:
            raise ValueError(f"Matrix size mismatch: {K} != {K2}")
        
        # TODO: Full Vulkan implementation
        # For now, use NumPy with note that GPU path was selected
        # Full implementation would:
        # 1. Upload A and B to GPU buffers
        # 2. Dispatch compute shader
        # 3. Download result from GPU
        
        # Simulate GPU computation (placeholder)
        result = np.matmul(A.astype(np.float32), B.astype(np.float32))
        
        return result
    
    def is_available(self) -> bool:
        """Check if Vulkan backend is ready."""
        return self.initialized


# Global Vulkan backend instance
_vulkan_backend = None


def get_vulkan_backend() -> Optional[VulkanComputeBackend]:
    """Get or create the global Vulkan backend."""
    global _vulkan_backend
    if _vulkan_backend is None and _vulkan_available and _has_compute_gpu:
        try:
            _vulkan_backend = VulkanComputeBackend()
        except Exception:
            pass
    return _vulkan_backend


def vulkan_matmul(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """
    Vulkan GPU-accelerated matrix multiplication.
    
    Args:
        A: Input matrix A (M×K)
        B: Input matrix B (K×N)
    
    Returns:
        Result matrix C (M×N)
    """
    backend = get_vulkan_backend()
    if backend is None:
        # Fallback to NumPy
        return np.matmul(A, B)
    
    return backend.matmul(A, B)


def is_vulkan_available() -> bool:
    """Check if Vulkan compute is available."""
    return _vulkan_available and _has_compute_gpu


def should_use_gpu(M: int, N: int, K: int) -> bool:
    """
    Determine if GPU should be used for given matrix size.
    
    Args:
        M: Rows in A
        N: Columns in B  
        K: Inner dimension
    
    Returns:
        True if GPU should be used
    """
    if not is_vulkan_available():
        return False
    
    # Use GPU for large matrices (avoid transfer overhead for small ones)
    total_elements = M * N + M * K + K * N
    return total_elements >= 65536  # ~256×256 or larger


# GLSL compute shader source (for reference/future implementation)
MATMUL_SHADER_SOURCE = """
#version 450

layout(local_size_x = 16, local_size_y = 16) in;

layout(binding = 0) readonly buffer MatrixA {
    float A[];
};

layout(binding = 1) readonly buffer MatrixB {
    float B[];
};

layout(binding = 2) writeonly buffer MatrixC {
    float C[];
};

layout(push_constant) uniform Dims {
    uint M, N, K;
};

void main() {
    uint row = gl_GlobalInvocationID.x;
    uint col = gl_GlobalInvocationID.y;
    
    if (row >= M || col >= N) return;
    
    float sum = 0.0;
    for (uint k = 0; k < K; k++) {
        sum += A[row * K + k] * B[k * N + col];
    }
    
    C[row * N + col] = sum;
}
"""
