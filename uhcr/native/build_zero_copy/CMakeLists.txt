cmake_minimum_required(VERSION 3.15)
project(uhcr_zero_copy)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Find Python and pybind11
find_package(Python3 COMPONENTS Interpreter Development REQUIRED)
find_package(pybind11 CONFIG REQUIRED)

# Create Python module
pybind11_add_module(zero_copy ../zero_copy_binding.cpp)

# Optimization flags
if(CMAKE_BUILD_TYPE STREQUAL "Release")
    if(MSVC)
        target_compile_options(zero_copy PRIVATE /O2)
    else()
        target_compile_options(zero_copy PRIVATE -O3)
    endif()
endif()

# Install target
install(TARGETS zero_copy LIBRARY DESTINATION uhcr/native)
