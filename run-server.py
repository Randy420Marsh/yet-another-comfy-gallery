"""Serve the gallery with nothing but Python: python run-server.py"""
import argparse
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

PORT = 5500
ROOT = Path(__file__).parent.resolve()
IMAGE_DIRS = ("images", "comfy_images")
PAGES = {"/": "index.html", "/index.html": "index.html", "/single-image.html": "single-image.html"}
ALLOWED = {".webp", ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".avif"}


def list_images():
    """Return {path, size, mtime} for every image, in the format index.html expects."""
    out = []
    for folder in IMAGE_DIRS:
        for p in sorted((ROOT / folder).glob("*")):
            if p.is_file() and p.suffix.lower() in ALLOWED:
                st = p.stat()
                out.append({"path": f"{folder}/{p.name}", "size": st.st_size, "mtime": int(st.st_mtime)})
    return out


class Handler(SimpleHTTPRequestHandler):
    """Serves the pages, the images and the image list, and nothing else in the folder."""

    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      ".webp": "image/webp", ".avif": "image/avif"}

    def do_GET(self):
        if urlsplit(self.path).path == "/api/images":
            body = json.dumps(list_images()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store, must-revalidate")
            self.end_headers()
            self.wfile.write(body)
        else:
            super().do_GET()

    def send_head(self):
        if self.allowed_file() is None:
            self.send_error(404)
            return None
        return super().send_head()

    def translate_path(self, path):
        return str(self.allowed_file() or ROOT / "index.html")

    def allowed_file(self):
        """The file for this request, or None if it is not a page or an image."""
        path = unquote(urlsplit(self.path).path)
        if path in PAGES:
            return ROOT / PAGES[path]
        folder, _, name = path.lstrip("/").partition("/")
        if folder in IMAGE_DIRS and name and "/" not in name and "\\" not in name and "\0" not in name:
            file = ROOT / folder / name
            if file.suffix.lower() in ALLOWED and file.is_file():
                return file
        return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Serve the image gallery.")
    parser.add_argument("--host", default="127.0.0.1",
                        help="address to listen on; 0.0.0.0 shares the gallery with your network")
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()

    for folder in IMAGE_DIRS:
        (ROOT / folder).mkdir(exist_ok=True)

    with ThreadingHTTPServer((args.host, args.port), Handler) as httpd:
        print(f"Serving {len(list_images())} image(s) at http://localhost:{args.port}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
