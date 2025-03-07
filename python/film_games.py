"""Films the saved games in the 3D house. Run save_games.py first, or use the games that are already there.

lie     the clearest lie, first as the hunter hears it, then again with the truth
belief  a lie to a hunter that never met a liar; its rooms glow with what its memory believes
before  game 1 of two players that never learned anything
after   game 1 of a trained pair

Chrome draws every picture on the graphics card (see replay/), and ffmpeg makes the film.
With --watch nothing is filmed: open the link in your browser and the games play live.
"""
import argparse
import http.server
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

root = Path(__file__).resolve().parent.parent
folder = root / "results" / "games"
# How wide each film is, and how many pictures it has per second.
clips = {"lie": (720, 20), "belief": (720, 20), "before": (480, 12), "after": (480, 12)}


class Studio(http.server.SimpleHTTPRequestHandler):
    """Gives Chrome the files it needs, and takes the pictures it sends back."""
    protocol_version = "HTTP/1.1"
    pictures, finished, message = None, threading.Event(), ""

    def __init__(self, *args):
        super().__init__(*args, directory=root)

    def log_message(self, *args):
        pass

    def do_POST(self):
        data = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path.startswith("/frame/"):
            (Studio.pictures / f"{int(self.path[7:]):05}.png").write_bytes(data)
        else:
            Studio.message = "" if self.path == "/done" else data.decode()
            Studio.finished.set()
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()


def film(clip, address):
    wide, rate = clips[clip]
    chrome = next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser"))), None)
    if chrome is None or shutil.which("ffmpeg") is None:
        raise SystemExit("Filming needs Chrome and ffmpeg. --watch works in any browser.")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        Studio.pictures = Path(work) / "pictures"
        Studio.pictures.mkdir()
        Studio.finished.clear()
        browser = subprocess.Popen([chrome, "--headless=new", "--ignore-gpu-blocklist", "--enable-gpu", "--use-gl=angle",
                                    "--use-angle=gl", f"--user-data-dir={work}/chrome",
                                    f"{address}?clip={clip}&record={rate}&wide={wide}"],
                                   stderr=subprocess.DEVNULL)
        in_time = Studio.finished.wait(300)
        browser.terminate()
        browser.wait()
        if Studio.message or not in_time:
            raise SystemExit(f"{clip}: {Studio.message or 'Chrome took more than 5 minutes'}")
        path = folder / f"{clip}.webp"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-threads", "4", "-framerate", str(rate),
                        "-i", f"{Studio.pictures}/%05d.png", "-c:v", "libwebp_anim", "-q:v", "92",   # below 90, spots appear
                        "-loop", "0", str(path)], check=True)
        seconds = len(list(Studio.pictures.iterdir())) / rate
    print(f"{path.relative_to(root)}: {seconds:.0f} seconds, {path.stat().st_size / 1e6:.1f} MB", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--clips", nargs="+", default=list(clips), choices=clips)
    parser.add_argument("--watch", action="store_true", help="play the games in your browser instead")
    options = parser.parse_args()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 8000 if options.watch else 0), Studio)
    address = f"http://127.0.0.1:{server.server_port}/replay/house.html"
    if options.watch:
        print("Open one of these, and stop with Ctrl+C:", *(f"{address}?clip={clip}" for clip in clips), sep="\n")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    else:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        for clip in options.clips:
            film(clip, address)
