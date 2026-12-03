#include "hardware_direct.hpp"

#ifdef _WIN32
#include <windows.h>
#include <intrin.h>
#else
#include <cpuid.h>
#include <unistd.h>
#include <sys/sysinfo.h>
#endif

#include <cstring>
#include <fstream>
#include <sstream>

namespace uhcr {
namespace hardware {

// Cross-platform CPUID wrapper
static void cpuid(uint32_t leaf, uint32_t subleaf, uint32_t* eax, uint32_t* ebx, uint32_t* ecx, uint32_t* edx) {
#ifdef _WIN32
    int regs[4];
    __cpuidex(regs, leaf, subleaf);
    *eax = regs[0];
    *ebx = regs[1];
    *ecx = regs[2];
    *edx = regs[3];
#else
    __cpuid_count(leaf, subleaf, *eax, *ebx, *ecx, *edx);
#endif
}

// Get CPU vendor string
static void get_cpu_vendor(CPUInfo& info) {
    uint32_t eax, ebx, ecx, edx;
    cpuid(0, 0, &eax, &ebx, &ecx, &edx);
    
    *(uint32_t*)(info.vendor + 0) = ebx;
    *(uint32_t*)(info.vendor + 4) = edx;
    *(uint32_t*)(info.vendor + 8) = ecx;
    info.vendor[12] = '\0';
}

// Get CPU brand string
static void get_cpu_brand(CPUInfo& info) {
    uint32_t eax, ebx, ecx, edx;
    
    // Check if extended CPUID is available
    cpuid(0x80000000, 0, &eax, &ebx, &ecx, &edx);
    if (eax < 0x80000004) {
        strcpy(info.brand, "Unknown CPU");
        return;
    }
    
    // Get brand string from extended CPUID (leafs 0x80000002-0x80000004)
    for (int i = 0; i < 3; i++) {
        cpuid(0x80000002 + i, 0, &eax, &ebx, &ecx, &edx);
        *(uint32_t*)(info.brand + i * 16 + 0) = eax;
        *(uint32_t*)(info.brand + i * 16 + 4) = ebx;
        *(uint32_t*)(info.brand + i * 16 + 8) = ecx;
        *(uint32_t*)(info.brand + i * 16 + 12) = edx;
    }
    info.brand[48] = '\0';
    
    // Trim leading spaces
    char* start = info.brand;
    while (*start == ' ') start++;
    if (start != info.brand) {
        memmove(info.brand, start, strlen(start) + 1);
    }
}

// Get CPU family, model, stepping
static void get_cpu_family_model(CPUInfo& info) {
    uint32_t eax, ebx, ecx, edx;
    cpuid(1, 0, &eax, &ebx, &ecx, &edx);
    
    info.stepping = eax & 0xF;
    info.model = (eax >> 4) & 0xF;
    info.family = (eax >> 8) & 0xF;
    
    // Extended model and family
    if (info.family == 0xF || info.family == 0x6) {
        info.model += ((eax >> 16) & 0xF) << 4;
    }
    if (info.family == 0xF) {
        info.family += (eax >> 20) & 0xFF;
    }
    
    // Cache line size (from EBX bits 8-15, in 8-byte units)
    info.cache_line_size = ((ebx >> 8) & 0xFF) * 8;
    
    // Logical cores (from EBX bits 16-23)
    info.logical_cores = (ebx >> 16) & 0xFF;
}

// Detect CPU features from CPUID leaf 1
static void detect_cpu_features_leaf1(CPUInfo& info) {
    uint32_t eax, ebx, ecx, edx;
    cpuid(1, 0, &eax, &ebx, &ecx, &edx);
    
    // EDX features
    info.has_mmx = (edx & (1 << 23)) != 0;
    info.has_sse = (edx & (1 << 25)) != 0;
    info.has_sse2 = (edx & (1 << 26)) != 0;
    
    // ECX features
    info.has_sse3 = (ecx & (1 << 0)) != 0;
    info.has_ssse3 = (ecx & (1 << 9)) != 0;
    info.has_sse41 = (ecx & (1 << 19)) != 0;
    info.has_sse42 = (ecx & (1 << 20)) != 0;
    info.has_avx = (ecx & (1 << 28)) != 0;
    info.has_fma3 = (ecx & (1 << 12)) != 0;
    info.has_aes = (ecx & (1 << 25)) != 0;
}

// Detect CPU features from CPUID leaf 7
static void detect_cpu_features_leaf7(CPUInfo& info) {
    uint32_t eax, ebx, ecx, edx;
    cpuid(7, 0, &eax, &ebx, &ecx, &edx);
    
    // EBX features
    info.has_avx2 = (ebx & (1 << 5)) != 0;
    info.has_avx512f = (ebx & (1 << 16)) != 0;
    info.has_avx512dq = (ebx & (1 << 17)) != 0;
    info.has_avx512bw = (ebx & (1 << 30)) != 0;
    info.has_avx512vl = (ebx & (1 << 31)) != 0;
    info.has_sha = (ebx & (1 << 29)) != 0;
    
    // ECX features
    info.has_vnni = (ecx & (1 << 11)) != 0;
    
    // EDX features
    info.has_amx_tile = (edx & (1 << 24)) != 0;
    info.has_amx_int8 = (edx & (1 << 25)) != 0;
    info.has_amx_bf16 = (edx & (1 << 22)) != 0;
}

// Detect AMD-specific features
static void detect_amd_features(CPUInfo& info) {
    uint32_t eax, ebx, ecx, edx;
    
    // Check if extended CPUID is available
    cpuid(0x80000000, 0, &eax, &ebx, &ecx, &edx);
    if (eax < 0x80000001) return;
    
    cpuid(0x80000001, 0, &eax, &ebx, &ecx, &edx);
    
    // EDX features
    info.has_3dnow = (edx & (1 << 31)) != 0;
    info.has_fma4 = (ecx & (1 << 16)) != 0;
    info.has_xop = (ecx & (1 << 11)) != 0;
}

// Detect cache sizes
static void detect_cache_sizes(CPUInfo& info) {
    // Try Intel method first (leaf 4)
    uint32_t eax, ebx, ecx, edx;
    cpuid(0, 0, &eax, &ebx, &ecx, &edx);
    
    if (eax >= 4) {
        for (int i = 0; i < 10; i++) {  // Max 10 cache levels
            cpuid(4, i, &eax, &ebx, &ecx, &edx);
            
            uint32_t cache_type = eax & 0x1F;
            if (cache_type == 0) break;  // No more caches
            
            uint32_t cache_level = (eax >> 5) & 0x7;
            uint32_t ways = ((ebx >> 22) & 0x3FF) + 1;
            uint32_t partitions = ((ebx >> 12) & 0x3FF) + 1;
            uint32_t line_size = (ebx & 0xFFF) + 1;
            uint32_t sets = ecx + 1;
            
            uint32_t cache_size_kb = (ways * partitions * line_size * sets) / 1024;
            
            if (cache_level == 1) {
                info.l1_cache_kb = cache_size_kb;
            } else if (cache_level == 2) {
                info.l2_cache_kb = cache_size_kb;
            } else if (cache_level == 3) {
                info.l3_cache_kb = cache_size_kb;
            }
        }
    }
    
    // Try AMD method (leaf 0x80000005 and 0x80000006)
    if (info.l1_cache_kb == 0 || info.l2_cache_kb == 0) {
        cpuid(0x80000000, 0, &eax, &ebx, &ecx, &edx);
        
        if (eax >= 0x80000005) {
            cpuid(0x80000005, 0, &eax, &ebx, &ecx, &edx);
            info.l1_cache_kb = (ecx >> 24) & 0xFF;  // L1 data cache
        }
        
        if (eax >= 0x80000006) {
            cpuid(0x80000006, 0, &eax, &ebx, &ecx, &edx);
            info.l2_cache_kb = (ecx >> 16) & 0xFFFF;
            info.l3_cache_kb = ((edx >> 18) & 0x3FFF) * 512;  // In 512KB units
        }
    }
}

// Detect physical core count
static void detect_core_count(CPUInfo& info) {
#ifdef _WIN32
    SYSTEM_INFO sysinfo;
    GetSystemInfo(&sysinfo);
    info.logical_cores = sysinfo.dwNumberOfProcessors;
    
    // Try to get physical cores (Windows 7+)
    DWORD length = 0;
    GetLogicalProcessorInformation(nullptr, &length);
    if (length > 0) {
        std::vector<SYSTEM_LOGICAL_PROCESSOR_INFORMATION> buffer(
            length / sizeof(SYSTEM_LOGICAL_PROCESSOR_INFORMATION)
        );
        if (GetLogicalProcessorInformation(buffer.data(), &length)) {
            info.physical_cores = 0;
            for (const auto& item : buffer) {
                if (item.Relationship == RelationProcessorCore) {
                    info.physical_cores++;
                }
            }
        }
    }
#else
    // Linux/Unix
    info.logical_cores = sysconf(_SC_NPROCESSORS_ONLN);
    
    // Try to read physical cores from /sys
    std::ifstream cpuinfo("/proc/cpuinfo");
    if (cpuinfo.is_open()) {
        std::string line;
        int max_core_id = -1;
        while (std::getline(cpuinfo, line)) {
            if (line.find("core id") == 0) {
                size_t pos = line.find(':');
                if (pos != std::string::npos) {
                    int core_id = std::stoi(line.substr(pos + 1));
                    if (core_id > max_core_id) {
                        max_core_id = core_id;
                    }
                }
            }
        }
        info.physical_cores = max_core_id + 1;
    }
    
    if (info.physical_cores == 0) {
        info.physical_cores = info.logical_cores;  // Fallback
    }
#endif
}

// Main CPU detection function
CPUInfo detect_cpu() {
    CPUInfo info = {};
    
    // Get vendor string
    get_cpu_vendor(info);
    
    // Get brand string
    get_cpu_brand(info);
    
    // Get family, model, stepping
    get_cpu_family_model(info);
    
    // Detect features
    detect_cpu_features_leaf1(info);
    detect_cpu_features_leaf7(info);
    
    // AMD-specific features
    if (strcmp(info.vendor, "AuthenticAMD") == 0) {
        detect_amd_features(info);
    }
    
    // Detect cache sizes
    detect_cache_sizes(info);
    
    // Detect core count
    detect_core_count(info);
    
    // Set default values if not detected
    if (info.cache_line_size == 0) {
        info.cache_line_size = 64;  // Common default
    }
    
    return info;
}

// Memory detection (basic, no root required)
MemoryInfo detect_memory() {
    MemoryInfo info = {};
    
#ifdef _WIN32
    MEMORYSTATUSEX statex;
    statex.dwLength = sizeof(statex);
    GlobalMemoryStatusEx(&statex);
    
    info.total_bytes = statex.ullTotalPhys;
    info.available_bytes = statex.ullAvailPhys;
    
    SYSTEM_INFO sysinfo;
    GetSystemInfo(&sysinfo);
    info.page_size_bytes = sysinfo.dwPageSize;
#else
    // Linux
    struct sysinfo si;
    if (sysinfo(&si) == 0) {
        info.total_bytes = si.totalram * si.mem_unit;
        info.available_bytes = si.freeram * si.mem_unit;
    }
    
    info.page_size_bytes = sysconf(_SC_PAGESIZE);
    
    // Try to detect NUMA nodes
    std::ifstream numa_check("/sys/devices/system/node/online");
    if (numa_check.is_open()) {
        std::string line;
        std::getline(numa_check, line);
        // Parse format like "0-1" or "0"
        size_t dash = line.find('-');
        if (dash != std::string::npos) {
            info.numa_nodes = std::stoi(line.substr(dash + 1)) + 1;
        } else {
            info.numa_nodes = 1;
        }
    } else {
        info.numa_nodes = 1;
    }
#endif
    
    // Memory type and speed (defaults, can't detect without root)
    strcpy(info.type, "Unknown");
    info.speed_mhz = 0;
    
    return info;
}

// GPU detection is now implemented in gpu_vulkan_detect.cpp

// Full system detection
SystemInfo detect_hardware() {
    SystemInfo info = {};
    
    info.cpu = detect_cpu();
    info.memory = detect_memory();
    info.gpus = detect_gpus();
    
    // Detect OS
#ifdef _WIN32
    strcpy(info.os, "Windows");
#elif __APPLE__
    strcpy(info.os, "macOS");
#else
    strcpy(info.os, "Linux");
    
    // Try to get kernel version
    std::ifstream version("/proc/version");
    if (version.is_open()) {
        std::string kernel_line;
        std::getline(version, kernel_line);
        strncpy(info.kernel, kernel_line.c_str(), 127);
        info.kernel[127] = '\0';
    }
#endif
    
    // Check for GPU APIs
    info.has_vulkan = has_vulkan_support();
    info.has_opencl = false;  // TODO: Implement OpenCL detection
    info.has_cuda = false;     // TODO: Implement CUDA detection
    
    return info;
}

// Utility: Get vendor name
const char* get_cpu_vendor_name(const char* vendor) {
    if (strcmp(vendor, "GenuineIntel") == 0) return "Intel";
    if (strcmp(vendor, "AuthenticAMD") == 0) return "AMD";
    if (strcmp(vendor, "CentaurHauls") == 0) return "Centaur";
    if (strcmp(vendor, "CyrixInstead") == 0) return "Cyrix";
    return "Unknown";
}

// Utility: Get optimal backend
const char* get_optimal_backend(const SystemInfo& info) {
    const CPUInfo& cpu = info.cpu;
    
    // Check for GPU compute capability first
    if (!info.gpus.empty()) {
        const GPUInfo* best_gpu = get_best_compute_gpu(info.gpus);
        if (best_gpu && best_gpu->supports_compute) {
            if (info.has_vulkan) {
                return "gpu_vulkan";
            }
        }
    }
    
    // Fall back to CPU SIMD
    if (cpu.has_avx512f) return "cpu_avx512";
    if (cpu.has_avx2) return "cpu_avx2";
    if (cpu.has_avx) return "cpu_avx";
    if (cpu.has_sse42) return "cpu_sse42";
    if (cpu.has_sse2) return "cpu_sse2";
    return "cpu_scalar";
}

// Utility: Check SIMD width support
bool supports_simd_width(const CPUInfo& cpu, uint32_t width) {
    if (width <= 16 && cpu.has_sse2) return true;      // 128-bit (16 bytes)
    if (width <= 32 && cpu.has_avx2) return true;      // 256-bit (32 bytes)
    if (width <= 64 && cpu.has_avx512f) return true;   // 512-bit (64 bytes)
    return false;
}

} // namespace hardware
} // namespace uhcr
