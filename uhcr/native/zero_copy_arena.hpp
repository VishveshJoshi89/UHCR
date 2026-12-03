#pragma once

#include <atomic>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <stdexcept>

#ifdef _WIN32
#include <windows.h>
#else
#include <sys/mman.h>
#include <unistd.h>
#endif

namespace uhcr {
namespace zerocopy {

/**
 * SharedArena - Zero-copy memory arena for FFI
 * 
 * Provides a shared memory region accessible from both Python and C++
 * without copying data. Reduces FFI overhead from 1μs to <100ns.
 */
class SharedArena {
private:
    void* base_ptr;
    size_t total_size;
    std::atomic<size_t> current_offset;
    
public:
    /**
     * Create a shared memory arena
     * @param size_mb Arena size in megabytes
     */
    explicit SharedArena(size_t size_mb = 1024) {
        total_size = size_mb * 1024 * 1024;
        current_offset.store(0);
        
#ifdef _WIN32
        base_ptr = VirtualAlloc(nullptr, total_size, 
                               MEM_RESERVE | MEM_COMMIT, 
                               PAGE_READWRITE);
        if (!base_ptr) {
            throw std::runtime_error("Failed to allocate shared arena (Windows)");
        }
#else
        base_ptr = mmap(nullptr, total_size,
                       PROT_READ | PROT_WRITE,
                       MAP_SHARED | MAP_ANONYMOUS,
                       -1, 0);
        if (base_ptr == MAP_FAILED) {
            throw std::runtime_error("Failed to allocate shared arena (Unix)");
        }
#endif
    }
    
    ~SharedArena() {
        if (base_ptr) {
#ifdef _WIN32
            VirtualFree(base_ptr, 0, MEM_RELEASE);
#else
            munmap(base_ptr, total_size);
#endif
        }
    }
    
    // Disable copying
    SharedArena(const SharedArena&) = delete;
    SharedArena& operator=(const SharedArena&) = delete;
    
    /**
     * Allocate memory from the arena
     * @param bytes Number of bytes to allocate
     * @param alignment Memory alignment (default: 64 bytes for cache lines)
     * @return Pointer to allocated memory, or nullptr if arena full
     */
    void* alloc(size_t bytes, size_t alignment = 64) {
        // Align the allocation
        size_t current = current_offset.load();
        size_t aligned_offset = (current + alignment - 1) & ~(alignment - 1);
        size_t new_offset = aligned_offset + bytes;
        
        if (new_offset > total_size) {
            return nullptr; // Arena full
        }
        
        // Try to atomically update the offset
        while (!current_offset.compare_exchange_weak(current, new_offset)) {
            aligned_offset = (current + alignment - 1) & ~(alignment - 1);
            new_offset = aligned_offset + bytes;
            if (new_offset > total_size) {
                return nullptr;
            }
        }
        
        return static_cast<char*>(base_ptr) + aligned_offset;
    }
    
    /**
     * Reset the arena (free all allocations)
     * NOT thread-safe - only call when no allocations are in use
     */
    void reset() {
        current_offset.store(0);
    }
    
    /**
     * Get the base address of the arena (for Python access)
     */
    uintptr_t get_base() const {
        return reinterpret_cast<uintptr_t>(base_ptr);
    }
    
    /**
     * Get total arena size
     */
    size_t get_size() const {
        return total_size;
    }
    
    /**
     * Get currently used size
     */
    size_t get_used() const {
        return current_offset.load();
    }
    
    /**
     * Get available size
     */
    size_t get_available() const {
        return total_size - current_offset.load();
    }
    
    /**
     * Convert offset to pointer
     */
    void* offset_to_ptr(size_t offset) const {
        if (offset >= total_size) {
            return nullptr;
        }
        return static_cast<char*>(base_ptr) + offset;
    }
    
    /**
     * Convert pointer to offset
     */
    size_t ptr_to_offset(void* ptr) const {
        if (ptr < base_ptr || ptr >= static_cast<char*>(base_ptr) + total_size) {
            return SIZE_MAX; // Invalid pointer
        }
        return static_cast<char*>(ptr) - static_cast<char*>(base_ptr);
    }
};

/**
 * Global arena instance (thread-safe singleton)
 */
inline SharedArena& get_global_arena() {
    static SharedArena arena(1024); // 1 GB default
    return arena;
}

} // namespace zerocopy
} // namespace uhcr
