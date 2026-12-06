 <div align="center">

# UHCR
### Universal Hardware-Aware Compute Runtime

**One runtime. Multiple hardware capabilities. A Python-first development experience.**

A modular compute runtime designed to connect Python applications with hardware-aware execution, native compilation, tensor operations, extensible backends, and AI-agent integration.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Version](https://img.shields.io/badge/version-6.0.0-6366f1)](https://github.com/VishveshJoshi89/UHCR)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![PyPI](https://img.shields.io/pypi/v/uhcr?color=blue&logo=pypi)](https://pypi.org/project/uhcr/)
[![Documentation](https://img.shields.io/badge/Documentation-Explore-indigo)](https://vishveshjoshi89.github.io/UHCR-DOCS/)

[Documentation](https://vishveshjoshi89.github.io/UHCR-DOCS/) · [Quick Start](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/getting-started/quick-start) · [Report an Issue](https://github.com/VishveshJoshi89/UHCR/issues)

</div>

---

## What is UHCR?

**UHCR (Universal Hardware-Aware Compute Runtime)** is a Python-oriented compute runtime that provides hardware discovery, intermediate-representation-based compilation, runtime backend selection, tensor operations, and an extensible plugin architecture.

Modern computing environments contain different processors, instruction sets, accelerators, and execution environments. Making applications use these capabilities efficiently often requires developers to work with separate tools and hardware-specific implementations.

UHCR aims to bring these capabilities together behind a common runtime interface.

Its core design revolves around five ideas:

- **Discover:** Understand the capabilities of the machine.
- **Compile:** Represent supported computations through an intermediate representation and attempt native compilation.
- **Execute:** Select a compatible registered backend.
- **Extend:** Add functionality through plugins, kernels, and optimization passes.
- **Integrate:** Make runtime capabilities accessible to external applications and MCP-compatible AI agents.

UHCR is designed to complement the Python ecosystem rather than require developers to build their applications around a single hardware vendor.

## Core capabilities

| Component | Description |
|---|---|
| Hardware detection | CPU, instruction-set, GPU/runtime, memory, and platform discovery |
| JIT compilation | Python decorator, tracing, signature caching, and native compilation attempts |
| Intermediate representation | Typed IR, IR builder, optimization passes, and validation utilities |
| Backend system | Registry-based backend selection and execution |
| Tensor API | Aligned tensor storage, elementwise operations, and matrix multiplication |
| Plugin architecture | Extensible backend, kernel, and optimization-pass registration |
| Runtime safety | Selected integer and array-index checks |
| Native support | Optional C++ safety library and executable-memory utilities |
| MCP integration | JSON-RPC 2.0 server for compatible AI tools |
| Network components | Networking, coordination, serialization, and service modules |

---

## Quick start

### 1. Install UHCR

Install the package from PyPI:

```bash
pip install uhcr
```

Check the installed version:

```bash
uhcr --version
```

### 2. Your first JIT-compiled function

UHCR provides a Python decorator for attempting JIT compilation of supported functions.

```python
import uhcr


@uhcr.jit(eager=True)
def calculate(a: int, b: int) -> int:
    return (a + b) * 2


result = calculate(10, 5)

print(result)
# 30
```

**Understanding compilation behaviour:**

- `@uhcr.jit` uses lazy compilation by default.
- The default compilation threshold is three function calls.
- `eager=True` attempts compilation on the first call.
- Successfully compiled signatures are cached.
- Unsupported operations or signatures fall back to the original Python implementation.

The JIT implementation currently supports a subset of Python functionality. It should not be interpreted as a general-purpose compiler for arbitrary Python programs.

### 3. Detect your hardware

UHCR provides a hardware profile through its Python API.

```python
import uhcr

profile = uhcr.detect()

print("CPU:", profile.cpu.brand)
print("Architecture:", profile.architecture)
print("CPU Features:", profile.cpu.features)

print("GPU:", profile.gpu.name)
print("CUDA Available:", profile.gpu.cuda_available)

print("Total Memory:", profile.memory.total_bytes)
```

You can also use the CLI:

```bash
# Display hardware information
uhcr hw

# Export hardware information as JSON
uhcr hw --json

# Display capability fingerprint
uhcr hw --fingerprint
```

### 4. Work with tensors

UHCR includes a tensor API with aligned memory allocation and computational operations.

```python
import uhcr

a = uhcr.tensor([
    [1.0, 2.0],
    [3.0, 4.0]
])

b = uhcr.tensor([
    [5.0, 6.0],
    [7.0, 8.0]
])

# Elementwise addition
addition = a + b

# Matrix multiplication
multiplication = a.matmul(b, backend="auto")

print(addition)
print(multiplication)
```

Matrix multiplication supports three backend options:

| Backend | Behaviour |
|---|---|
| `auto` | Automatically chooses the available path |
| `native` | Requests the UHCR native matrix multiplication path |
| `blas` | Requests the NumPy-backed BLAS path |

Matrix multiplication currently requires two-dimensional matrices, matching data types, and compatible inner dimensions.

NumPy is optional. Install it to enable the NumPy conversion and BLAS functionality:

```bash
pip install numpy
```

---

## Architecture

UHCR is organized around a layered runtime architecture.

```mermaid
flowchart TD
    A["Python Applications"] --> B["UHCR Public API"]
    B --> C["Frontend and JIT"]
    C --> D["Intermediate Representation"]
    D --> E["Optimization and Validation"]
    E --> F["Runtime and Backend Selector"]

    F --> G["Generic CPU"]
    F --> H["AVX2 Backend"]
    F --> I["AVX-512-labelled Backend"]
    F --> J["CUDA Backend"]

    G --> K["Execution Environment"]
    H --> K
    I --> K
    J --> L["Supported GPU Operations"]

    C -. "Unsupported compilation" .-> M["Python Fallback"]
```

### Architectural layers

**1. Python API layer**

Provides the interfaces used by Python applications:

- `uhcr.jit()`
- `uhcr.tensor()`
- `uhcr.detect()`
- `uhcr.compile_ir()`
- `uhcr.get_runtime()`

**2. Frontend and compiler layer**

Responsible for translating supported operations into UHCR's intermediate representation.

It includes:

- Python tracing and type inference.
- Typed intermediate representation.
- IR construction.
- Optimization passes.
- Architecture-specific code-generation components.

**3. Runtime layer**

Coordinates runtime execution, backend selection, compilation, and memory management.

**4. Backend layer**

Provides registered implementations for supported execution paths.

**5. Extension layer**

Allows plugins to introduce additional backends, kernels, and optimization passes.

---

## Repository structure

The main package is organized into independent functional modules.

```text
UHCR/
│
├── uhcr/
│   ├── api/                  # Tensor and computational APIs
│   │
│   ├── backends/             # Backend interfaces and implementations
│   │
│   ├── benchmarks/           # Benchmark execution utilities
│   │
│   ├── cli/                  # Command-line interface
│   │
│   ├── compiler/
│   │   ├── aarch64/          # AArch64 compilation components
│   │   ├── frontend/         # Compiler frontend
│   │   ├── passes/           # IR optimization passes
│   │   ├── riscv/            # RISC-V code-generation components
│   │   └── x86_64/           # x86-64 code-generation components
│   │
│   ├── containerization/     # Docker and Kubernetes generators
│   │
│   ├── frontend/             # Python JIT integration
│   │
│   ├── hardware/             # Hardware capability detection
│   │
│   ├── mcp/                  # MCP server and tools
│   │
│   ├── native/               # Native C++ components
│   │
│   ├── network/              # Network services and coordination
│   │
│   ├── plugins/              # Built-in plugin interfaces
│   │
│   ├── runtime/              # Execution runtime and memory management
│   │
│   ├── security/             # Runtime safety utilities
│   │
│   └── storage/              # Memory pools and storage components
│
├── plugins/                  # Example and external plugin projects
│
├── tests/                    # Automated tests
│
├── benchmarks.md             # Recorded benchmark results
├── pyproject.toml             # Package and development configuration
├── LICENSE
└── README.md
```

---

## Hardware detection and backend support

UHCR uses capability-driven hardware discovery to understand the system on which it is running.

Hardware discovery and executable backend availability are separate concepts.

The current runtime registers the following execution backend paths:

| Backend | Current implementation |
|---|---|
| Generic CPU | Baseline CPU execution |
| AVX2 | AVX2-based CPU backend |
| AVX-512-labelled | Uses the AVX2 backend implementation |
| CUDA | CUDA execution path with limited supported IR operations |

The repository also contains architecture-specific compiler components for AArch64 and RISC-V, as well as GPU capability detection for technologies such as Vulkan, ROCm, and Metal.

However, detecting a hardware capability does not mean that a complete runtime execution backend exists for it.

For detailed compatibility information and known limitations, refer to the [Supported Platforms Guide](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/reference/supported-platforms).

---

## Plugin architecture

UHCR supports an extensible plugin system.

Plugins can register:

- Custom execution backends.
- Computational kernels.
- Intermediate-representation optimization passes.

A plugin uses a `plugin.toml` manifest.

Example:

```toml
[plugin]
name = "example-plugin"
version = "1.0.0"
entry_point = "example_plugin.main"
```

A plugin can implement the UHCR `Plugin` interface:

```python
from uhcr.plugins.base import Plugin


class ExamplePlugin(Plugin):

    @property
    def name(self) -> str:
        return "example-plugin"

    @property
    def version(self) -> str:
        return "1.0.0"

    def initialize(self, runtime) -> None:
        print("Example plugin initialized")
```

The plugin discovery system checks the project's `plugins/` directory and the user's `~/.uhcr/plugins/` directory by default.

**Security consideration:** Plugins execute as Python code inside the UHCR process. They are not isolated or sandboxed. Load only plugins you trust.

Learn more in the [Plugin Development Guide](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/plugin-development/overview).

---

## Runtime safety

UHCR contains safety-related utilities intended to improve the reliability of supported operations.

### Current safety mechanisms

| Mechanism | Purpose |
|---|---|
| Integer checks | Detect selected integer overflow and division errors |
| Array-index checks | Validate selected array index operations |
| Python fallback | Retain supported checks when the native library is unavailable |
| IR validation | Inspect IR structure, control flow, and selected static safety conditions |
| Executable memory | Use writable-to-executable memory transitions rather than persistent RWX memory |

The IR validator is available separately through:

```python
from uhcr.compiler.validator import validate_ir

result = validate_ir(function)

print("Valid:", result.valid)
print("Errors:", result.errors)
print("Warnings:", result.warnings)
```

IR validation is a separate operation and should not be assumed to run automatically whenever a runtime compilation is requested.

These features do not make UHCR a sandbox for arbitrary Python, native extensions, plugins, or untrusted network services.

Review the [Safety Guide](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/safety/overview) before using UHCR in security-sensitive environments.

---

## AI integration through MCP

UHCR includes a Model Context Protocol (MCP) server that allows compatible AI tools to interact with selected runtime capabilities.

The server uses JSON-RPC 2.0 and supports stdio and a minimal HTTP transport.

### Start the MCP server

Default stdio transport:

```bash
uhcr mcp_start --transport stdio
```

HTTP transport:

```bash
uhcr mcp_start --transport http --host 127.0.0.1 --port 3000
```

### Available tool categories

The MCP server exposes tools for:

- Hardware detection.
- Backend discovery.
- Plugin inspection and loading.
- IR compilation.
- Benchmark execution.
- Tensor addition.
- Matrix multiplication.
- Performance recommendations.
- Runtime-related telemetry.

The actual available tool schemas are provided by the MCP server.

### Security note

The built-in HTTP transport is minimal and does not provide built-in TLS or bearer-token authentication.

Keep it bound to loopback for local usage. Do not expose it directly to an untrusted network without an appropriately secured gateway and network access controls.

Read the [MCP Integration Guide](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/mcp-integration/overview).

---

## Command-line interface

UHCR provides a CLI for runtime inspection, development, and integration tasks.

| Command | Description |
|---|---|
| `uhcr --version` | Display UHCR version |
| `uhcr hw` | Detect system hardware |
| `uhcr hw --json` | Export hardware profile as JSON |
| `uhcr hw --fingerprint` | Display capability fingerprint |
| `uhcr info` | Display system information |
| `uhcr run app.py --jit` | Run a Python script with JIT enabled |
| `uhcr compile app.py` | Invoke the compilation command |
| `uhcr benchmark --list` | List benchmark suites |
| `uhcr benchmark --suite all` | Run all benchmark suites |
| `uhcr plugin list` | List available plugins |
| `uhcr safety status` | Display safety status |
| `uhcr build` | Build native safety libraries |
| `uhcr mcp_start` | Start MCP server |
| `uhcr docker app.py` | Generate Dockerfile |
| `uhcr k8s app.py --image example/app:latest` | Generate Kubernetes manifest |

For command-specific options:

```bash
uhcr --help
uhcr hw --help
uhcr mcp_start --help
```

---

## Installation from source

### Requirements

| Requirement | Version |
|---|---|
| Python | 3.10 or newer |
| CMake | 3.15 or newer, for native builds |
| C++ compiler | C++17 support, for native builds |

A C++ compiler and CMake are not required for using the basic Python package.

### Development setup

Clone the repository:

```bash
git clone https://github.com/VishveshJoshi89/UHCR.git

cd UHCR
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it:

Linux/macOS:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install development dependencies:

```bash
python -m pip install --upgrade pip

pip install -e ".[dev]"
```

### Optional dependency groups

UHCR defines several optional dependency groups.

| Extra | Purpose |
|---|---|
| `dev` | Testing, linting, formatting, and development tools |
| `network` | gRPC and HTTP-related dependencies |
| `enterprise` | Network and additional enterprise-related dependencies |
| `all` | Combined optional dependency group defined by the package |

Examples:

```bash
pip install -e ".[network]"
```

```bash
pip install -e ".[enterprise]"
```

```bash
pip install -e ".[all]"
```

### Optional native library build

UHCR includes a native C++ safety library.

To build it:

```bash
uhcr build
```

The native build requires CMake and a compatible C++17 compiler. The native library is optional; some safety functionality has Python fallback implementations.

---

## Benchmarks and performance

UHCR includes benchmarking utilities to help evaluate execution paths and compare implementations.

Run the available benchmark suites:

```bash
uhcr benchmark --list
```

Run the complete benchmark suite:

```bash
uhcr benchmark --suite all
```

Recorded measurements are available in [`benchmarks.md`](benchmarks.md).

### Important benchmarking considerations

Performance depends on:

- CPU architecture and instruction sets.
- Operating system and Python version.
- Input size and workload characteristics.
- Compilation and warm-up overhead.
- Selected backend.
- Availability of optional libraries such as NumPy.

UHCR is not intended to outperform every specialized library in every workload. In particular, tiny scalar operations may be dominated by native-call overhead, while matrix operations may benefit substantially from optimized BLAS implementations.

Always benchmark your own workloads before making performance decisions.

---

## Testing

UHCR uses pytest for its automated test suite.

Run the complete suite:

```bash
python -m pytest tests/
```

Run individual test modules:

```bash
python -m pytest tests/test_hardware.py

python -m pytest tests/test_tensor.py

python -m pytest tests/test_compiler.py
```

For a coverage report:

```bash
pytest --cov=uhcr --cov-report=html
```

---

## Documentation

The UHCR documentation website provides detailed explanations, guides, tutorials, API references, and troubleshooting resources.

| Documentation | Description |
|---|---|
| [Documentation Home](https://vishveshjoshi89.github.io/UHCR-DOCS/) | Explore the complete documentation |
| [Quick Start](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/getting-started/quick-start) | Your first UHCR application |
| [Installation](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/getting-started/installation) | Installation and setup |
| [Architecture](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/architecture/overview) | Understand the runtime architecture |
| [JIT Reference](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/api-reference/jit-decorator) | JIT decorator |
| [Tensor Reference](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/api-reference/tensor-api) | Tensor operations |
| [Plugin Development](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/plugin-development/overview) | Extend UHCR |
| [MCP Integration](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/mcp-integration/overview) | AI-agent integration |
| [Safety Guide](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/safety/overview) | Runtime safety |
| [Supported Platforms](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/reference/supported-platforms) | Hardware support and limitations |
| [Troubleshooting](https://vishveshjoshi89.github.io/UHCR-DOCS/docs/reference/troubleshooting) | Common problems and solutions |

---

## Contributing

Contributions are welcome!

You can contribute through:

- Bug reports.
- Feature requests.
- Compiler and backend improvements.
- Hardware compatibility improvements.
- Plugin development.
- Documentation improvements.
- Tests and performance investigations.

### Contribution workflow

1. Fork the repository.
2. Create a dedicated feature branch.
3. Make your changes.
4. Add or update tests.
5. Run the relevant test suite.
6. Submit a pull request with a clear explanation.

For bug reports, include the operating system, Python version, processor architecture, detected hardware, and relevant backend details whenever possible.

[Open an Issue](https://github.com/VishveshJoshi89/UHCR/issues)

---

## Project information

| Property | Details |
|---|---|
| Project | Universal Hardware-Aware Compute Runtime |
| Abbreviation | UHCR |
| Package | `uhcr` |
| Version in source metadata | `6.0.0` |
| Language | Python and C++ |
| Minimum Python version | 3.10 |
| License | Apache License 2.0 |

## License

UHCR is distributed under the **Apache License 2.0**.

See the [LICENSE](LICENSE) file for details.

---

<div align="center">

### Built for hardware-aware computing.

**UHCR — Universal Hardware-Aware Compute Runtime**

Developed by [Vishvesh Joshi](https://github.com/VishveshJoshi89)

[GitHub Repository](https://github.com/VishveshJoshi89/UHCR) · [Documentation](https://vishveshjoshi89.github.io/UHCR-DOCS/) · [PyPI Package](https://pypi.org/project/uhcr/)

</div>
