#!/usr/bin/env python3
"""Post-deployment smoke test: polls /api/health until UP + DB CONNECTED."""

import json
import sys
import time
import urllib.error
import urllib.request

def main() -> int:
    # 1. Require a base URL argument (eg, http://13.48.x.x)
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <base_url> [max_attempts] [delay_seconds]", file=sys.stderr)
        return 2
    
    base_url = sys.argv[1].rstrip("/")
    health_url = f"{base_url}/api/health"
    max_attempts = int(sys.argv[2]) if len(sys.argv) > 2 else 18
    delay_seconds = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    
    print(f"🩺 Running post-deploy smoke test against: {health_url}")
    print(f"   (Up to {max_attempts} attempts, {delay_seconds}s apart)")
    
    for attempt in range(1, max_attempts + 1):
        start = time.monotonic()
        try:
            with urllib.request.urlopen(health_url, timeout=5) as response:
                elapsed_ms = int((time.monotonic() - start) * 1000)
                body = response.read().decode("utf-8")
                data = json.loads(body)
                
                if (
                    response.status == 200
                    and data.get("status") == "UP"
                    and data.get("database") == "CONNECTED"
                ):
                    print(
                        f"✅ Attempt {attempt}/{max_attempts}: HTTP {response.status} | "
                        f"status={data['status']} | db={data['database']} | {elapsed_ms}ms"
                    )
                    print("🎉 Deployment verified healthy and live!")
                    return 0
                
                print(f"⚠️ Attempt {attempt}/{max_attempts}: Unexpected payload: {body}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as err:
            print(f"⏳ Attempt {attempt}/{max_attempts}: Not ready yet ({err})")
            
        if attempt < max_attempts:
            time.sleep(delay_seconds)
            
    print(f"❌ Smoke test failed after {max_attempts} attempts: {health_url}", file=sys.stderr)
    return 1

if __name__ == "__main__":
    sys.exit(main())