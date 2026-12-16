#!/usr/bin/env python3
"""CPU preview of 1.7/Shaders/MoelotlBloodMist.frag.glsl.

Mirrors the value-noise / FBM / domain-warp math, the radial mask and the Fleck
fade (vColor.a = 1 - age / 0.5, solidTime=0).  Preview only: the real mist is
the GLSL shader compiled by Waylith in RimWorld.

Outputs (previews/):
  mist_shader_phases_1024.png  four ages on dark warm ground
  mist_shader_on_light_1024.png four ages on a light dry-grass-like background
  mist_shader_hero_512.png     512px hero at age 0.04s
and copies the hero to .screenshots/MoelotlBloodMist_preview.png.

Requires Pillow + numpy.  Run: python preview_mist_shader.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
MOD_ROOT = HERE.parents[1]
MASK_PATH = MOD_ROOT / "1.7" / "Textures" / "Moelotl_Fleck" / "MoelotlBloodMist.png"
PREVIEW_DIR = HERE / "previews"
SCREENSHOT_PREVIEW = MOD_ROOT / ".screenshots" / "MoelotlBloodMist_preview.png"

FADE_OUT = 0.5       # FleckDef fadeOutTime
AGERANGE = (0.0, 0.15, 0.30, 0.45)
DARK_BG = (29, 23, 21)
LIGHT_BG = (150, 130, 100)


def hash21(p: np.ndarray) -> np.ndarray:
    px = np.mod(p[..., 0] * np.float32(123.34), np.float32(1.0))
    py = np.mod(p[..., 1] * np.float32(456.21), np.float32(1.0))
    d = px * (px + np.float32(45.32)) + py * (py + np.float32(45.32))
    px = px + d
    py = py + d
    return np.mod(px * py, np.float32(1.0)).astype(np.float32)


def value_noise(p: np.ndarray) -> np.ndarray:
    i = np.floor(p)
    f = p - i
    u = f * f * (3.0 - 2.0 * f)
    a = hash21(i)
    b = hash21(i + np.array([1.0, 0.0], np.float32))
    c = hash21(i + np.array([0.0, 1.0], np.float32))
    d = hash21(i + np.array([1.0, 1.0], np.float32))
    return (a * (1.0 - u[..., 0]) + b * u[..., 0]) * (1.0 - u[..., 1]) + (c * (1.0 - u[..., 0]) + d * u[..., 0]) * u[..., 1]


def fbm(p: np.ndarray) -> np.ndarray:
    total = np.zeros(p.shape[:-1], np.float32)
    amp = np.float32(0.5)
    q = p.astype(np.float32).copy()
    rot = np.array([[0.80, 0.60], [-0.60, 0.80]], np.float32)
    for _ in range(4):
        total += amp * value_noise(q)
        q = np.einsum("ij,...j->...i", rot, q) * np.float32(2.03) + np.array([7.1, 3.7], np.float32)
        amp *= np.float32(0.5)
    return total


def smoothstep(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mist_rgba(mask_rgba: np.ndarray, t: float, age: float) -> tuple[np.ndarray, np.ndarray]:
    """Return float straight rgb (0..1) and fade-multiplied alpha after vColor."""
    h, w = mask_rgba.shape[:2]
    tint = mask_rgba[..., :3].astype(np.float32) / 255.0
    mask = mask_rgba[..., 3].astype(np.float32) / 255.0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (xx + 0.5) / w
    v = (yy + 0.5) / h
    c = np.stack([u - 0.5, v - 0.5], -1) * 2.0

    ca = np.float32(np.cos(t * 0.22)); sa = np.float32(np.sin(t * 0.22))
    qx = ca * c[..., 0] - sa * c[..., 1]
    qy = sa * c[..., 0] + ca * c[..., 1] - np.float32(t * 0.10)

    def fb(px, py):
        return fbm(np.stack([px.astype(np.float32), py.astype(np.float32)], -1))

    wa = fb(qx * 3.0 + 1.7, qy * 3.0 - t * 0.20) - 0.5
    wb = fb(qx * 3.2 - 4.1, qy * 3.2 + 9.3 - t * 0.30) - 0.5
    n = fb(qx * 4.8 + wa * 1.2, qy * 4.8 + wb * 1.2 - t * 0.40)
    wisp = fb(qx * 8.5 + 13.7 + t * 0.35, qy * 8.5 + 4.2 - t * 0.55)

    turb = np.clip(1.0 - np.abs(n - 0.48) * 3.3, 0.0, 1.0)
    density = mask * (0.15 + 0.85 * turb) * (0.70 + 0.30 * wisp)
    alpha = np.clip(density * 1.2, 0.0, 0.95)
    hi = smoothstep(0.22, 0.80, 1.0 - turb * 0.5)
    rgb = np.clip(tint * (0.55 + 0.90 * hi[..., None]) + np.array([0.06, 0.015, 0.015], np.float32) * hi[..., None], 0.0, 1.0)

    # Fleck fade: solidTime=0, fadeOutTime=0.5. The built-in shader multiplies
    # the whole RGBA by vColor; later SrcAlpha blending uses that alpha again.
    fade = float(np.clip(1.0 - age / FADE_OUT, 0.0, 1.0))
    return rgb * fade, alpha * fade


def composite(rgb: np.ndarray, alpha: np.ndarray, bg: tuple[int, int, int]) -> Image.Image:
    bgv = np.array(bg, np.float32) / 255.0
    out = rgb * alpha[..., None] + bgv * (1.0 - alpha[..., None])
    return Image.fromarray(np.clip(np.rint(out * 255.0), 0, 255).astype(np.uint8), "RGB")


def main() -> None:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    mask = np.asarray(Image.open(MASK_PATH).convert("RGBA"))
    for bg, name in ((DARK_BG, "mist_shader_phases_1024.png"), (LIGHT_BG, "mist_shader_on_light_1024.png")):
        sheet = Image.new("RGB", (256 * 4, 256), bg)
        for i, age in enumerate(AGERANGE):
            rgb, a = mist_rgba(mask, t=age + 0.05, age=age)
            sheet.paste(composite(rgb, a, bg), (i * 256, 0))
        sheet.save(PREVIEW_DIR / name)

    rgb, a = mist_rgba(mask, t=0.10, age=0.04)
    hero = composite(rgb, a, DARK_BG).resize((512, 512), Image.Resampling.LANCZOS)
    hero.save(PREVIEW_DIR / "mist_shader_hero_512.png")
    SCREENSHOT_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    hero.save(SCREENSHOT_PREVIEW)
    print("wrote mist previews; hero alpha range", float(a.min()), float(a.max()))


if __name__ == "__main__":
    main()
