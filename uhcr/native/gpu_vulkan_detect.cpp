#include "hardware_direct.hpp"
#include <cstring>

#ifdef ENABLE_VULKAN
#include <vulkan/vulkan.h>
#endif

namespace uhcr {
namespace hardware {

#ifdef ENABLE_VULKAN

// Vulkan device type to string
static const char* get_device_type_string(VkPhysicalDeviceType type) {
    switch (type) {
        case VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU: return "Discrete GPU";
        case VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU: return "Integrated GPU";
        case VK_PHYSICAL_DEVICE_TYPE_VIRTUAL_GPU: return "Virtual GPU";
        case VK_PHYSICAL_DEVICE_TYPE_CPU: return "CPU";
        default: return "Other";
    }
}

// Get vendor name from vendor ID
static const char* get_vendor_name(uint32_t vendor_id) {
    switch (vendor_id) {
        case 0x1002: return "AMD";
        case 0x10DE: return "NVIDIA";
        case 0x8086: return "Intel";
        case 0x1414: return "Microsoft";
        case 0x5143: return "Qualcomm";
        case 0x13B5: return "ARM";
        default: return "Unknown";
    }
}

std::vector<GPUInfo> detect_gpus_vulkan() {
    std::vector<GPUInfo> gpus;
    
    // Create Vulkan instance
    VkApplicationInfo appInfo = {};
    appInfo.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO;
    appInfo.pApplicationName = "UHCR Hardware Detector";
    appInfo.applicationVersion = VK_MAKE_VERSION(1, 0, 0);
    appInfo.pEngineName = "UHCR";
    appInfo.engineVersion = VK_MAKE_VERSION(6, 0, 0);
    appInfo.apiVersion = VK_API_VERSION_1_0;
    
    VkInstanceCreateInfo createInfo = {};
    createInfo.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO;
    createInfo.pApplicationInfo = &appInfo;
    
    VkInstance instance;
    VkResult result = vkCreateInstance(&createInfo, nullptr, &instance);
    
    if (result != VK_SUCCESS) {
        // Vulkan not available
        return gpus;
    }
    
    // Enumerate physical devices
    uint32_t deviceCount = 0;
    vkEnumeratePhysicalDevices(instance, &deviceCount, nullptr);
    
    if (deviceCount == 0) {
        vkDestroyInstance(instance, nullptr);
        return gpus;
    }
    
    std::vector<VkPhysicalDevice> devices(deviceCount);
    vkEnumeratePhysicalDevices(instance, &deviceCount, devices.data());
    
    // Query each device
    for (const auto& device : devices) {
        GPUInfo info = {};
        
        // Get device properties
        VkPhysicalDeviceProperties props;
        vkGetPhysicalDeviceProperties(device, &props);
        
        // Device name
        strncpy(info.name, props.deviceName, 255);
        info.name[255] = '\0';
        
        // Vendor
        strncpy(info.vendor, get_vendor_name(props.vendorID), 63);
        info.vendor[63] = '\0';
        
        // Device type
        info.is_discrete = (props.deviceType == VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU);
        
        // API version
        info.vulkan_api_version = props.apiVersion;
        
        // Get memory properties
        VkPhysicalDeviceMemoryProperties memProps;
        vkGetPhysicalDeviceMemoryProperties(device, &memProps);
        
        // Find device-local memory (VRAM)
        info.vram_bytes = 0;
        for (uint32_t i = 0; i < memProps.memoryHeapCount; i++) {
            if (memProps.memoryHeaps[i].flags & VK_MEMORY_HEAP_DEVICE_LOCAL_BIT) {
                info.vram_bytes = memProps.memoryHeaps[i].size;
                break;
            }
        }
        
        // Get features
        VkPhysicalDeviceFeatures features;
        vkGetPhysicalDeviceFeatures(device, &features);
        
        info.supports_fp64 = features.shaderFloat64;
        info.supports_fp16 = features.shaderInt16;  // Approximate
        info.supports_int8 = features.shaderInt16;  // Approximate
        
        // Get queue family properties (compute support)
        uint32_t queueFamilyCount = 0;
        vkGetPhysicalDeviceQueueFamilyProperties(device, &queueFamilyCount, nullptr);
        
        std::vector<VkQueueFamilyProperties> queueFamilies(queueFamilyCount);
        vkGetPhysicalDeviceQueueFamilyProperties(device, &queueFamilyCount, queueFamilies.data());
        
        info.supports_compute = false;
        info.compute_units = 0;
        info.max_work_group_size = 0;
        
        for (const auto& queueFamily : queueFamilies) {
            if (queueFamily.queueFlags & VK_QUEUE_COMPUTE_BIT) {
                info.supports_compute = true;
                // Compute units approximation (queue count)
                if (info.compute_units == 0) {
                    info.compute_units = queueFamily.queueCount;
                }
            }
        }
        
        // Get limits
        info.max_work_group_size = props.limits.maxComputeWorkGroupInvocations;
        
        // Try to get more accurate compute unit count from device properties
        // Note: This varies by vendor and requires extensions
        
        gpus.push_back(info);
    }
    
    vkDestroyInstance(instance, nullptr);
    return gpus;
}

#else

// Stub implementation when Vulkan is not available
std::vector<GPUInfo> detect_gpus_vulkan() {
    return std::vector<GPUInfo>();
}

#endif // ENABLE_VULKAN

// Main GPU detection function
std::vector<GPUInfo> detect_gpus() {
    std::vector<GPUInfo> gpus;
    
    // Try Vulkan first
    gpus = detect_gpus_vulkan();
    
    // If no GPUs found, could try other APIs here
    // - OpenCL
    // - CUDA (NVIDIA)
    // - Level Zero (Intel)
    
    return gpus;
}

// Check if Vulkan is available
bool has_vulkan_support() {
#ifdef ENABLE_VULKAN
    VkInstanceCreateInfo createInfo = {};
    createInfo.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO;
    
    VkInstance instance;
    VkResult result = vkCreateInstance(&createInfo, nullptr, &instance);
    
    if (result == VK_SUCCESS) {
        vkDestroyInstance(instance, nullptr);
        return true;
    }
#endif
    return false;
}

// Get GPU compute capability score
uint32_t get_gpu_compute_score(const GPUInfo& gpu) {
    uint32_t score = 0;
    
    // Base score from VRAM
    score += (gpu.vram_bytes / (1024 * 1024 * 1024)) * 100;  // 100 points per GB
    
    // Compute units
    score += gpu.compute_units * 10;
    
    // Discrete GPU bonus
    if (gpu.is_discrete) {
        score += 500;
    }
    
    // FP64 support
    if (gpu.supports_fp64) {
        score += 200;
    }
    
    // Compute support
    if (gpu.supports_compute) {
        score += 100;
    }
    
    return score;
}

// Get best GPU for compute workloads
const GPUInfo* get_best_compute_gpu(const std::vector<GPUInfo>& gpus) {
    if (gpus.empty()) {
        return nullptr;
    }
    
    const GPUInfo* best = &gpus[0];
    uint32_t best_score = get_gpu_compute_score(*best);
    
    for (size_t i = 1; i < gpus.size(); i++) {
        uint32_t score = get_gpu_compute_score(gpus[i]);
        if (score > best_score) {
            best = &gpus[i];
            best_score = score;
        }
    }
    
    return best;
}

} // namespace hardware
} // namespace uhcr
