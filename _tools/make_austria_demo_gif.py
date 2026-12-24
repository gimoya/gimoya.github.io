"""Capture the already-loaded Austria_3D_Poly Chrome view and write demo_gif/desktop.gif."""

from __future__ import annotations

import math
import subprocess
import tempfile
import time
from pathlib import Path

import ctypes
import win32gui
from PIL import Image, ImageGrab

OUT = Path(r"C:\GitHub\Austria_3D_Poly\public\demo_gif\desktop.gif")
DURATION_S = 5.0
FPS = 10
ZOOM_END = 1.5
OUT_W = 800  # output gif width
PAGE_URL_HINT = "Austria_3D_Poly"

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32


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
    delay_cs = int(round(100 / FPS))
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        names = []
        for i, frame in enumerate(frames):
            name = tmp_dir / f"{i:03d}.png"
            frame.save(name)
            names.append(str(name))
        subprocess.run(
            [
                "magick",
                "-delay",
                str(delay_cs),
                "-loop",
                "0",
                *names,
                "-colors",
                "128",
                "-layers",
                "Optimize",
                str(path),
            ],
            check=True,
        )


def find_chrome() -> int:
    found = []

    def enum_handler(hwnd, _):
        title = win32gui.GetWindowText(hwnd)
        if win32gui.IsWindowVisible(hwnd) and "Google Chrome" in title and PAGE_URL_HINT in title:
            found.append(hwnd)

    win32gui.EnumWindows(enum_handler, None)
    if not found:
        raise SystemExit("Loaded Austria_3D_Poly Chrome window not found")
    return found[0]


def foreground(hwnd: int) -> None:
    fg = win32gui.GetForegroundWindow()
    fg_tid = user32.GetWindowThreadProcessId(fg, None)
    cur_tid = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(cur_tid, fg_tid, True)
    win32gui.ShowWindow(hwnd, 5)
    win32gui.BringWindowToTop(hwnd)
    try:
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        pass
    user32.SwitchToThisWindow(hwnd, True)
    user32.AttachThreadInput(cur_tid, fg_tid, False)
    time.sleep(0.35)


def is_sky(rgb) -> bool:
    r, g, b = rgb[:3]
    return b > r + 20 and b > 120


def crop_page(img: Image.Image) -> Image.Image:
    px = img.load()
    w, h = img.size
    top = 0
    for y in range(h - 8):
        if all(is_sky(px[w // 2, y + k]) for k in range(8)):
            top = y
            break
    left = 0
    for x in range(w):
        if px[x, min(top + 8, h - 1)][:3] != (0, 0, 0):
            left = x
            break
    return img.crop((left, top, w, h)).convert("RGB")


def capture_loaded_page() -> Image.Image:
    hwnd = find_chrome()
    foreground(hwnd)
    title = win32gui.GetWindowText(hwnd)
    if PAGE_URL_HINT not in title:
        raise SystemExit("Chrome is not on the Austria_3D_Poly tab: " + title)
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    shot = ImageGrab.grab(bbox=(left, top, right, bottom), all_screens=True)
    img = crop_page(shot)
    if img.width != OUT_W:
        nh = int(round(img.height * (OUT_W / img.width)))
        img = img.resize((OUT_W, nh), Image.Resampling.LANCZOS)
    return img


def main() -> None:
    n_frames = int(DURATION_S * FPS)
    print("→ Austria_3D_Poly: loaded Chrome view")
    shot = capture_loaded_page()
    frames = zoom_frames(shot, n_frames)
    save_gif(frames, OUT)
    print(f"  wrote {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
