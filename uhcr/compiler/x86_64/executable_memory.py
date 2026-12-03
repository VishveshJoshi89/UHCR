import ctypes
import sys
import platform

class ExecutableMemory:
    """Manages raw executable memory allocation and cleanup across platforms."""
    def __init__(self, size: int):
        self.size = size
        self.address = None
        self.system = platform.system()
        self._executable = False
        self._allocate()

    def _allocate(self):
        if self.system == "Windows":
            # Win32 VirtualAlloc (W^X: start as PAGE_READWRITE, never RWX)
            MEM_COMMIT = 0x1000
            MEM_RESERVE = 0x2000
            PAGE_READWRITE = 0x04
            
            kernel32 = ctypes.windll.kernel32
            VirtualAlloc = kernel32.VirtualAlloc
            VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong, ctypes.c_ulong]
            VirtualAlloc.restype = ctypes.c_void_p
            
            self.address = VirtualAlloc(None, self.size, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
            if not self.address:
                raise RuntimeError("Windows VirtualAlloc failed to allocate writable memory")
        else:
            # POSIX mmap
            # mmap(void *addr, size_t len, int prot, int flags, int fd, off_t offset)
            PROT_READ = 0x1
            PROT_WRITE = 0x2
            PROT_EXEC = 0x4
            MAP_PRIVATE = 0x02
            MAP_ANONYMOUS = 0x20 if self.system == "Linux" else 0x1000 # macOS anonymous flag is 0x1000
            
            try:
                libc = ctypes.CDLL(None)
            except Exception:
                try:
                    libc = ctypes.CDLL("libc.so.6")
                except Exception:
                    raise RuntimeError("Could not load POSIX libc for mmap")
            
            mmap = libc.mmap
            mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_size_t]
            mmap.restype = ctypes.c_void_p
            
            self.address = mmap(None, self.size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0)
            # mmap returns -1 (MAP_FAILED) on error, which translates to a high void pointer (e.g. 0xfffffffffffffff)
            if not self.address or self.address == ctypes.c_void_p(-1).value or self.address == 0xffffffffffffffff:
                raise RuntimeError("POSIX mmap failed to allocate writable memory")

    def make_executable(self):
        """Transitions memory from writable (RW) to executable (RX) to enforce W^X."""
        if self.address is None:
            raise RuntimeError("Memory already freed")
        if self._executable:
            return

        if self.system == "Windows":
            PAGE_EXECUTE_READ = 0x20
            old_protect = ctypes.c_ulong(0)
            kernel32 = ctypes.windll.kernel32
            VirtualProtect = kernel32.VirtualProtect
            VirtualProtect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong)]
            VirtualProtect.restype = ctypes.c_bool
            if not VirtualProtect(self.address, self.size, PAGE_EXECUTE_READ, ctypes.byref(old_protect)):
                raise RuntimeError("Windows VirtualProtect failed to transition memory to RX")
        else:
            PROT_READ = 0x1
            PROT_EXEC = 0x4
            try:
                libc = ctypes.CDLL(None)
            except Exception:
                libc = ctypes.CDLL("libc.so.6")
            mprotect = libc.mprotect
            mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
            mprotect.restype = ctypes.c_int
            if mprotect(self.address, self.size, PROT_READ | PROT_EXEC) != 0:
                raise RuntimeError("POSIX mprotect failed to transition memory to RX")

        self._executable = True

    def write(self, data: bytes):
        """Writes machine code bytes into the allocated writable memory buffer."""
        if self.address is None:
            raise RuntimeError("Memory already freed")
        if self._executable:
            raise RuntimeError("Cannot write to memory already sealed as executable (W^X)")
        if len(data) > self.size:
            raise ValueError(f"Data size {len(data)} exceeds allocated size {self.size}")
        ctypes.memmove(self.address, data, len(data))

    def get_function(self, ctypes_proto):
        """Seals memory as executable (RX) and returns a callable ctypes function wrapper."""
        if self.address is None:
            raise RuntimeError("Memory already freed")
        if not self._executable:
            self.make_executable()
        return ctypes_proto(self.address)

    def free(self):
        """Frees the executable memory back to the operating system."""
        if not self.address:
            return
        
        try:
            if self.system == "Windows":
                MEM_RELEASE = 0x8000
                kernel32 = ctypes.windll.kernel32
                VirtualFree = kernel32.VirtualFree
                VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong]
                VirtualFree.restype = ctypes.c_bool
                VirtualFree(self.address, 0, MEM_RELEASE)
            else:
                try:
                    libc = ctypes.CDLL(None)
                except Exception:
                    libc = ctypes.CDLL("libc.so.6")
                munmap = libc.munmap
                munmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
                munmap.restype = ctypes.c_int
                munmap(self.address, self.size)
        except (OSError, TypeError, ValueError):
            pass  # Interpreter shutting down, ctypes unavailable
            
        self.address = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.free()

    def __del__(self):
        # During interpreter shutdown, ctypes may be None
        if ctypes is None:
            return
        try:
            self.free()
        except Exception:
            pass
