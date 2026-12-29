from pathlib import Path
import tempfile

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SVG = ROOT / "assets" / "profile-banner.svg"
OUTPUT = ROOT / "assets" / "profile-hero.gif"

# The source SVG uses an 8-second motion cycle. Capture one complete loop
# so the GIF returns to its first frame without a visible jump.
FRAME_COUNT = 32
CYCLE_SECONDS = 8.0
WIDTH, HEIGHT = 1200, 380
OUTPUT_WIDTH = 720
OUTPUT_HEIGHT = round(HEIGHT * OUTPUT_WIDTH / WIDTH)
PALETTE_COLOURS = 96

with tempfile.TemporaryDirectory() as tmp:
    frames = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(
            viewport={"width": WIDTH, "height": HEIGHT},
            device_scale_factor=1,
            reduced_motion="no-preference",
        )
        page.goto(SVG.as_uri(), wait_until="load")
        page.wait_for_timeout(150)
        for index in range(FRAME_COUNT):
            timestamp = index * CYCLE_SECONDS / FRAME_COUNT
            page.evaluate(
                "(t) => document.documentElement.setCurrentTime(t)",
                timestamp,
            )
            page.wait_for_timeout(20)
            shot = Path(tmp) / f"frame-{index:03d}.png"
            page.screenshot(path=str(shot), animations="allow")
            frames.append(Image.open(shot).convert("RGB"))
        browser.close()

    resized = [
        frame.resize((OUTPUT_WIDTH, OUTPUT_HEIGHT), Image.Resampling.LANCZOS)
        for frame in frames
    ]
    palette = resized[0].quantize(
        colors=PALETTE_COLOURS,
        method=Image.Quantize.MEDIANCUT,
    )
    indexed = [
        frame.quantize(palette=palette, dither=Image.Dither.NONE)
        for frame in resized
    ]
    indexed[0].save(
        OUTPUT,
        format="GIF",
        save_all=True,
        append_images=indexed[1:],
        duration=round(CYCLE_SECONDS * 1000 / FRAME_COUNT),
        loop=0,
        optimize=True,
        disposal=1,
    )

# Switch the README to the rendered GIF after a successful render.
readme_path = ROOT / "README.md"
readme = readme_path.read_text(encoding="utf-8")
readme = readme.replace(
    '<a href="./assets/profile-banner.svg" title="Open the animated vector source"><img src="./assets/profile-banner.svg" alt="Dhanush — AI systems and backend engineering" width="100%" /></a>',
    '<a href="./assets/profile-banner.svg" title="Open the vector source"><img src="./assets/profile-hero.gif" alt="Animated 3D network core — Dhanush, AI systems and backend engineering" width="100%" /></a>',
)
readme_path.write_text(readme, encoding="utf-8")

print(f"Rendered {FRAME_COUNT} frames to {OUTPUT} ({OUTPUT.stat().st_size:,} bytes)")
