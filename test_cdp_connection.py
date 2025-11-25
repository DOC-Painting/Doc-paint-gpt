import requests
import sys
import socket
import time

def check_port(host, port):
    print(f"Checking {host}:{port}...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        if result == 0:
            print(f"✅ Port {port} is open")
            return True
        else:
            print(f"❌ Port {port} is closed (error code: {result})")
            return False
    except Exception as e:
        print(f"❌ Error checking port: {e}")
        return False

def check_cdp_endpoint(url):
    print(f"\nChecking CDP endpoint at {url}...")
    try:
        response = requests.get(f"{url}/json/version", timeout=5)
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {response.headers}")
        print(f"Response Body: {response.text}")
        
        if response.status_code == 200:
            data = response.json()
            ws_url = data.get("webSocketDebuggerUrl")
            print(f"✅ WebSocket URL found: {ws_url}")
            return True
        else:
            print("❌ Failed to get valid response")
            return False
    except requests.exceptions.ConnectionError as e:
        print(f"❌ Connection Error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")
    return False

if __name__ == "__main__":
    print("--- CDP Connection Diagnostic ---")
    
    # Check port 9222 (Host mapped port)
    if check_port("localhost", 9222):
        check_cdp_endpoint("http://localhost:9222")
    
    print("\n--- Done ---")