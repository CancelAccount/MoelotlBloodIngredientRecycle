#!/usr/bin/env python3
"""LEGACY INITIAL-DRAFT TOOL -- DO NOT RUN AGAINST THE CURRENT PSD.

This built the original two-layer no-glow base plate from the early procedural
SVG. The current MoelotlBloodStove_Glow_Red_no_glow.psd is hand-refined by the
artist and is the master source; running this script overwrites that PSD and
the two old preview files. Kept for provenance only.

Build the (old) no-glow Photoshop source for the Blood Fiend Furnace red flame.

Outputs
-------
MoelotlBloodStove_Glow_Red_no_glow.psd
    512x512, RGB 8-bit with transparency support, sRGB ICC profile.
    Layers (bottom -> top):
      1. BLACK - additive backplate (toggle off for transparent)
      2. FLAME - pure #FF2C20 (no glow)
    The FLAME layer is a straight-alpha pixel silhouette only. There are no
    layer effects, no halo, no shards. All seven branches come from the SVG.
previews/no_glow_on_black_512.png
previews/no_glow_transparent_512.png

The game texture is NOT modified here. The existing build_glow.py pipeline
(including its additive outer glow) remains the source of the shipped PNG.

Requirements: Python 3.10+, Pillow, numpy, psd-tools (tested 1.27.0, Python 3.15).
Run: python make_psd.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageCms
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
from psd_tools.constants import Resource
from psd_tools.psd.image_resources import ImageResource

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_glow  # noqa: E402

PSD_PATH = HERE / "MoelotlBloodStove_Glow_Red_no_glow.psd"
PREVIEW_DIR = HERE / "previews"

BLACK_LAYER = "BLACK - additive backplate (toggle off for transparent)"
FLAME_LAYER = "FLAME - pure #FF2C20 (no glow)"


def make_silhouette() -> Image.Image:
    """Straight-alpha RGBA: constant #FF2C20 RGB, anti-aliased silhouette alpha, no halo."""
    mask = build_glow.render_silhouette()
    rgba = np.empty((mask.shape[0], mask.shape[1], 4), dtype=np.uint8)
    rgba[..., 0] = build_glow.BODY[0]
    rgba[..., 1] = build_glow.BODY[1]
    rgba[..., 2] = build_glow.BODY[2]
    rgba[..., 3] = np.clip(np.round(mask * 255.0), 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def main() -> None:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    flame_img = make_silhouette()

    psd = PSDImage.new("RGBA", (build_glow.SIZE, build_glow.SIZE), (0, 0, 0, 0))
    # psd-tools stores layers bottom -> top; the FLAME layer must end up on top.
    PixelLayer.frompil(
        Image.new("RGBA", (build_glow.SIZE, build_glow.SIZE), (0, 0, 0, 255)),
        psd,
        name=BLACK_LAYER,
    )
    PixelLayer.frompil(flame_img, psd, name=FLAME_LAYER)

    # sRGB profile so Photoshop sees exactly #FF2C20.
    icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    psd.image_resources[Resource.ICC_PROFILE] = ImageResource(key=Resource.ICC_PROFILE, data=icc)

    psd.save(PSD_PATH)

    # ---- round-trip verification ------------------------------------------------
    q = PSDImage.open(PSD_PATH)
    assert q.size == (build_glow.SIZE, build_glow.SIZE), q.size
    assert q.depth == 8 and q.color_mode == 3 and q.channels == 4, (q.depth, q.color_mode, q.channels)
    layers = list(q)
    assert len(layers) == 2, len(layers)
    black, flame = layers
    assert black.name == BLACK_LAYER and flame.name == FLAME_LAYER
    assert black.visible and flame.visible
    assert flame.opacity == 255
    assert not black.has_effects() and not flame.has_effects()
    arr = np.asarray(flame.topil(), dtype=np.uint8)
    assert arr.shape == (512, 512, 4), arr.shape
    alpha = arr[..., 3]
    original_mask = np.clip(np.round(build_glow.render_silhouette() * 255.0), 0, 255).astype(np.uint8)
    assert np.array_equal(alpha, original_mask), "PSD alpha differs from SVG silhouette"
    opaque = alpha == 255
    assert np.array_equal(arr[opaque, :3], np.full((int(opaque.sum()), 3), build_glow.BODY, dtype=np.uint8))
    assert int((alpha > 0).sum()) == int((original_mask > 0).sum())
    merged = np.asarray(q.composite(force=True).convert("RGB"), dtype=np.uint8)
    # With the black backplate visible, nothing brighter than the flame colour exists anywhere.
    assert merged.max() == max(build_glow.BODY)
    assert int((merged.max(axis=2) > 0).sum()) == int((alpha > 0).sum())
    assert q.image_resources.get_data(Resource.ICC_PROFILE) is not None

    # Preview files (not loaded by the game).
    q.composite(force=True).convert("RGB").save(PREVIEW_DIR / "no_glow_on_black_512.png")
    flame_img.save(PREVIEW_DIR / "no_glow_transparent_512.png")

    print(f"wrote {PSD_PATH} ({PSD_PATH.stat().st_size} bytes)")
    print("layers bottom->top:", [(l.name, "visible" if l.visible else "hidden", f"effects={l.has_effects()}") for l in layers])
    print("silhouette alpha bbox:", flame_img.getbbox(), "opaque pixels:", int(opaque.sum()), "alpha pixels:", int((alpha > 0).sum()))
    print("no-glow check: merged max RGB =", merged.max(), "| outside-silhouette pixels all 0")


if __name__ == "__main__":
    main()
