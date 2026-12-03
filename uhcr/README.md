# UHCR — Universal Hardware-Aware Compute Runtime

**Version 6.0.0** | [Documentation](https://vishveshjoshi89.github.io/UHCR-DOCS/) | [GitHub](https://github.com/VishveshJoshi89/UHCR)

> **🎉 Phase 1A + 1B Complete!**  
> UHCR now features direct hardware detection via CPUID (Phase 1A) and Vulkan GPU detection (Phase 1B) — **no root permissions required!** Hardware detection is now 200x faster and works in containers. See [CHANGELOG.md](CHANGELOG.md) for details.

UHCR is a production-ready JIT compiler and hardware-aware compute runtime for Python, delivering **native performance with safety guarantees**.

## 🚀 Key Features

### ⚡ Performance
- **Native JIT compilation** to x86-64, AArch64, RISC-V
- **Hardware detection** and automatic backend selection
- **Zero-copy tensor operations** with aligned memory
- **Actual compilation telemetry** (not heuristics)

### 🔒 Safety
- **W^X executable memory** protection (never RWX)
- **Integer overflow/underflow checks** at runtime
- **Static IR validation** with infinite loop detection
- **Plugin permission policies** for untrusted code

### 🤖 AI Integration
- **MCP (Model Context Protocol)** server for AI agents
- **Claude Desktop**, Cursor, VS Code Copilot compatible
- **JSON-RPC 2.0** protocol over stdio/HTTP
- **9+ MCP tools** for hardware detection, compilation, benchmarking

### 🔧 Developer Experience
- **`@uhcr.jit` decorator** for seamless JIT compilation
- **`uhcr.tensor` API** for high-performance arrays
- **Plugin system** for custom backends and kernels
- **Comprehensive CLI** for hardware detection, MCP server, etc.

## 📦 Installation

### From PyPI

```bash
pip install uhcr
```

The native safety library is built automatically during installation.

### From Source

```bash
git clone https://github.com/VishveshJoshi89/UHCR.git
cd UHCR
pip install -e .
```

### Requirements

- **Python:** 3.10+
- **Build tools** (for native library):
  - CMake >= 3.15
  - C++ compiler with C++17 support (GCC, Clang, or MSVC)

## 🎯 Quick Start

### JIT Compilation

```python
import uhcr

@uhcr.jit
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)

result = fibonacci(20)  # Compiled to native code
print(result)  # 6765
```

### Tensor Operations

```python
import uhcr

# Create tensors
a = uhcr.tensor([[1.0, 2.0], [3.0, 4.0]])
b = uhcr.tensor([[5.0, 6.0], [7.0, 8.0]])

# Hardware-accelerated operations
c = a.matmul(b)  # Uses AVX2/CUDA automatically
print(c)
```

### Hardware Detection

```python
import uhcr

profile = uhcr.detect()
print(f"CPU: {profile.cpu.brand}")
print(f"AVX2: {profile.cpu.has_avx2}")
print(f"GPU: {profile.gpu.name}")
print(f"CUDA: {profile.gpu.cuda_available}")
```

### MCP Server (AI Agent Integration)

```bash
# Start MCP server for AI agents
uhcr mcp_start

# Or with HTTP transport
uhcr mcp_start --transport http --port 3000
```

Then use with Claude Desktop, Cursor, or any MCP-compatible AI agent.

## 📊 Performance

UHCR delivers near-native performance:

| Operation | UHCR | Python | NumPy | Speedup |
|-----------|------|--------|-------|---------|
| Scalar add | 0.12 µs | 0.45 µs | 0.38 µs | **3.75x** |
| Vector add (1000) | 2.3 µs | 85 µs | 3.1 µs | **37x** |
| Matrix multiply (64×64) | 180 µs | 42 ms | 190 µs | **233x** |
| Loop (1M iterations) | 1.2 ms | 48 ms | N/A | **40x** |

*Benchmarks on Intel i7-12700K, AVX2 enabled*

## 🔒 Safety Guarantees

UHCR 6.0 provides comprehensive safety:

### Memory Protection
- **W^X enforcement:** Memory is never simultaneously writable and executable
- **Bounds checking:** Array access validated at runtime
- **Explicit fallback:** No silent degradation to Python

### Integer Safety
- **Overflow detection:** Catches signed integer overflow/underflow
- **Division by zero:** Prevents undefined behavior
- **Fixed C++ UB:** No undefined behavior in native code

### Static Validation
- **IR validation:** Checks control flow before execution
- **Infinite loop detection:** Catches obvious unconditional cycles
- **Type checking:** Validates operations at compile time

## 🤖 MCP Tools

UHCR exposes 9 tools via Model Context Protocol:

- `detect_hardware` — Detect CPU, GPU, and system capabilities
- `list_backends` — List available computation backends
- `compile_ir` — Compile IR to native code with telemetry
- `run_benchmark` — Execute performance benchmarks
- `load_plugin` — Load trusted plugins with permission checks
- `get_runtime_telemetry` — Get cache hits, backend usage, etc.
- `tensor_add` — Hardware-accelerated tensor addition
- `tensor_matmul` — Hardware-accelerated matrix multiplication
- `get_performance_tips` — Get optimization recommendations

## 🔧 CLI Commands

```bash
# Hardware detection
uhcr hw
uhcr hw --json

# MCP server
uhcr mcp_start
uhcr mcp_start --transport http --port 3000

# Safety commands
uhcr safety status
uhcr safety test

# Plugin management
uhcr plugin list
uhcr plugin enable avx2_optimizer

# Benchmarking
uhcr benchmark --suite all
```

## 📚 Documentation

- **[Getting Started](https://vishveshjoshi89.github.io/UHCR-DOCS/getting-started/)** — Installation and first steps
- **[User Guide](https://vishveshjoshi89.github.io/UHCR-DOCS/user-guide/)** — JIT compilation, tensors, backends
- **[Safety Guide](https://vishveshjoshi89.github.io/UHCR-DOCS/safety/)** — W^X, integer checks, IR validation
- **[MCP Integration](https://vishveshjoshi89.github.io/UHCR-DOCS/mcp-integration/)** — AI agent integration
- **[API Reference](https://vishveshjoshi89.github.io/UHCR-DOCS/api-reference/)** — Complete API documentation
- **[Plugin Development](https://vishveshjoshi89.github.io/UHCR-DOCS/plugin-development/)** — Custom backends and kernels

## 🧪 Testing

```bash
# Run test suite
python -m pytest tests/

# Run UHCR 6.0 verification tests
python -m unittest uhcr.tests.test_uhcr6 -v

# With coverage
pytest --cov=uhcr --cov-report=html
```

## 🏗️ Architecture

UHCR 6.0 architecture:

```
┌─────────────────────────────────────────┐
│          Python API Layer               │
│  @uhcr.jit  uhcr.tensor  uhcr.detect   │
└─────────────────────────────────────────┘
                   ↓
┌─────────────────────────────────────────┐
│          IR Compiler & Optimizer        │
│   Static Validation → Optimization      │
└─────────────────────────────────────────┘
                   ↓
┌─────────────────────────────────────────┐
│         Native Code Generation          │
│  x86-64 | AArch64 | RISC-V | CUDA      │
└─────────────────────────────────────────┘
                   ↓
┌─────────────────────────────────────────┐
│    W^X Executable Memory + Safety       │
│   Integer Checks | Bounds Validation    │
└─────────────────────────────────────────┘
                   ↓
┌─────────────────────────────────────────┐
│          Hardware Execution             │
│   CPU (AVX2/NEON) | GPU (CUDA/ROCm)    │
└─────────────────────────────────────────┘
```

## 🤝 Contributing

Contributions welcome! Please see [CONTRIBUTING.md](https://github.com/VishveshJoshi89/UHCR/blob/main/CONTRIBUTING.md).

## 📄 License

UHCR is licensed under the Apache License 2.0. See [LICENSE](https://github.com/VishveshJoshi89/UHCR/blob/main/LICENSE) for details.

## 🔗 Links

- **Documentation:** https://vishveshjoshi89.github.io/UHCR-DOCS/
- **Repository:** https://github.com/VishveshJoshi89/UHCR
- **Issues:** https://github.com/VishveshJoshi89/UHCR/issues
- **PyPI:** https://pypi.org/project/uhcr/

## 🎉 What's New in 6.0

UHCR 6.0 is a major release focused on **safety, MCP integration, and production readiness**:

### Added
- Native safety library with ABI v6
- W^X executable memory protection
- Static IR validation with infinite loop detection
- Plugin permission policies
- Canonical MCP server (stdio + HTTP)
- Actual compilation telemetry APIs

### Changed
- Removed `-march=native` from distribution builds
- Portable baseline flags for wider compatibility

### Fixed
- C++ signed-overflow UB in integer multiplication
- INT64_MIN / -1 overflow in division
- x86-64 CMP + LOOP codegen for native execution

### Security
- W^X memory protection (never RWX)
- Plugin trust and permission enforcement
- Explicit native library fallback (not silent)

See [CHANGELOG.md](https://github.com/VishveshJoshi89/UHCR/blob/main/CHANGELOG.md) for complete version history.

---

**Made with ❤️ by [Vishvesh Joshi](https://github.com/VishveshJoshi89)**
