"""
Phase 3: JSON-RPC Server for Remote Execution

Provides network access to UHCR compilation and execution services.
Supports both TCP sockets and HTTP transport.
"""

import json
import socket
import threading
import traceback
from typing import Any, Dict, Optional, Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
import sys
import os

# Import UHCR components
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import uhcr


class JSONRPCError:
    """JSON-RPC error codes."""
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603


class UHCRRPCServer:
    """
    JSON-RPC 2.0 server for UHCR remote execution.
    
    Provides methods for:
    - Hardware detection
    - Code compilation
    - Matrix operations
    - Benchmarking
    """
    
    def __init__(self, host: str = 'localhost', port: int = 9000):
        self.host = host
        self.port = port
        self.methods: Dict[str, Callable] = {}
        self.running = False
        
        # Register RPC methods
        self._register_methods()
    
    def _register_methods(self):
        """Register available RPC methods."""
        self.methods['detect_hardware'] = self._detect_hardware
        self.methods['get_optimal_backend'] = self._get_optimal_backend
        self.methods['compile_function'] = self._compile_function
        self.methods['matrix_multiply'] = self._matrix_multiply
        self.methods['benchmark'] = self._benchmark
        self.methods['ping'] = self._ping
    
    def _detect_hardware(self, params: Dict) -> Dict:
        """Detect hardware capabilities."""
        try:
            profile = uhcr.detect()
            return {
                'cpu': {
                    'brand': profile.cpu.brand,
                    'cores': profile.cpu.cores,
                    'threads': profile.cpu.threads,
                    'features': profile.cpu.features
                },
                'gpu': {
                    'name': profile.gpu.name,
                    'vendor': profile.gpu.vendor,
                    'vram_gb': (profile.gpu.vram_bytes or 0) / (1024**3),
                    'vulkan': profile.gpu.vulkan_available
                },
                'memory': {
                    'total_gb': profile.memory.total_bytes / (1024**3),
                    'available_gb': profile.memory.available_bytes / (1024**3)
                }
            }
        except Exception as e:
            raise Exception(f"Hardware detection failed: {e}")
    
    def _get_optimal_backend(self, params: Dict) -> Dict:
        """Get optimal backend for current hardware."""
        try:
            backend = uhcr.get_optimal_backend()
            return {'backend': backend}
        except Exception as e:
            raise Exception(f"Backend selection failed: {e}")
    
    def _compile_function(self, params: Dict) -> Dict:
        """Compile a function (placeholder for Phase 2)."""
        code = params.get('code')
        if not code:
            raise ValueError("Missing 'code' parameter")
        
        # Placeholder response
        return {
            'success': True,
            'message': 'Compilation endpoint ready (Phase 2 integration pending)',
            'code_length': len(code)
        }
    
    def _matrix_multiply(self, params: Dict) -> Dict:
        """Perform matrix multiplication."""
        import numpy as np
        
        A_data = params.get('A')
        B_data = params.get('B')
        
        if not A_data or not B_data:
            raise ValueError("Missing matrix data (A or B)")
        
        A = np.array(A_data, dtype=np.float32)
        B = np.array(B_data, dtype=np.float32)
        
        # Use UHCR tensor API
        a_tensor = uhcr.tensor(A.tolist())
        b_tensor = uhcr.tensor(B.tolist())
        
        result = a_tensor.matmul(b_tensor)
        
        return {
            'result': result.to_numpy().tolist(),
            'shape': result.shape
        }
    
    def _benchmark(self, params: Dict) -> Dict:
        """Run a benchmark."""
        import time
        import numpy as np
        
        size = params.get('size', 64)
        iterations = params.get('iterations', 10)
        
        # Create random matrices
        A = np.random.rand(size, size).astype(np.float32)
        B = np.random.rand(size, size).astype(np.float32)
        
        # Warm-up
        _ = np.matmul(A, B)
        
        # Benchmark
        times = []
        for _ in range(iterations):
            start = time.perf_counter()
            _ = np.matmul(A, B)
            end = time.perf_counter()
            times.append((end - start) * 1_000_000)  # Convert to microseconds
        
        return {
            'size': size,
            'iterations': iterations,
            'times_us': times,
            'median_us': float(np.median(times)),
            'mean_us': float(np.mean(times)),
            'std_us': float(np.std(times))
        }
    
    def _ping(self, params: Dict) -> Dict:
        """Simple ping to check server is alive."""
        return {'pong': True, 'message': 'UHCR RPC server is running'}
    
    def handle_request(self, request_data: str) -> str:
        """
        Handle a JSON-RPC request.
        
        Args:
            request_data: JSON-RPC request string
        
        Returns:
            JSON-RPC response string
        """
        try:
            request = json.loads(request_data)
        except json.JSONDecodeError:
            return json.dumps({
                'jsonrpc': '2.0',
                'error': {
                    'code': JSONRPCError.PARSE_ERROR,
                    'message': 'Parse error'
                },
                'id': None
            })
        
        # Validate request
        if not isinstance(request, dict):
            return json.dumps({
                'jsonrpc': '2.0',
                'error': {
                    'code': JSONRPCError.INVALID_REQUEST,
                    'message': 'Invalid request'
                },
                'id': None
            })
        
        jsonrpc = request.get('jsonrpc')
        method = request.get('method')
        params = request.get('params', {})
        req_id = request.get('id')
        
        # Check JSON-RPC version
        if jsonrpc != '2.0':
            return json.dumps({
                'jsonrpc': '2.0',
                'error': {
                    'code': JSONRPCError.INVALID_REQUEST,
                    'message': 'Invalid JSON-RPC version'
                },
                'id': req_id
            })
        
        # Check method exists
        if method not in self.methods:
            return json.dumps({
                'jsonrpc': '2.0',
                'error': {
                    'code': JSONRPCError.METHOD_NOT_FOUND,
                    'message': f'Method not found: {method}'
                },
                'id': req_id
            })
        
        # Execute method
        try:
            result = self.methods[method](params)
            return json.dumps({
                'jsonrpc': '2.0',
                'result': result,
                'id': req_id
            })
        except Exception as e:
            return json.dumps({
                'jsonrpc': '2.0',
                'error': {
                    'code': JSONRPCError.INTERNAL_ERROR,
                    'message': str(e),
                    'data': traceback.format_exc()
                },
                'id': req_id
            })
    
    def start_tcp(self):
        """Start TCP socket server."""
        self.running = True
        
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind((self.host, self.port))
            sock.listen(5)
            
            print(f"UHCR RPC Server listening on {self.host}:{self.port} (TCP)")
            print("Available methods:", ', '.join(self.methods.keys()))
            print("Press Ctrl+C to stop")
            
            while self.running:
                try:
                    client, addr = sock.accept()
                    print(f"Connection from {addr}")
                    
                    # Handle client in separate thread
                    thread = threading.Thread(
                        target=self._handle_tcp_client,
                        args=(client,)
                    )
                    thread.daemon = True
                    thread.start()
                except KeyboardInterrupt:
                    print("\nShutting down...")
                    self.running = False
                    break
    
    def _handle_tcp_client(self, client: socket.socket):
        """Handle a TCP client connection."""
        try:
            while True:
                # Read request (newline-delimited)
                data = b''
                while b'\n' not in data:
                    chunk = client.recv(4096)
                    if not chunk:
                        return
                    data += chunk
                
                request_data = data.decode('utf-8').strip()
                if not request_data:
                    continue
                
                # Handle request
                response = self.handle_request(request_data)
                
                # Send response
                client.sendall((response + '\n').encode('utf-8'))
        except Exception as e:
            print(f"Client error: {e}")
        finally:
            client.close()


class UHCRHTTPHandler(BaseHTTPRequestHandler):
    """HTTP handler for JSON-RPC requests."""
    
    rpc_server: UHCRRPCServer = None
    
    def do_POST(self):
        """Handle POST request."""
        content_length = int(self.headers['Content-Length'])
        request_data = self.rfile.read(content_length).decode('utf-8')
        
        # Handle request
        response = self.rpc_server.handle_request(request_data)
        
        # Send response
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(response.encode('utf-8'))
    
    def log_message(self, format, *args):
        """Suppress default logging."""
        pass


def start_http_server(host: str = 'localhost', port: int = 9000):
    """Start HTTP server for JSON-RPC."""
    rpc_server = UHCRRPCServer(host, port)
    
    UHCRHTTPHandler.rpc_server = rpc_server
    httpd = HTTPServer((host, port), UHCRHTTPHandler)
    
    print(f"UHCR RPC Server listening on http://{host}:{port} (HTTP)")
    print("Available methods:", ', '.join(rpc_server.methods.keys()))
    print("Press Ctrl+C to stop")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        httpd.shutdown()


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='UHCR JSON-RPC Server')
    parser.add_argument('--host', default='localhost', help='Host to bind to')
    parser.add_argument('--port', type=int, default=9000, help='Port to bind to')
    parser.add_argument('--transport', choices=['tcp', 'http'], default='tcp',
                       help='Transport protocol')
    
    args = parser.parse_args()
    
    if args.transport == 'tcp':
        server = UHCRRPCServer(args.host, args.port)
        server.start_tcp()
    else:
        start_http_server(args.host, args.port)
