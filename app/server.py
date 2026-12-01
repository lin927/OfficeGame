"""本地页面：实时看姿势搭档。默认只监听本机。"""

import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app.pipeline import ROOT, Pipeline

PORT = int(os.environ.get("PORT", "8765"))
PIPELINE = None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/stream.mjpg":
            self._stream()
            return
        if path == "/api/state":
            state, _ = PIPELINE.snapshot()
            body = json.dumps(state, ensure_ascii=False).encode("utf-8")
            self._bytes(200, "application/json; charset=utf-8", body)
            return
        if path in ("/", "/index.html"):
            self._file("web/index.html", "text/html; charset=utf-8")
            return
        if path == "/style.css":
            self._file("web/style.css", "text/css; charset=utf-8")
            return
        if path == "/main.js":
            self._file("web/main.js", "text/javascript; charset=utf-8")
            return
        self._bytes(404, "text/plain; charset=utf-8", "没有这个页面".encode("utf-8"))

    def _file(self, relative, content_type):
        full = os.path.join(ROOT, relative)
        with open(full, "rb") as handle:
            self._bytes(200, content_type, handle.read())

    def _bytes(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _stream(self):
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            while True:
                _, jpeg = PIPELINE.snapshot()
                if jpeg is None:
                    time.sleep(0.05)
                    continue
                self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n")
                self.wfile.flush()
                time.sleep(0.05)
        except (BrokenPipeError, ConnectionResetError):
            return


def main():
    global PIPELINE
    PIPELINE = Pipeline(os.environ.get("RTSP_URL", ""))
    PIPELINE.start()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"门口姿势搭档 http://127.0.0.1:{PORT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        PIPELINE.stop()
        PIPELINE.join(timeout=3)
        server.server_close()


if __name__ == "__main__":
    main()
