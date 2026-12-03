"""Capture each linked app/webmap page and write demo_gif/desktop.gif (5s, zoom to 150%)."""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(r"c:\GitHub")
DURATION_S = 5.0
FPS = 10
ZOOM_END = 1.5
VIEWPORT = {"width": 1280, "height": 720}
OUT_W = 800  # output gif width

TARGETS = [
    (ROOT / "get_garmin", "https://getgarmin.tiroltrailhead.com/"),
    (ROOT / "noexif_geotagging", "https://tiroltrailhead.com/noexif_geotagging"),
    (ROOT / "jump_volume_calculator", "https://tiroltrailhead.com/jump_volume_calculator"),
    (
        ROOT / "glb-extractor",
        "https://tiroltrailhead.com/glb-extractor/tools/extract_glb_models.html",
    ),
    (ROOT / "webmaps" / "chaser", "https://tiroltrailhead.com/webmaps/chaser/"),
    (ROOT / "webmaps" / "forchet", "https://tiroltrailhead.com/webmaps/forchet/map.html"),
    (
        ROOT / "webmaps" / "elba_trails",
        "https://tiroltrailhead.com/webmaps/elba_trails/map.html",
    ),
    (
        ROOT / "webmaps" / "trailspotting",
        "https://tiroltrailhead.com/webmaps/trailspotting/",
    ),
    (
        ROOT / "webmaps" / "legacy_trails",
        "https://tiroltrailhead.com/webmaps/legacy_trails/",
    ),
    (ROOT / "webmaps" / "TheHunt25", "https://tiroltrailhead.com/webmaps/TheHunt25/"),
    (
        ROOT / "webmaps" / "gpx_blinduro",
        "https://tiroltrailhead.com/webmaps/gpx_blinduro/",
    ),
]


def ease_in_out(t: float) -> float:
    return 0.5 - 0.5 * math.cos(math.pi * t)


def zoom_frames(base: Image.Image, n: int) -> list[Image.Image]:
    w, h = base.size
    frames: list[Image.Image] = []
    for i in range(n):
        t = ease_in_out(i / max(n - 1, 1))
        scale = 1.0 + (ZOOM_END - 1.0) * t
        cw = max(1, int(round(w / scale)))
        ch = max(1, int(round(h / scale)))
        left = (w - cw) // 2
        top = (h - ch) // 2
        crop = base.crop((left, top, left + cw, top + ch))
        frames.append(crop.resize((w, h), Image.Resampling.LANCZOS))
    return frames


def save_gif(frames: list[Image.Image], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    delay_ms = int(round(1000 / FPS))
    # Quantize once for smaller palette-shared GIF
    q = [f.convert("P", palette=Image.Palette.ADAPTIVE, colors=128) for f in frames]
    q[0].save(
        path,
        save_all=True,
        append_images=q[1:],
        duration=delay_ms,
        loop=0,
        optimize=True,
        disposal=2,
    )


def capture(page, url: str) -> Image.Image:
    page.goto(url, wait_until="domcontentloaded", timeout=90_000)
    try:
        page.wait_for_load_state("networkidle", timeout=20_000)
    except Exception:
        pass
    page.wait_for_timeout(2500)
    # dismiss common cookie / consent overlays if present
    for sel in (
        "button:has-text('Accept')",
        "button:has-text('OK')",
        "button:has-text('Got it')",
        "#cookie-accept",
        ".cookie-accept",
    ):
        try:
            btn = page.locator(sel).first
            if btn.is_visible(timeout=500):
                btn.click(timeout=1000)
                page.wait_for_timeout(400)
        except Exception:
            pass
    png = page.screenshot(type="png", full_page=False)
    img = Image.open(__import__("io").BytesIO(png)).convert("RGB")
    # normalize width
    if img.width != OUT_W:
        nh = int(round(img.height * (OUT_W / img.width)))
        img = img.resize((OUT_W, nh), Image.Resampling.LANCZOS)
    return img


def main() -> None:
    n_frames = int(DURATION_S * FPS)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport=VIEWPORT,
            device_scale_factor=1,
            locale="en-US",
        )
        page = context.new_page()
        for root, url in TARGETS:
            out = root / "demo_gif" / "desktop.gif"
            print(f"→ {root.name}: {url}")
            try:
                shot = capture(page, url)
                frames = zoom_frames(shot, n_frames)
                save_gif(frames, out)
                print(f"  wrote {out} ({out.stat().st_size // 1024} KB)")
            except Exception as exc:
                print(f"  FAILED: {exc}")
        browser.close()


if __name__ == "__main__":
    main()
