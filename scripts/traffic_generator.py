#!/usr/bin/env python3
"""Synthetic traffic generator to populate Prometheus/Grafana RED metrics"""

import random
import sys
import time
import urllib.error
import urllib.request

# Weighted endpoint: 80% /api/health (200 or 503 if DB down), 10% 401, 10% 404
ENDPOINTS = [
    ("/api/health", 0.80),
    ("/api/tickets", 0.10),
    ("/api/does-not-exist", 0.10),
]

def pick_endpoint() -> str:
    paths = [e[0] for e in ENDPOINTS]
    weights = [e[1] for e in ENDPOINTS]
    return random.choices(paths, weights=weights, k=1)[0]

def main() -> int:
    base_url = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1").rstrip("/")
    interval = float(sys.argv[2] if len(sys.argv) > 2 else 0.5)
    
    print(f"🚦 Generating live traffic against {base_url} every {interval}s (Press Ctrl+C to stop)")
    count = 0
    status_counts: dict[int, int] = {}
    
    try:
        while True:
            count += 1
            path = pick_endpoint()
            url = f"{base_url}{path}"
            start = time.monotonic()
            
            try:
                with urllib.request.urlopen(url, timeout=3) as resp:
                    status = resp.status
            except urllib.error.HTTPError as err:
                status = err.code
            except (urllib.error.URLError, TimeoutError, OSError) as err:
                print(f"[{count}] GET {path} -> CONNECTION ERROR ({err})")
                time.sleep(interval)
                continue
            
            elapsed_ms = int((time.monotonic() - start) * 1000)
            status_counts[status] = status_counts.get(status, 0) + 1
            print(f"[{count}] GET {path:<20} -> HTTP {status} ({elapsed_ms}ms)")
            time.sleep(interval)
            
    except KeyboardInterrupt:
        print("\n🛑 Traffic generator stopped.")
        print(f"📊 Summary ({count} total requests): {status_counts}")
        return 0
if __name__ == "__main__":
    sys.exit(main())