// Python binding for hardware_direct using pybind11
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "hardware_direct.hpp"

namespace py = pybind11;
using namespace uhcr::hardware;

PYBIND11_MODULE(hardware_direct, m) {
    m.doc() = "Direct hardware detection without root permissions (CPUID-based)";
    
    // CPUInfo structure
    py::class_<CPUInfo>(m, "CPUInfo")
        .def(py::init<>())
        .def_readonly("vendor", &CPUInfo::vendor)
        .def_readonly("brand", &CPUInfo::brand)
        .def_readonly("family", &CPUInfo::family)
        .def_readonly("model", &CPUInfo::model)
        .def_readonly("stepping", &CPUInfo::stepping)
        .def_readonly("physical_cores", &CPUInfo::physical_cores)
        .def_readonly("logical_cores", &CPUInfo::logical_cores)
        .def_readonly("cache_line_size", &CPUInfo::cache_line_size)
        .def_readonly("l1_cache_kb", &CPUInfo::l1_cache_kb)
        .def_readonly("l2_cache_kb", &CPUInfo::l2_cache_kb)
        .def_readonly("l3_cache_kb", &CPUInfo::l3_cache_kb)
        .def_readonly("has_mmx", &CPUInfo::has_mmx)
        .def_readonly("has_sse", &CPUInfo::has_sse)
        .def_readonly("has_sse2", &CPUInfo::has_sse2)
        .def_readonly("has_sse3", &CPUInfo::has_sse3)
        .def_readonly("has_ssse3", &CPUInfo::has_ssse3)
        .def_readonly("has_sse41", &CPUInfo::has_sse41)
        .def_readonly("has_sse42", &CPUInfo::has_sse42)
        .def_readonly("has_avx", &CPUInfo::has_avx)
        .def_readonly("has_avx2", &CPUInfo::has_avx2)
        .def_readonly("has_avx512f", &CPUInfo::has_avx512f)
        .def_readonly("has_avx512dq", &CPUInfo::has_avx512dq)
        .def_readonly("has_avx512bw", &CPUInfo::has_avx512bw)
        .def_readonly("has_avx512vl", &CPUInfo::has_avx512vl)
        .def_readonly("has_fma3", &CPUInfo::has_fma3)
        .def_readonly("has_fma4", &CPUInfo::has_fma4)
        .def_readonly("has_aes", &CPUInfo::has_aes)
        .def_readonly("has_sha", &CPUInfo::has_sha)
        .def_readonly("has_amx_tile", &CPUInfo::has_amx_tile)
        .def_readonly("has_amx_int8", &CPUInfo::has_amx_int8)
        .def_readonly("has_amx_bf16", &CPUInfo::has_amx_bf16)
        .def_readonly("has_vnni", &CPUInfo::has_vnni)
        .def_readonly("has_3dnow", &CPUInfo::has_3dnow)
        .def_readonly("has_xop", &CPUInfo::has_xop)
        .def("__repr__", [](const CPUInfo& info) {
            return std::string("<CPUInfo: ") + info.brand + 
                   " (" + info.vendor + ")>";
        });
    
    // GPUInfo structure
    py::class_<GPUInfo>(m, "GPUInfo")
        .def(py::init<>())
        .def_readonly("name", &GPUInfo::name)
        .def_readonly("vendor", &GPUInfo::vendor)
        .def_readonly("vram_bytes", &GPUInfo::vram_bytes)
        .def_readonly("compute_units", &GPUInfo::compute_units)
        .def_readonly("max_work_group_size", &GPUInfo::max_work_group_size)
        .def_readonly("supports_fp64", &GPUInfo::supports_fp64)
        .def_readonly("supports_fp16", &GPUInfo::supports_fp16)
        .def_readonly("supports_int8", &GPUInfo::supports_int8)
        .def_readonly("supports_compute", &GPUInfo::supports_compute)
        .def_readonly("is_discrete", &GPUInfo::is_discrete)
        .def_readonly("vulkan_api_version", &GPUInfo::vulkan_api_version);
    
    // MemoryInfo structure
    py::class_<MemoryInfo>(m, "MemoryInfo")
        .def(py::init<>())
        .def_readonly("total_bytes", &MemoryInfo::total_bytes)
        .def_readonly("available_bytes", &MemoryInfo::available_bytes)
        .def_readonly("numa_nodes", &MemoryInfo::numa_nodes)
        .def_readonly("page_size_bytes", &MemoryInfo::page_size_bytes)
        .def_readonly("speed_mhz", &MemoryInfo::speed_mhz)
        .def_readonly("type", &MemoryInfo::type);
    
    // SystemInfo structure
    py::class_<SystemInfo>(m, "SystemInfo")
        .def(py::init<>())
        .def_readonly("cpu", &SystemInfo::cpu)
        .def_readonly("gpus", &SystemInfo::gpus)
        .def_readonly("memory", &SystemInfo::memory)
        .def_readonly("os", &SystemInfo::os)
        .def_readonly("kernel", &SystemInfo::kernel)
        .def_readonly("has_vulkan", &SystemInfo::has_vulkan)
        .def_readonly("has_opencl", &SystemInfo::has_opencl)
        .def_readonly("has_cuda", &SystemInfo::has_cuda);
    
    // Detection functions
    m.def("detect_cpu", &detect_cpu, 
          "Detect CPU information using CPUID (no root required)");
    
    m.def("detect_memory", &detect_memory, 
          "Detect memory information (no root required)");
    
    m.def("detect_gpus", &detect_gpus, 
          "Detect GPU information using Vulkan");
    
    m.def("detect_hardware", &detect_hardware, 
          "Detect all hardware information");
    
    // GPU utility functions
    m.def("has_vulkan_support", &has_vulkan_support,
          "Check if Vulkan is available on this system");
    
    m.def("get_gpu_compute_score", &get_gpu_compute_score,
          "Calculate compute capability score for a GPU");
    
    m.def("get_best_compute_gpu", &get_best_compute_gpu,
          py::return_value_policy::reference,
          "Get the best GPU for compute workloads");
    
    // CPU utility functions
    m.def("get_cpu_vendor_name", &get_cpu_vendor_name, 
          "Get human-readable CPU vendor name");
    
    m.def("get_optimal_backend", &get_optimal_backend, 
          "Get optimal backend based on CPU and GPU features");
    
    m.def("supports_simd_width", &supports_simd_width, 
          "Check if CPU supports given SIMD width");
}
