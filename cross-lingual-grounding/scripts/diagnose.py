"""Layer-by-layer check of the connection to api.typesafe.ai. Never prints the key.

Run:  source .keys && python3 scripts/diagnose.py
Reading the output: failure at DNS/TCP/TLS means network (key not involved);
a 401/403 from the key request means the key; 200 means both are fine.
"""
import os, socket, ssl, json, urllib.request, urllib.error
HOST = "api.typesafe.ai"
def step(name, fn):
    try:
        print(f"[ok]   {name}: {fn()}")
        return True
    except Exception as e:
        print(f"[FAIL] {name}: {type(e).__name__}: {e}")
        return False
key = os.environ.get("TYPESAFE_API_KEY", "")
print(f"key set: {bool(key)}, length: {len(key)}, has whitespace/newline: {key != key.strip()}")
if step("DNS", lambda: socket.gethostbyname_ex(HOST)[2]) \
   and step("TCP 443", lambda: socket.create_connection((HOST, 443), timeout=10).close() or "connected"):
    def tls():
        with socket.create_connection((HOST, 443), timeout=10) as s:
            with ssl.create_default_context().wrap_socket(s, server_hostname=HOST) as t:
                return t.version()
    if step("TLS handshake", tls):
        def get(k):
            req = urllib.request.Request(f"https://{HOST}/v1/models", headers={"Authorization": f"Bearer {k}"})
            try:
                return urllib.request.urlopen(req, timeout=20).status
            except urllib.error.HTTPError as e:
                return f"HTTP {e.code} {e.read().decode()[:200]}"
        step("GET /v1/models, your key", lambda: get(key.strip()))
        step("GET /v1/models, bogus key (baseline)", lambda: get("invalid"))
