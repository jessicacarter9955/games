"""Bounded same-origin frame discovery; no guessing or cross-origin access."""
import time
from urllib.parse import urlsplit, unquote


def exact_local_frame(url, entry, origin):
    u, e, o = urlsplit(url), urlsplit(entry), urlsplit(origin)
    return (u.scheme == o.scheme == "http" and u.hostname == o.hostname == "127.0.0.1"
            and u.port == o.port and unquote(u.path) == unquote(e.path))


def find_game_canvas(page, entry, trace, timeout=75, standalone=False):
    origin = page.url
    end = time.monotonic() + timeout
    last = []
    while time.monotonic() < end:
        last = []
        candidates = []
        for frame in page.frames:
            if standalone and frame != page.main_frame:
                continue
            if not standalone and frame == page.main_frame:
                continue
            u = urlsplit(frame.url)
            info = {"url": u.scheme + "://" + u.netloc + u.path, "canvases": []}
            last.append(info)
            if not exact_local_frame(frame.url, entry, origin):
                continue
            try:
                for canvas in frame.locator("canvas").all()[:16]:
                    box = canvas.bounding_box(timeout=1800)
                    if box:
                        info["canvases"].append(box)
                        if box["width"] >= 100 and box["height"] >= 100:
                            candidates.append((box["width"] * box["height"], frame, canvas))
            except Exception as exc:
                info["error"] = type(exc).__name__
        trace["frame_discovery"] = last[:40]
        if candidates:
            _, frame, canvas = max(candidates, key=lambda v:v[0])
            return frame, canvas
        page.wait_for_timeout(900)
    return None, None


def self_test():
    o = "http://127.0.0.1:8000/reskinner/"
    e = "/local-mirror/g/index.html"
    assert exact_local_frame("http://127.0.0.1:8000"+e+"?night_game=g",e,o)
    assert not exact_local_frame("http://127.0.0.1:8001"+e,e,o)
    assert not exact_local_frame("https://example.org"+e,e,o)
    assert not exact_local_frame("http://127.0.0.1:8000/extracted/other.html",e,o)
    print("PASS: exact frame origin and entry fixtures")


if __name__ == "__main__":
    self_test()
