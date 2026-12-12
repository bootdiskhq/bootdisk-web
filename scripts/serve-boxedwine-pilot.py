#!/usr/bin/env python3
"""Lokal server for Boxedwine-pilotbygget. Lytter bare på 127.0.0.1.

    python scripts/serve-boxedwine-pilot.py dist/boxedwine-pilot --port 8794

Piloten trenger ingen spesielle headere; serveren setter bare riktig MIME-type for .wasm og
skiller HTML/JS/JSON (alltid kontrollert på nytt) fra de hashlåste kjørefilene (kan bufres).
"""
from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm", ".js": "text/javascript"}

    def end_headers(self) -> None:
        pinned = self.path.startswith("/lab/boxedwine/kjorefiler/")
        self.send_header("Cache-Control", "public, max-age=86400" if pinned else "no-cache")
        super().end_headers()

    def handle(self) -> None:
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass  # nettleseren avbrøt nedlastingen (Avbryt, navigasjon)

    def log_message(self, format: str, *args) -> None:
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("directory")
    parser.add_argument("--port", type=int, default=8794)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, directory=args.directory))
    print(f"http://localhost:{args.port}/index.html?entry=kcd-16-2001--K38", flush=True)
    server.serve_forever()
