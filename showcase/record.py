"""Records the moving pictures in the README from docs/, frame by frame.

pip install playwright pillow       # uses the Chrome that is installed
python showcase/record.py           # everything
python showcase/record.py look      # contact sheets in .cache, to check the scenes
python showcase/record.py banner genuine
"""

import functools
import http.server
import io
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image
from playwright.sync_api import TimeoutError, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FPS = 14
ARGS = ["--enable-gpu", "--ignore-gpu-blocklist", "--hide-scrollbars"] + (
    ["--use-angle=d3d11"] if sys.platform == "win32" else []
)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def open_page(browser, width, height):
    page = browser.new_page(viewport={"width": width, "height": height})
    page.on("pageerror", lambda e: print("page error:", e, flush=True))
    page.on("console", lambda m: m.type == "error" and print("console:", m.text[:300], flush=True))
    for attempt in range(3):  # three.js and the fonts come from a CDN
        page.goto(f"http://127.0.0.1:{PORT}/?capture")
        try:
            page.wait_for_function("window.ready", timeout=30_000)
            return page
        except TimeoutError:
            print("page not ready, loading it again", flush=True)
    sys.exit("the page never became ready")


def grab(page, script):
    page.evaluate(script)
    return Image.open(io.BytesIO(page.screenshot(type="jpeg", quality=96))).convert("RGB")


def film(page, name, script, seconds, quality=74, width=None):
    """`script` contains %s, the position in the loop from 0 to 1."""
    count = round(seconds * FPS)
    frames = [grab(page, script % (i / count)) for i in range(count)]
    if width:  # PyPI refuses to show a picture above 5 MB
        frames = [f.resize((width, width * f.height // f.width), Image.LANCZOS) for f in frames]
    path = ASSETS / f"{name}.webp"
    frames[0].save(
        path, save_all=True, append_images=frames[1:], duration=round(1000 / FPS), loop=0, quality=quality, method=4
    )
    print(f"{path.name}: {count} frames, {path.stat().st_size / 1e6:.1f} MB", flush=True)


def look(browser, ids):
    page = open_page(browser, 1280, 640)
    shots = [grab(page, f"shot.clip('{i}', {u})") for i in ids for u in (0.25, 0.52, 0.8)]
    save(shots, "-".join(ids), 3, 640)


def look_small(browser):
    page = open_page(browser, 390, 780)
    save([grab(page, f"shot.clip('{c['id']}', 0.8)") for c in page.evaluate("shot.chapters")], "phone", 7, 300)
    page = open_page(browser, 1600, 600)
    wide = [grab(page, f"shot.journey({t})") for t in (0.1, 0.4, 0.57)]
    save([*wide, grab(page, "shot.banner(0.5)")], "wide", 2, 800)


def save(shots, name, across, width):
    shots = [s.resize((width, width * s.height // s.width)) for s in shots]
    height = shots[0].height
    sheet = Image.new("RGB", (across * width, -(-len(shots) // across) * height))
    for i, s in enumerate(shots):
        sheet.paste(s, (i % across * width, i // across * height))
    path = ROOT / ".cache" / f"look-{name}.jpg"
    sheet.save(path, quality=88)
    print(path)


def record(name):
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", args=ARGS)
        if name.startswith("look:"):
            look(browser, name[5:].split(","))
        elif name == "look-small":
            look_small(browser)
        elif name == "banner":
            film(open_page(browser, 1600, 600), name, "shot.banner(%s)", 8)
        elif name == "journey":
            film(open_page(browser, 1280, 640), name, "shot.journey(%s)", 20, 60, width=1120)
        elif name == "phone":
            film(open_page(browser, 390, 780), name, "shot.journey(%s)", 16, 70)
        else:
            page = open_page(browser, 1280, 640)
            seconds = next(c["seconds"] for c in page.evaluate("shot.chapters") if c["id"] == name)
            film(page, name, f"shot.clip('{name}', %s)", seconds, 64 if seconds > 12 else 74)
        browser.close()


if __name__ == "__main__":
    names = sys.argv[1:]
    if names == ["look"]:
        names = ["look:heights,thermometer,balance", "look:genuine,pressure", "look:mistakes,registry", "look-small"]
    if len(names) == 1:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT / "docs"))
        PORT = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        record(names[0])
    else:
        names = names or [
            "journey",
            "phone",
            "banner",
            "heights",
            "thermometer",
            "balance",
            "genuine",
            "pressure",
            "mistakes",
            "registry",
        ]
        with ThreadPoolExecutor(4) as pool:  # four browsers at a time
            codes = list(pool.map(lambda n: subprocess.call([sys.executable, __file__, n]), names))
        if any(codes):
            sys.exit("a recording failed")
