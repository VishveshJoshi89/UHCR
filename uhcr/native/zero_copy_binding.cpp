#include <pybind11/pybind11.h>
#include <pybind11/numpy.h>
#include "zero_copy_arena.hpp"

namespace py = pybind11;
using namespace uhcr::zerocopy;

PYBIND11_MODULE(zero_copy, m) {
    m.doc() = "Zero-copy FFI arena for UHCR - eliminates data copying overhead";
    
    py::class_<SharedArena>(m, "SharedArena")
        .def(py::init<size_t>(), py::arg("size_mb") = 1024,
             "Create a shared memory arena\n\n"
             "Args:\n"
             "    size_mb: Arena size in megabytes (default: 1024)")
        
        .def("alloc", &SharedArena::alloc, 
             py::arg("bytes"), py::arg("alignment") = 64,
             "Allocate memory from the arena\n\n"
             "Args:\n"
             "    bytes: Number of bytes to allocate\n"
             "    alignment: Memory alignment (default: 64 for cache lines)\n\n"
             "Returns:\n"
             "    Pointer address as integer, or 0 if arena full",
             py::return_value_policy::reference)
        
        .def("reset", &SharedArena::reset,
             "Reset the arena (free all allocations)\n"
             "NOT thread-safe - only call when no allocations are in use")
        
        .def("get_base", &SharedArena::get_base,
             "Get the base address of the arena")
        
        .def("get_size", &SharedArena::get_size,
             "Get total arena size in bytes")
        
        .def("get_used", &SharedArena::get_used,
             "Get currently used size in bytes")
        
        .def("get_available", &SharedArena::get_available,
             "Get available size in bytes")
        
        .def("offset_to_ptr", &SharedArena::offset_to_ptr,
             py::arg("offset"),
             "Convert offset to pointer address",
             py::return_value_policy::reference)
        
        .def("ptr_to_offset", &SharedArena::ptr_to_offset,
             py::arg("ptr"),
             "Convert pointer to offset");
    
    // Helper function to create NumPy array from arena pointer
    m.def("numpy_view", [](SharedArena& arena, size_t offset, 
                          py::tuple shape, const std::string& dtype) {
        void* ptr = arena.offset_to_ptr(offset);
        if (!ptr) {
            throw std::runtime_error("Invalid offset");
        }
        
        // Calculate total size
        size_t total_elements = 1;
        for (auto dim : shape) {
            total_elements *= dim.cast<size_t>();
        }
        
        // Determine element size
        size_t element_size;
        if (dtype == "float32") {
            element_size = sizeof(float);
        } else if (dtype == "float64") {
            element_size = sizeof(double);
        } else if (dtype == "int32") {
            element_size = sizeof(int32_t);
        } else if (dtype == "int64") {
            element_size = sizeof(int64_t);
        } else {
            throw std::runtime_error("Unsupported dtype: " + dtype);
        }
        
        // Create NumPy array view (zero-copy)
        std::vector<size_t> shape_vec;
        for (auto dim : shape) {
            shape_vec.push_back(dim.cast<size_t>());
        }
        
        py::dtype np_dtype(dtype);
        py::array arr(np_dtype, shape_vec, ptr);
        
        return arr;
    }, py::arg("arena"), py::arg("offset"), py::arg("shape"), py::arg("dtype"),
       "Create a NumPy array view of arena memory (zero-copy)\n\n"
       "Args:\n"
       "    arena: SharedArena instance\n"
       "    offset: Offset into arena\n"
       "    shape: Tuple of dimensions\n"
       "    dtype: Data type ('float32', 'float64', 'int32', 'int64')\n\n"
       "Returns:\n"
       "    NumPy array view (no copy)");
    
    // Global arena accessor
    m.def("get_global_arena", &get_global_arena,
          py::return_value_policy::reference,
          "Get the global shared arena instance");
}
