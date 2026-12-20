#!/usr/bin/env python3
"""Mirror the public VPNGate CSV into a stable JSON feed hosted on GitHub."""
import csv
import io
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

URL = "https://www.vpngate.net/api/iphone/"
OUT = Path("data/servers.json")

def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "GatePersian-feed-mirror/1.0"})
    with urllib.request.urlopen(req, timeout=30) as response:
        raw = response.read().decode("utf-8-sig", errors="replace")
    lines = [line for line in raw.splitlines() if line.strip()]
    start = next((i for i, line in enumerate(lines)
                  if line.lstrip("#").startswith("HostName,")), None)
    if start is None:
        raise RuntimeError("VPNGate CSV header not found; refusing to overwrite the last good feed")
    # VPNGate prefixes its CSV header with '#'; DictReader treats that as part of the first column name.
    lines[start] = lines[start].lstrip("#")
    reader = csv.DictReader(io.StringIO("\n".join(lines[start:])))
    servers = []
    for row in reader:
        host = (row.get("HostName") or "").strip()
        ip = (row.get("IP") or "").strip()
        if not host or not ip:
            continue
        def number(*keys):
            for key in keys:
                value = (row.get(key) or "").strip()
                if value:
                    try:
                        return int(value)
                    except ValueError:
                        pass
            return 0
        servers.append({
            "host_name": host,
            "ip": ip,
            "country_long": (row.get("CountryLong") or "").strip(),
            "country_short": (row.get("CountryShort") or "").strip(),
            "sessions": number("NumVpnSessions"),
            "ping_ms": number("Ping"),
            "speed_bps": number("Speed"),
            "score": number(" score", "Score"),
            "openvpn_config": (row.get("OpenVPN_ConfigData_Base64") or "").strip(),
        })
    if not servers:
        raise RuntimeError("No valid VPNGate servers parsed; refusing to overwrite the last good feed")
    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "source": URL,
        "servers": servers,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Published {len(servers)} server records")

if __name__ == "__main__":
    main()
