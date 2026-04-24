import sys
import os
import logging

# Setup path to backend
sys.path.append(os.path.join(os.getcwd(), "backend"))
from ai_tools.proxy_manager import proxy_manager

logging.basicConfig(level=logging.INFO)

def test_proxy_rotation():
    print("--- TESTING PROXY ROTATION & HEALTH ---")
    
    # 1. Fetch
    proxy_manager.fetch_proxies(force=True)
    
    # 2. Test getting a proxy
    for i in range(3):
        p = proxy_manager.get_proxy()
        print(f"Request {i+1} : Using Proxy {p}")
        
        # Simulate report (Assume success)
        if p:
            proxy_manager.report_status(p["http"], True)

    # 3. Test Regional
    print("\n--- TESTING REGIONAL REQUEST ---")
    p_uk = proxy_manager.get_proxy(region="UK")
    print(f"UK Specific Request (or Premium fallback): {p_uk}")

if __name__ == "__main__":
    test_proxy_rotation()
