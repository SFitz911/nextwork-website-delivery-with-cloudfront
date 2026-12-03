#!/usr/bin/env python3
"""Secret mission (adapted): compare serving methods. On AWS you'd compare the S3 website endpoint with the
CloudFront URL from several regions. Locally I measure a plain origin server vs. a caching proxy
(the CDN idea: serve repeat requests from a nearby cache instead of the origin)."""
import http.server, threading, time, urllib.request, functools, os

ORIGIN_DELAY = 0.05  # pretend the origin is far away (50 ms per request)


class Origin(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        time.sleep(ORIGIN_DELAY)
        return super().do_GET()
    def log_message(self, *a):
        pass


class Edge(http.server.BaseHTTPRequestHandler):
    cache = {}
    def do_GET(self):
        hit = self.path in self.cache
        if not hit:
            self.cache[self.path] = urllib.request.urlopen(f"http://127.0.0.1:{ORIGIN_PORT}{self.path}").read()
        self.send_response(200); self.send_header("X-Cache", "Hit from cloudfront" if hit else "Miss from cloudfront"); self.end_headers()
        self.wfile.write(self.cache[self.path])
    def log_message(self, *a):
        pass


def serve(handler, port):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def bench(url, n=20):
    t = time.perf_counter()
    for _ in range(n):
        urllib.request.urlopen(url).read()
    return (time.perf_counter() - t) / n * 1000


if __name__ == "__main__":
    ORIGIN_PORT, EDGE_PORT = 8701, 8702
    serve(functools.partial(Origin, directory=os.path.join(os.path.dirname(__file__), "site")), ORIGIN_PORT)
    serve(Edge, EDGE_PORT)
    direct = bench(f"http://127.0.0.1:{ORIGIN_PORT}/index.html")
    cdn = bench(f"http://127.0.0.1:{EDGE_PORT}/index.html")
    print(f"origin direct: {direct:.1f} ms/request   via cache: {cdn:.1f} ms/request   speed-up: {direct / cdn:.1f}x")
    assert cdn < direct, "cache should be faster"
    print("PASS: cached edge beats the origin on repeat requests")
