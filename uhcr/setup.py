#!/usr/bin/env python3
"""
UHCR 6.0 Setup Script

This setup script builds the native C++ safety library during package installation.
"""

import os
import subprocess
import sys
from pathlib import Path

from setuptools import setup
from setuptools.command.build_ext import build_ext
from setuptools.command.install import install


class BuildNativeExtension(build_ext):
    """Custom build command that compiles the native safety library."""

    def run(self):
        """Build the native library using CMake."""
        native_dir = Path(__file__).parent / "native"
        build_script = native_dir / "build_native.py"

        if not build_script.exists():
            print("Warning: Native build script not found. Skipping native build.")
            print("The package will use Python fallback for safety checks.")
            super().run()
            return

        print("=" * 70)
        print("Building UHCR native safety library...")
        print("=" * 70)

        try:
            # Run the native build script
            result = subprocess.run(
                [sys.executable, str(build_script)],
                cwd=str(native_dir),
                capture_output=True,
                text=True,
                timeout=300,
            )

            if result.returncode == 0:
                print("✓ Native library built successfully")
                print(result.stdout)
            else:
                print("✗ Native library build failed")
                print(result.stderr)
                print("\nWarning: Continuing installation with Python fallback.")
                print("For full performance and security, install build dependencies:")
                print("  - CMake >= 3.15")
                print("  - C++ compiler with C++17 support")
                print("  - Build tools (make, ninja, or MSVC)")

        except subprocess.TimeoutExpired:
            print("✗ Native library build timed out (>5 minutes)")
            print("Continuing with Python fallback.")
        except Exception as e:
            print(f"✗ Native library build error: {e}")
            print("Continuing with Python fallback.")

        super().run()


class CustomInstall(install):
    """Custom install command that ensures native library is built."""

    def run(self):
        """Run the installation with native build."""
        # Build extensions first
        self.run_command("build_ext")
        # Then run standard install
        super().run()


if __name__ == "__main__":
    setup(
        cmdclass={
            "build_ext": BuildNativeExtension,
            "install": CustomInstall,
        }
    )
