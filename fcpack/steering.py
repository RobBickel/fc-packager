"""DASH-IF content steering service (architecture §1.3): python3 -m fcpack.steering [port] [cdn=health_url ...]

Players fetch it before start and every TTL; the response reorders CDNs ("service locations"). Health-checked CDNs keep
their configured order; failing ones move to the back (still listed as a last resort).
"""
import http.server, json, sys, threading, time, urllib.request


def priority(configured, healthy):
    return [c for c in configured if c in healthy] + [c for c in configured if c not in healthy]


def steering_response(order, ttl, reload_uri):
    # Both spellings: DASH-IF / dash.js read SERVICE-LOCATION-PRIORITY; Shaka (4.16) reads PATHWAY-PRIORITY for DASH too.
    return {"VERSION": 1, "TTL": ttl, "RELOAD-URI": reload_uri, "SERVICE-LOCATION-PRIORITY": order, "PATHWAY-PRIORITY": order}


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8095
    cdns = dict(a.split("=", 1) for a in sys.argv[2:])  # name=health URL, in default priority order
    healthy = set(cdns)

    def check():
        while True:
            ok = set()
            for name, url in cdns.items():
                try:
                    with urllib.request.urlopen(url, timeout=2) as r:
                        if r.status < 500: ok.add(name)
                except Exception:
                    pass
            healthy.clear(); healthy.update(ok); time.sleep(5)
    threading.Thread(target=check, daemon=True).start()

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps(steering_response(priority(list(cdns), healthy), 30, f"http://localhost:{port}/v1/steer")).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(body)
    http.server.ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()


if __name__ == "__main__":
    main()
