"""A small stock service: GET shows how many pieces are left, POST sells one."""

import sqlite3
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

port, database_file = int(sys.argv[1]), sys.argv[2]
started = time.monotonic()


class Stock(BaseHTTPRequestHandler):
    """Answers /ready and /<product>."""

    def answer(self, status: int, text: str) -> None:
        """Sends a short text."""
        self.send_response(status)
        self.end_headers()
        self.wfile.write(text.encode())

    def do_GET(self) -> None:
        """Shows the pieces of a product. /ready says 503 until the service is warm."""
        if self.path == "/ready":
            # A real service would load data or open connections here.
            warm = time.monotonic() - started > 1
            self.answer(200 if warm else 503, "ready" if warm else "still starting")
            return
        with sqlite3.connect(database_file) as database:
            row = database.execute("SELECT pieces FROM stock WHERE name = ?", (self.path[1:],)).fetchone()
        self.answer(200 if row else 404, str(row[0]) if row else "unknown product")

    def do_POST(self) -> None:
        """Sells one piece."""
        with sqlite3.connect(database_file) as database:
            database.execute("UPDATE stock SET pieces = pieces - 1 WHERE name = ?", (self.path[1:],))
        self.answer(200, "sold")


HTTPServer(("127.0.0.1", port), Stock).serve_forever()
