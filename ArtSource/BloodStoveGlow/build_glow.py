#!/usr/bin/env python3
"""LEGACY INITIAL-DRAFT TOOL -- DO NOT RUN AGAINST THE CURRENT ART.

This script produces the early procedural 7-branch SVG draft with a baked
three-layer Gaussian glow. The current master is the user-refined PSD and the
runtime MoelotlBloodFlameGlow shader (see README.md + export_psd.py), using a
different silhouette, colour and straight-alpha texture. Running this script
overwrites 1.7/Textures/Moelotl_Glow/MoelotlBloodStove_Glow_Red.png with the
old baked-glow draft. Kept for provenance only.

Rebuild the (old) Blood Fiend Furnace red flame glow texture.

Input : MoelotlBloodStove_Glow_Red.svg  (pure-colour vector, no filters)
Output: 1.7/Textures/Moelotl_Glow/MoelotlBloodStove_Glow_Red.png
        previews/*.png                  (review sheets, not loaded by the game)

The game draws this with ShaderTypeDefOf.MoteGlow, whose ShaderDef uses an
Additive blend.  The texture therefore follows the upstream Axolotl glow
convention: opaque RGBA with a black outer field; brightness lives in RGB and
alpha is always 255.  Do not replace this with an alpha-transparent PNG.

Requirements: Python 3.10+, Pillow, numpy.
Run from any directory: python build_glow.py
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
MOD_ROOT = HERE.parents[1]
SVG_PATH = HERE / "MoelotlBloodStove_Glow_Red.svg"
TEXTURE_PATH = MOD_ROOT / "1.7" / "Textures" / "Moelotl_Glow" / "MoelotlBloodStove_Glow_Red.png"
PREVIEW_DIR = HERE / "previews"

SIZE = 512
SUPERSAMPLE = 4

# Pure silhouette colour (also the fill of the SVG) -> vivid blood-red.
BODY = (255, 44, 32)
# Three additive halo layers: warm near edge -> blood red -> deep wine red.
GLOW_LAYERS = (
    # (sigma px at 512, weight, colour)
    (5.0, 0.62, (255, 94, 40)),    # hot orange-red rim hugging the tongues
    (15.0, 0.46, (255, 36, 30)),   # bright red mid halo
    (38.0, 0.50, (128, 0, 14)),    # wide, dark blood haze
)


def parse_svg_path(d: str, cubic_steps: int = 40) -> list[tuple[float, float]]:
    """Parse the absolute M/L/C/Z commands used by the source SVG."""
    tokens = re.findall(r"[MLCZ]|-?\d+(?:\.\d+)?", d)
    i = 0
    cmd = None
    pts: list[tuple[float, float]] = []
    cur: tuple[float, float] | None = None
    start: tuple[float, float] | None = None
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
        if cmd == "M":
            cur = (float(tokens[i]), float(tokens[i + 1]))
            i += 2
            start = cur
            pts = [cur]
            cmd = "L"  # implicit lineto after moveto
        elif cmd == "L":
            cur = (float(tokens[i]), float(tokens[i + 1]))
            i += 2
            pts.append(cur)
        elif cmd == "C":
            p1 = (float(tokens[i]), float(tokens[i + 1]))
            p2 = (float(tokens[i + 2]), float(tokens[i + 3]))
            p3 = (float(tokens[i + 4]), float(tokens[i + 5]))
            i += 6
            assert cur is not None
            for k in range(1, cubic_steps + 1):
                t = k / cubic_steps
                u = 1.0 - t
                pts.append((
                    u ** 3 * cur[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * cur[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1],
                ))
            cur = p3
        elif cmd == "Z":
            if pts:
                pts.append(start)
            cmd = None
        else:
            raise ValueError(f"unsupported SVG path command: {cmd!r}")
    return pts


def render_silhouette(size: int = SIZE, supersample: int = SUPERSAMPLE) -> np.ndarray:
    """Rasterise every filled path into a float mask (0..1), honouring the SVG viewBox."""
    tree = ET.parse(SVG_PATH)
    root = tree.getroot()
    vb = [float(v) for v in root.attrib["viewBox"].split()]
    min_x, min_y, vb_w, vb_h = vb
    canvas = size * supersample
    kx = canvas / vb_w
    ky = canvas / vb_h
    alpha = Image.new("L", (canvas, canvas), 0)
    draw = ImageDraw.Draw(alpha)
    path_count = 0
    for el in root.iter():
        if not el.tag.endswith("path") or "d" not in el.attrib:
            continue
        pts = parse_svg_path(el.attrib["d"])
        draw.polygon([((x - min_x) * kx, (y - min_y) * ky) for x, y in pts], fill=255)
        path_count += 1
    if path_count == 0:
        raise RuntimeError(f"no <path> elements found in {SVG_PATH}")
    alpha = alpha.resize((size, size), Image.Resampling.LANCZOS)
    return np.asarray(alpha, dtype=np.float32) / 255.0


def blur_mask(mask: np.ndarray, sigma: float) -> np.ndarray:
    src = Image.fromarray(np.clip(mask * 255.0 + 0.5, 0, 255).astype(np.uint8), "L")
    return np.asarray(src.filter(ImageFilter.GaussianBlur(radius=sigma)), dtype=np.float32) / 255.0


def compose_texture() -> Image.Image:
    """Flat red silhouette + three gaussian halo layers -> opaque RGB(A) texture."""
    mask = render_silhouette()
    layers = [(blur_mask(mask, sigma), weight, colour) for sigma, weight, colour in GLOW_LAYERS]

    rgb = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    for ch in range(3):
        halo = np.zeros((SIZE, SIZE), dtype=np.float32)
        for blurred, weight, colour in layers:
            halo += blurred * (weight * colour[ch])
        rgb[..., ch] = np.clip(BODY[ch] * mask + (1.0 - mask) * halo, 0.0, 255.0)

    rgba = np.dstack([rgb.astype(np.uint8), np.full((SIZE, SIZE), 255, dtype=np.uint8)])
    return Image.fromarray(rgba, "RGBA")


def add_on(background: tuple[int, int, int], texture: Image.Image) -> Image.Image:
    """Preview only: simulate the shader's Additive blend (dst + texture RGB, clamped)."""
    dst = np.asarray(Image.new("RGB", texture.size, background), dtype=np.int32)
    src = np.asarray(texture.convert("RGB"), dtype=np.int32)
    return Image.fromarray(np.clip(dst + src, 0, 255).astype(np.uint8), "RGB")


def main() -> None:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    texture = compose_texture()
    TEXTURE_PATH.parent.mkdir(parents=True, exist_ok=True)
    texture.save(TEXTURE_PATH, format="PNG", optimize=True)

    # Review previews: additive on black / on dark warm scene, plus actual-ish game sizes.
    add_on((0, 0, 0), texture).save(PREVIEW_DIR / "glow_red_on_black_512.png")
    add_on((29, 23, 21), texture).save(PREVIEW_DIR / "glow_red_on_scene_512.png")
    sheet_arr = np.asarray(Image.new("RGB", (512, 128), (29, 23, 21)), dtype=np.int32).copy()
    for i, sz in enumerate((96, 64)):
        small = np.asarray(texture.convert("RGB").resize((sz, sz), Image.Resampling.LANCZOS), dtype=np.int32)
        x, y = 16 + i * 112, (128 - sz) // 2
        sheet_arr[y:y + sz, x:x + sz] = np.clip(sheet_arr[y:y + sz, x:x + sz] + small, 0, 255)
    Image.fromarray(sheet_arr.astype(np.uint8), "RGB").save(PREVIEW_DIR / "glow_red_game_sizes.png")

    arr = np.asarray(texture)
    print(f"wrote {TEXTURE_PATH} ({TEXTURE_PATH.stat().st_size} bytes)")
    print(f"size={texture.size} mode={texture.mode} alpha={arr[..., 3].min()}..{arr[..., 3].max()}")
    print(f"rgb min/max={arr[..., :3].min()}/{arr[..., :3].max()}  corners={arr[0,0].tolist()} {arr[-1,-1].tolist()}")


if __name__ == "__main__":
    main()
