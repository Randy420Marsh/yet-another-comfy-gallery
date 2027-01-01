# app.py
from pathlib import Path
from flask import Flask, jsonify, send_from_directory, make_response, abort
import os

ROOT = Path(__file__).parent.resolve()
IMAGE_DIRS = ("images", "comfy_images")
ALLOWED = {".webp", ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".avif"}

app = Flask(__name__, static_folder=None)


@app.route("/")
@app.route("/index.html")
def index():
    return send_from_directory(ROOT, "index.html")


@app.route("/single-image.html")
def single_image():
    return send_from_directory(ROOT, "single-image.html")


@app.route("/<any(images, comfy_images):folder>/<path:filename>")
def images(folder, filename):
    # FIX: enforce ALLOWED extension — previously any file in the images dir
    # could be fetched directly (e.g. .txt, .sh) regardless of the ALLOWED set.
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED:
        abort(403)
    return send_from_directory(ROOT / folder, filename)


@app.route("/favicon.ico")
def favicon():
    return ("", 204)


def _scan_images():
    """Return list of {path, size, mtime} dicts for every allowed image file."""
    out = []
    for folder in IMAGE_DIRS:
        for p in sorted((ROOT / folder).glob("*")):
            if p.is_file() and p.suffix.lower() in ALLOWED:
                st = p.stat()
                out.append({
                    "path": f"{folder}/{p.name}",
                    "size": st.st_size,
                    "mtime": int(st.st_mtime),
                })
    return out


@app.route("/api/images")
def list_images():
    """Return every allowed image file in the image folders with size+mtime for cache-busting."""
    items = _scan_images()
    resp = make_response(jsonify(items))
    resp.headers["Cache-Control"] = "no-store, must-revalidate"
    return resp


if __name__ == "__main__":
    # FIX: debug mode via env var so it is not accidentally left on.
    # Set FLASK_DEBUG=1 in your shell to enable debug/reloader.
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"

    # FIX: guard startup check with `not debug or os.environ.get('WERKZEUG_RUN_MAIN')`
    # so the directory check only prints once even when the reloader is active.
    if not debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        for folder in IMAGE_DIRS:
            (ROOT / folder).mkdir(exist_ok=True)
        print(f"✅  Image folders ready — {len(_scan_images())} image(s) found.")

    app.run(host="127.0.0.1", port=8888, debug=debug)
