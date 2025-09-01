#!/usr/bin/env python3
"""
Startup script for the Healthcare Chatbot application.
This script will start both the backend FastAPI server and serve the frontend.
"""

import os
import sys
import time
import subprocess
from threading import Thread
from http.server import HTTPServer, SimpleHTTPRequestHandler


def start_backend():
    """Start the FastAPI backend server"""
    print("Starting FastAPI backend server...")
    os.chdir("backend")
    subprocess.run([sys.executable, "main.py"])


def start_frontend(start_port=8080, max_attempts=5):
    """
    Start the frontend HTTP server
    
    Args:
        start_port (int): The first port to try
        max_attempts (int): Maximum number of ports to try
    """
    print("Starting frontend server...")
    
    # Get the project root directory
    project_root = os.path.dirname(os.path.abspath(__file__))
    static_dir = os.path.join(project_root, 'static')
    
    # Create a custom request handler that serves from the static directory
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=static_dir, **kwargs)
    
    for port in range(start_port, start_port + max_attempts):
        try:
            print(f"Attempting to start frontend server on port {port}...")
            server_address = ('', port)
            httpd = HTTPServer(server_address, Handler)
            print(f"\nFrontend server started successfully on port {port}")
            print(f"Open http://localhost:{port} in your browser to access the chatbot")
            httpd.serve_forever()
        except OSError as e:
            if "address already in use" in str(e).lower() or getattr(e, 'winerror', None) == 10013:
                print(f"Port {port} is in use, trying next port...")
                continue
            print(f"Failed to start server on port {port}: {e}")
            break
    else:
        print(f"\nError: Could not find an available port between {start_port} and {start_port + max_attempts - 1}")
        print("Please close any other applications using these ports and try again.")


def main():
    """Main function to start both servers"""
    print("Healthcare Chatbot Startup Script")
    print("================================")
    print("Note: For full AI functionality, set your GOOGLE_API_KEY in the .env file")
    print()
    
    # Start backend in a separate thread
    backend_thread = Thread(target=start_backend)
    backend_thread.daemon = True
    backend_thread.start()
    
    # Give backend time to start
    print("Waiting for backend to start...")
    time.sleep(5)
    
    # Start frontend
    start_frontend()


if __name__ == "__main__":
    main()
