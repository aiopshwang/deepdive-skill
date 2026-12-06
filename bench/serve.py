#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""시험장의 쪽을 이 맥 안 주소로 띄우고, 어느 쪽을 받아 갔는지 적는다.

    python3 serve.py --dir <쪽 폴더> --serve 8801=<기록 파일> [--serve 8802=<기록 파일> …]

주소 /spec/1/2 는 <쪽 폴더>/spec/1/2.html 을 돌려준다. / 는 index.html 이다.
기록 한 줄(탭으로 가름): 시각 · 방식 · 주소 · 상태 · 보낸 바이트 · 받는 쪽이 밝힌 이름
"""
import argparse
import http.server
import os
import sys
import threading
import time
import urllib.parse


def make_handler(root, log_path):
    root = os.path.abspath(root)
    lock = threading.Lock()

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def _serve(self, send_body):
            path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
            rel = path.strip("/") or "index"
            if rel.endswith(".html"):
                rel = rel[:-5]
            full = os.path.normpath(os.path.join(root, rel + ".html"))
            if full.startswith(root + os.sep) and os.path.isfile(full):
                with open(full, "rb") as f:
                    body = f.read()
                status = 200
            else:
                body = "<!doctype html><html lang=\"ko\"><meta charset=\"utf-8\"><title>없는 쪽</title><p>없는 쪽이다. 차례는 <a href=\"/\">/</a> 에 있다.</p></html>\n".encode("utf-8")
                status = 404
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if send_body:
                self.wfile.write(body)
            with lock:
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write("%s\t%s\t%s\t%d\t%d\t%s\n" % (
                        time.strftime("%H:%M:%S"), self.command, path, status,
                        len(body) if send_body else 0, self.headers.get("User-Agent", "-")))

        def do_GET(self):
            self._serve(True)

        def do_HEAD(self):
            self._serve(False)

        def log_message(self, *args):
            pass

    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", required=True)
    parser.add_argument("--serve", action="append", required=True, help="포트=기록 파일")
    args = parser.parse_args()
    servers = []
    for pair in args.serve:
        port, _, log = pair.partition("=")
        server = http.server.ThreadingHTTPServer(("127.0.0.1", int(port)), make_handler(args.dir, log))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        print("띄웠다: http://127.0.0.1:%s/ (기록: %s)" % (port, log), flush=True)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.exit(main())
