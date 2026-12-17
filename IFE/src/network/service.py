import ipaddress
import socket
import time


def parse_targets(raw: str, maximum: int) -> list[str]:
    targets = [x.strip() for line in raw.splitlines() for x in line.split(",") if x.strip()]
    if not targets: raise ValueError("Enter at least one target")
    if len(targets) > maximum: raise ValueError(f"Maximum {maximum} targets allowed")
    for target in targets:
        host = target.strip("[]")
        try: ipaddress.ip_address(host)
        except ValueError:
            if len(host) > 253 or not all(part and len(part) <= 63 and part.replace("-", "").isalnum() for part in host.rstrip(".").split(".")):
                raise ValueError(f"Invalid target: {target}")
    return list(dict.fromkeys(targets))


def probe(target: str) -> dict:
    started = time.monotonic()
    try:
        ip = socket.gethostbyname(target); sock = socket.create_connection((target, 443), timeout=2); sock.close()
        return {"target": target, "reachable": True, "resolved_ip": ip, "latency_ms": round((time.monotonic()-started)*1000), "error": None}
    except OSError as exc:
        try: ip = socket.gethostbyname(target)
        except OSError: ip = None
        return {"target": target, "reachable": False, "resolved_ip": ip, "latency_ms": None, "error": str(exc)[:255]}

