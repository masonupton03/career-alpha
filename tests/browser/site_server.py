"""A throwaway static server for a built copy of the site."""

import functools
import http.server
import threading

from build_site import build
from financeradar.config import ROOT


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".webmanifest": "application/manifest+json", ".js": "text/javascript"}

    def log_message(self, *args):
        pass

    def do_GET(self):
        # Always answer in full, so a file rewritten within a second is seen.
        del self.headers["If-Modified-Since"]
        self.server.paths.append(self.path)
        super().do_GET()


class Site:
    def __init__(self, folder, data=None, subdirectory=""):
        """Build into folder/subdirectory; `data` is (history_text, status_text)."""
        self.folder = folder
        self.out = folder / subdirectory if subdirectory else folder
        build(ROOT, self.out)
        if data:
            self.write(*data)
        handler = functools.partial(Handler, directory=str(folder))
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.server.paths = []
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/" + (f"{subdirectory}/" if subdirectory else "")
        self.running = True

    def write(self, history, status=None):
        (self.out / "data/history.csv").write_text(history, encoding="utf-8", newline="")
        if status is not None:
            (self.out / "data/status.json").write_text(status, encoding="utf-8")

    def stop(self):
        if self.running:
            self.server.shutdown()
            self.server.server_close()
            self.running = False
