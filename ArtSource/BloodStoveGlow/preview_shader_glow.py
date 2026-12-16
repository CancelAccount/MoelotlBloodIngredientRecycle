#!/usr/bin/env python3
"""CPU preview of MoelotlBloodFlameGlow.frag.glsl (no Photoshop/runtime needed).

Reads the *no-glow* straight-alpha texture (RGB = constant body colour, alpha =
silhouette mask) and reproduces the shader's 5-ring x 8-direction alpha diffusion
plus its time-driven breathing/flicker.  This is a look-dev preview, not the
game's renderer: the real result is the GLSL shader compiled by Waylith at
runtime.  Same constants as ArtSource/BloodStoveGlow/... and 1.7/Shaders/.

Outputs (previews/):
  shader_glow_on_black_512.png     additive result over pure black (RGB)
  shader_glow_on_scene_512.png     additive result over dark warm background
  shader_glow_game_sizes.png       96 px / 64 px over the scene background
  shader_glow_phases.png           t=0.0 / 0.9 / 1.8 s phase strip (256 px each)
and copies the 512 scene preview to .screenshots/MoelotlBloodStove_Glow_Red_preview.png.

Requires Pillow + numpy only.  Run: python preview_shader_glow.py
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
MOD_ROOT = HERE.parents[1]
TEXTURE_PATH = MOD_ROOT / "1.7" / "Textures" / "Moelotl_Glow" / "MoelotlBloodStove_Glow_Red.png"
PREVIEW_DIR = HERE / "previews"
SCREENSHOT_PREVIEW = MOD_ROOT / ".screenshots" / "MoelotlBloodStove_Glow_Red_preview.png"
SCENE_BG = (29, 23, 21)

# Must mirror 1.7/Shaders/MoelotlBloodFlameGlow.frag.glsl.
RADII = (3.0, 7.0, 12.0, 20.0, 32.0, 46.0, 62.0)   # texels at 512
WEIGHTS = (0.045, 0.100, 0.150, 0.170, 0.170, 0.160, 0.140)
PHASES = (0.0, 0.5, 0.0, 0.5, 0.0, 0.5, 0.0)
GLOW_COLOR = (1.0, 0.0, 0.0)
GLOW_STRENGTH = 1.35
GLOW_RADIUS = 1.0
GLOW_FLICKER = 0.15


def bilinear_shift(arr: np.ndarray, dx: float, dy: float) -> np.ndarray:
    """Out-of-canvas = zero (texture border alpha is 0 anyway)."""
    h, w = arr.shape
    x0 = int(math.floor(dx)); y0 = int(math.floor(dy))
    fx = dx - x0; fy = dy - y0
    out = np.zeros_like(arr)
    for ox, wx in ((0, 1.0 - fx), (1, fx)):
        for oy, wy in ((0, 1.0 - fy), (1, fy)):
            wt = wx * wy
            if wt == 0.0:
                continue
            sx = x0 + ox; sy = y0 + oy
            ys0, ys1 = max(0, -sy), min(h, h - sy)
            xs0, xs1 = max(0, -sx), min(w, w - sx)
            out[ys0:ys1, xs0:xs1] += wt * arr[ys0 + sy:ys1 + sy, xs0 + sx:xs1 + sx]
    return out


def ring_average(alpha: np.ndarray, radius_texels: float, phase: float) -> np.ndarray:
    total = np.zeros_like(alpha)
    for i in range(8):
        angle = (i + phase) * (math.pi / 4.0)
        total += bilinear_shift(alpha, radius_texels * math.cos(angle), radius_texels * math.sin(angle))
    return total / 8.0


def shader_emission(texture: Image.Image, t: float) -> np.ndarray:
    """Return float32 RGB emission (0..1) matching the shader at _GameSeconds=t."""
    src = np.asarray(texture.convert("RGBA"), dtype=np.float32) / 255.0
    rgb, a = src[..., :3], src[..., 3]
    breathe = 1.0 + 0.045 * math.sin(t * 1.45)
    pulse = 1.0 + GLOW_FLICKER * (0.60 * math.sin(t * 2.35) + 0.40 * math.sin(t * 5.90 + 1.7))
    rad = GLOW_RADIUS * breathe
    halo = np.zeros_like(a)
    for radius, weight, phase in zip(RADII, WEIGHTS, PHASES):
        halo += weight * ring_average(a, radius * rad, phase)
    halo_mask = halo * (1.0 - a) * pulse
    body = rgb * a[..., None]
    glow = halo_mask[..., None] * np.array(GLOW_COLOR, dtype=np.float32) * GLOW_STRENGTH
    return np.clip(body + glow, 0.0, 1.0)


def to_u8(arr: np.ndarray) -> np.ndarray:
    return np.clip(np.rint(arr * 255.0), 0, 255).astype(np.uint8)


def scene_rgb(emission: np.ndarray, bg: tuple[int, int, int]) -> Image.Image:
    bgv = np.array(bg, dtype=np.float32) / 255.0
    return Image.fromarray(to_u8(np.clip(emission + bgv[None, None, :], 0, 1)), "RGB")


def main() -> None:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    texture = Image.open(TEXTURE_PATH)

    e0 = shader_emission(texture, 0.0)
    scene = scene_rgb(e0, SCENE_BG)
    scene.save(PREVIEW_DIR / "shader_glow_on_scene_512.png")
    Image.fromarray(to_u8(e0), "RGB").save(PREVIEW_DIR / "shader_glow_on_black_512.png")
    SCREENSHOT_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    scene.save(SCREENSHOT_PREVIEW)

    # In-game-ish sizes, additive over the same warm background.
    sheet = np.asarray(Image.new("RGB", (256, 128), SCENE_BG), dtype=np.int32).copy()
    e0_u8 = to_u8(e0)
    for i, sz in enumerate((96, 64)):
        small = np.asarray(Image.fromarray(e0_u8, "RGB").resize((sz, sz), Image.Resampling.LANCZOS), dtype=np.int32)
        x, y = 16 + i * 112, (128 - sz) // 2
        sheet[y:y + sz, x:x + sz] = np.clip(sheet[y:y + sz, x:x + sz] + small, 0, 255)
    Image.fromarray(sheet.astype(np.uint8), "RGB").save(PREVIEW_DIR / "shader_glow_game_sizes.png")

    # A few time samples to show the subtle breathing/flicker; preview only.
    phase_sheet = Image.new("RGB", (256 * 3, 256), SCENE_BG)
    for i, t in enumerate((0.0, 0.9, 1.8)):
        phase_scene = scene_rgb(shader_emission(texture, t), SCENE_BG).resize((256, 256), Image.Resampling.LANCZOS)
        phase_sheet.paste(phase_scene, (i * 256, 0))
    phase_sheet.save(PREVIEW_DIR / "shader_glow_phases.png")

    print("wrote shader previews at t=0.0 (phases: 0.0/0.9/1.8 s)")
    print("emission max:", round(float(e0.max()), 3), "mean:", round(float(e0.mean()), 4))


if __name__ == "__main__":
    main()
