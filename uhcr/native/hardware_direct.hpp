#ifndef UHCR_HARDWARE_DIRECT_HPP
#define UHCR_HARDWARE_DIRECT_HPP

#include <cstdint>
#include <string>
#include <vector>

namespace uhcr {
namespace hardware {

// CPU Information Structure
struct CPUInfo {
    char vendor[13];           // e.g., "GenuineIntel", "AuthenticAMD"
    char brand[49];            // e.g., "Intel(R) Core(TM) i7-9700K"
    uint32_t family;
    uint32_t model;
    uint32_t stepping;
    uint32_t physical_cores;
    uint32_t logical_cores;
    uint32_t cache_line_size;
    uint32_t l1_cache_kb;
    uint32_t l2_cache_kb;
    uint32_t l3_cache_kb;
    
    // Feature flags
    bool has_mmx;
    bool has_sse;
    bool has_sse2;
    bool has_sse3;
    bool has_ssse3;
    bool has_sse41;
    bool has_sse42;
    bool has_avx;
    bool has_avx2;
    bool has_avx512f;
    bool has_avx512dq;
    bool has_avx512bw;
    bool has_avx512vl;
    bool has_fma3;
    bool has_fma4;
    bool has_aes;
    bool has_sha;
    bool has_amx_tile;
    bool has_amx_int8;
    bool has_amx_bf16;
    bool has_vnni;
    
    // AMD-specific
    bool has_3dnow;
    bool has_xop;
    
    // Frequency information (if available)
    uint32_t base_frequency_mhz;
    uint32_t max_frequency_mhz;
};

// GPU Information Structure
struct GPUInfo {
    char name[256];
    char vendor[64];
    uint64_t vram_bytes;
    uint32_t compute_units;
    uint32_t max_work_group_size;
    bool supports_fp64;
    bool supports_fp16;
    bool supports_int8;
    bool supports_compute;
    bool is_discrete;
    uint32_t vulkan_api_version;
};

// Memory Information Structure
struct MemoryInfo {
    uint64_t total_bytes;
    uint64_t available_bytes;
    uint32_t numa_nodes;
    uint32_t page_size_bytes;
    uint32_t speed_mhz;
    char type[32];  // e.g., "DDR4", "DDR5"
};

// System Information Structure
struct SystemInfo {
    CPUInfo cpu;
    std::vector<GPUInfo> gpus;
    MemoryInfo memory;
    char os[64];
    char kernel[128];
    bool has_vulkan;
    bool has_opencl;
    bool has_cuda;
};

// Main detection function (no root required)
SystemInfo detect_hardware();

// Individual component detection
CPUInfo detect_cpu();
std::vector<GPUInfo> detect_gpus();
MemoryInfo detect_memory();

// GPU detection backends
std::vector<GPUInfo> detect_gpus_vulkan();
bool has_vulkan_support();

// GPU utility functions
uint32_t get_gpu_compute_score(const GPUInfo& gpu);
const GPUInfo* get_best_compute_gpu(const std::vector<GPUInfo>& gpus);

// CPU utility functions
const char* get_cpu_vendor_name(const char* vendor);
const char* get_optimal_backend(const SystemInfo& info);
bool supports_simd_width(const CPUInfo& cpu, uint32_t width);

} // namespace hardware
} // namespace uhcr

#endif // UHCR_HARDWARE_DIRECT_HPP
