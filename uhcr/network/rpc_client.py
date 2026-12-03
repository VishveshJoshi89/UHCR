"""
JSON-RPC Client for UHCR Remote Execution

Provides a Python client to connect to UHCR RPC servers.
"""

import json
import socket
import requests
from typing import Any, Dict, Optional


class UHCRClient:
    """
    Client for connecting to UHCR RPC server.
    
    Supports both TCP and HTTP transport.
    """
    
    def __init__(self, host: str = 'localhost', port: int = 9000, 
                 transport: str = 'tcp'):
        """
        Create UHCR RPC client.
        
        Args:
            host: Server hostname
            port: Server port
            transport: 'tcp' or 'http'
        """
        self.host = host
        self.port = port
        self.transport = transport
        self.request_id = 0
        
        if transport == 'tcp':
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((host, port))
        elif transport == 'http':
            self.url = f'http://{host}:{port}'
        else:
            raise ValueError(f"Unknown transport: {transport}")
    
    def call(self, method: str, params: Optional[Dict] = None) -> Any:
        """
        Call a remote method.
        
        Args:
            method: Method name
            params: Method parameters (dict)
        
        Returns:
            Method result
        
        Raises:
            Exception: If RPC call fails
        """
        self.request_id += 1
        
        request = {
            'jsonrpc': '2.0',
            'id': self.request_id,
            'method': method,
            'params': params or {}
        }
        
        request_data = json.dumps(request)
        
        if self.transport == 'tcp':
            # Send request
            self.sock.sendall((request_data + '\n').encode('utf-8'))
            
            # Receive response
            response_data = b''
            while b'\n' not in response_data:
                chunk = self.sock.recv(4096)
                if not chunk:
                    raise ConnectionError("Connection closed")
                response_data += chunk
            
            response = json.loads(response_data.decode('utf-8').strip())
        
        elif self.transport == 'http':
            # Send HTTP POST
            http_response = requests.post(
                self.url,
                data=request_data,
                headers={'Content-Type': 'application/json'}
            )
            response = http_response.json()
        
        else:
            raise ValueError(f"Unknown transport: {self.transport}")
        
        # Check for errors
        if 'error' in response:
            error = response['error']
            raise Exception(f"RPC Error {error['code']}: {error['message']}")
        
        return response.get('result')
    
    def detect_hardware(self) -> Dict:
        """Detect remote hardware capabilities."""
        return self.call('detect_hardware')
    
    def get_optimal_backend(self) -> str:
        """Get optimal backend for remote hardware."""
        result = self.call('get_optimal_backend')
        return result['backend']
    
    def compile_function(self, code: str) -> Dict:
        """Compile a function on remote server."""
        return self.call('compile_function', {'code': code})
    
    def matrix_multiply(self, A: list, B: list) -> Dict:
        """Perform remote matrix multiplication."""
        return self.call('matrix_multiply', {'A': A, 'B': B})
    
    def benchmark(self, size: int = 64, iterations: int = 10) -> Dict:
        """Run benchmark on remote server."""
        return self.call('benchmark', {'size': size, 'iterations': iterations})
    
    def ping(self) -> Dict:
        """Ping the server."""
        return self.call('ping')
    
    def close(self):
        """Close the connection."""
        if self.transport == 'tcp' and hasattr(self, 'sock'):
            self.sock.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='UHCR RPC Client')
    parser.add_argument('--host', default='localhost', help='Server host')
    parser.add_argument('--port', type=int, default=9000, help='Server port')
    parser.add_argument('--transport', choices=['tcp', 'http'], default='tcp',
                       help='Transport protocol')
    
    args = parser.parse_args()
    
    # Connect and test
    print(f"Connecting to UHCR server at {args.host}:{args.port} ({args.transport})...")
    
    with UHCRClient(args.host, args.port, args.transport) as client:
        # Ping
        print("\n1. Ping server...")
        result = client.ping()
        print(f"   {result}")
        
        # Detect hardware
        print("\n2. Detect hardware...")
        hw = client.detect_hardware()
        print(f"   CPU: {hw['cpu']['brand']}")
        print(f"   Cores: {hw['cpu']['cores']}")
        print(f"   GPU: {hw['gpu']['name']}")
        print(f"   Memory: {hw['memory']['total_gb']:.2f} GB")
        
        # Get backend
        print("\n3. Get optimal backend...")
        backend = client.get_optimal_backend()
        print(f"   Backend: {backend}")
        
        # Benchmark
        print("\n4. Run benchmark (32×32 matrix)...")
        bench = client.benchmark(size=32, iterations=5)
        print(f"   Median: {bench['median_us']:.1f} μs")
        print(f"   Mean: {bench['mean_us']:.1f} μs")
        
        print("\n✓ All tests passed!")
