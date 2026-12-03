#!/usr/bin/env python3
"""
Build script for hardware_direct module
Compiles C++ code with pybind11 bindings
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def check_dependencies():
    """Check if required build tools are available."""
    required = {
        'cmake': 'CMake',
        'g++': 'GCC C++ compiler (or clang++)',
    }
    
    missing = []
    for cmd, name in required.items():
        if not shutil.which(cmd) and not shutil.which(cmd.replace('g++', 'clang++')):
            missing.append(name)
    
    if missing:
        print("ERROR: Missing required build tools:")
        for tool in missing:
            print(f"  - {tool}")
        print("\nInstall with:")
        print("  Ubuntu/Debian: sudo apt install build-essential cmake python3-dev")
        print("  macOS: brew install cmake")
        print("  Windows: Install Visual Studio with C++ tools")
        return False
    
    return True

def install_pybind11():
    """Check if pybind11 is available."""
    try:
        import pybind11
        print(f"✓ pybind11 found: {pybind11.__version__}")
        return True
    except ImportError:
        # Check for system pybind11
        result = subprocess.run(['dpkg', '-l', 'pybind11-dev'], 
                              capture_output=True, text=True)
        if result.returncode == 0 and 'pybind11-dev' in result.stdout:
            print("✓ pybind11 found (system package)")
            return True
        print("✗ pybind11 not found")
        print("Install with: sudo apt install python3-pybind11 pybind11-dev")
        return False

def build_module():
    """Build the hardware_direct module."""
    # Get paths
    script_dir = Path(__file__).parent
    build_dir = script_dir / 'build_hardware'
    
    # Create build directory
    build_dir.mkdir(exist_ok=True)
    os.chdir(build_dir)
    
    print("\n" + "="*70)
    print("  Building UHCR Hardware Direct Module")
    print("="*70)
    
    # Run CMake
    print("\n[1/3] Configuring with CMake...")
    cmake_cmd = [
        'cmake',
        '..',
        '-DCMAKE_BUILD_TYPE=Release',
    ]
    
    result = subprocess.run(cmake_cmd)
    if result.returncode != 0:
        print("\n✗ CMake configuration failed")
        return False
    
    # Build
    print("\n[2/3] Building...")
    build_cmd = ['cmake', '--build', '.', '--config', 'Release']
    
    result = subprocess.run(build_cmd)
    if result.returncode != 0:
        print("\n✗ Build failed")
        return False
    
    # Find the built module
    print("\n[3/3] Installing...")
    
    # Find .so/.dylib/.pyd file
    built_files = []
    for ext in ['.so', '.dylib', '.pyd']:
        built_files.extend(build_dir.glob(f'**/*hardware_direct*{ext}'))
    
    if not built_files:
        print("✗ Could not find built module")
        return False
    
    # Copy to parent directory
    module_file = built_files[0]
    dest = script_dir / module_file.name
    shutil.copy2(module_file, dest)
    
    print(f"\n✓ Module built successfully: {dest}")
    print(f"  Size: {dest.stat().st_size / 1024:.1f} KB")
    
    return True

def test_module():
    """Test the built module."""
    print("\n" + "="*70)
    print("  Testing Hardware Direct Module")
    print("="*70 + "\n")
    
    try:
        # Add parent directory to path
        script_dir = Path(__file__).parent
        sys.path.insert(0, str(script_dir))
        
        import hardware_direct as hd
        
        print("Detecting hardware...")
        sys_info = hd.detect_hardware()
        
        print("\n" + "-"*70)
        print("  CPU Information")
        print("-"*70)
        cpu = sys_info.cpu
        print(f"Brand:          {cpu.brand}")
        print(f"Vendor:         {cpu.vendor}")
        print(f"Family/Model:   {cpu.family}/{cpu.model}")
        print(f"Cores:          {cpu.physical_cores} physical, {cpu.logical_cores} logical")
        print(f"Cache Line:     {cpu.cache_line_size} bytes")
        print(f"L1 Cache:       {cpu.l1_cache_kb} KB")
        print(f"L2 Cache:       {cpu.l2_cache_kb} KB")
        print(f"L3 Cache:       {cpu.l3_cache_kb} KB")
        
        print("\nSIMD Features:")
        features = []
        if cpu.has_sse2: features.append("SSE2")
        if cpu.has_sse3: features.append("SSE3")
        if cpu.has_ssse3: features.append("SSSE3")
        if cpu.has_sse41: features.append("SSE4.1")
        if cpu.has_sse42: features.append("SSE4.2")
        if cpu.has_avx: features.append("AVX")
        if cpu.has_avx2: features.append("AVX2")
        if cpu.has_avx512f: features.append("AVX-512F")
        if cpu.has_fma3: features.append("FMA3")
        if cpu.has_amx_tile: features.append("AMX-TILE")
        print(f"  {', '.join(features) if features else 'None detected'}")
        
        print("\n" + "-"*70)
        print("  GPU Information")
        print("-"*70)
        
        # Check Vulkan
        has_vulkan = hd.has_vulkan_support()
        print(f"Vulkan:         {'Available' if has_vulkan else 'Not available'}")
        
        gpus = sys_info.gpus
        if gpus:
            print(f"GPUs Found:     {len(gpus)}")
            for i, gpu in enumerate(gpus, 1):
                print(f"\n  GPU #{i}: {gpu.name}")
                print(f"    Vendor:     {gpu.vendor}")
                print(f"    VRAM:       {gpu.vram_bytes / (1024**3):.2f} GB")
                print(f"    Type:       {'Discrete' if gpu.is_discrete else 'Integrated'}")
                print(f"    Compute:    {'✓' if gpu.supports_compute else '✗'}")
        else:
            print("GPUs Found:     None")
            if not has_vulkan:
                print("  (Install Vulkan SDK to enable GPU detection)")
        
        print("\n" + "-"*70)
        print("  Memory Information")
        print("-"*70)
        mem = sys_info.memory
        print(f"Total:          {mem.total_bytes / (1024**3):.2f} GB")
        print(f"Available:      {mem.available_bytes / (1024**3):.2f} GB")
        print(f"NUMA Nodes:     {mem.numa_nodes}")
        print(f"Page Size:      {mem.page_size_bytes} bytes")
        print(f"Type:           {mem.type}")
        print(f"Speed:          {mem.speed_mhz} MHz" if mem.speed_mhz > 0 else "Speed:          Unknown (no root)")
        
        print("\n" + "-"*70)
        print("  System Information")
        print("-"*70)
        print(f"OS:             {sys_info.os}")
        if sys_info.kernel:
            print(f"Kernel:         {sys_info.kernel[:60]}...")
        
        # Get optimal backend
        backend = hd.get_optimal_backend(sys_info)
        print(f"\nOptimal Backend: {backend}")
        
        if backend.startswith('gpu_'):
            print("  → GPU compute will be used")
        elif backend == 'cpu_avx512':
            print("  → AVX-512 (16 floats/instruction)")
        elif backend == 'cpu_avx2':
            print("  → AVX2 (8 floats/instruction)")
        
        print("\n" + "="*70)
        print("  ✓ Hardware detection working correctly!")
        print("  ✓ No root permissions required!")
        if has_vulkan and gpus:
            print("  ✓ GPU detection enabled!")
        print("="*70)
        
        return True
        
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main build process."""
    print("UHCR Hardware Direct Module Builder")
    print("Phase 1A: Direct Hardware Access (No Root Required)")
    
    # Check dependencies
    if not check_dependencies():
        return 1
    
    # Install pybind11
    if not install_pybind11():
        print("✗ Failed to install pybind11")
        return 1
    
    # Build module
    if not build_module():
        return 1
    
    # Test module
    if not test_module():
        return 1
    
    print("\n✓ Phase 1A + 1B Complete!")
    print("\nNext steps:")
    print("  1. Test GPU detection: python3 test_gpu_detection.py")
    print("  2. Integrate with UHCR runtime")
    print("  3. Implement zero-copy FFI (Phase 1C)")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
