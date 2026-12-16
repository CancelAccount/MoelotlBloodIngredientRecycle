#!/usr/bin/env python3
"""Export the refined Photoshop PSD to the transparent flame silhouette texture.

Current pipeline (since the glow moved into a runtime shader)
------------------------------------------------------------
Master source: ArtSource/BloodStoveGlow/MoelotlBloodStove_Glow_Red_no_glow.psd
    Photoshop-edited 512x512 RGB/8 document, sRGB, transparent canvas.
    Its single pixel layer ("FLAME - pure #FF2C20 (no glow)" -- stale layer
    name kept from the base plate) holds the current hand-redrawn flame in
    deep crimson, with its Outer Glow layer style switched off.

Output: 1.7/Textures/Moelotl_Glow/MoelotlBloodStove_Glow_Red.png
    512x512 RGBA, straight alpha:
      RGB   = one constant body colour for the whole canvas (the dominant
              opaque colour in the PSD: currently #C5020C / 197,2,12)
      alpha = the PSD merged-preview alpha (anti-aliased silhouette, no halo)
    A constant RGB everywhere is deliberate: Photoshop stores white RGB in
    its fully transparent pixels, which would bleed a bright fringe under
    bilinear sampling. The runtime shader samples alpha as the shape mask and
    builds its outer glow from neighbouring alpha values every frame, so the
    PNG itself must have NO baked outer glow.
    (Fallback MoteGlow also becomes silhouette-only with this straight-alpha
    texture: additive blend multiplies RGB by alpha.)

No halo is produced or verified here beyond the effect-disabled assertion.
Run: python export_psd.py   (requires Pillow, numpy, psd-tools)
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image
from psd_tools import PSDImage

HERE = Path(__file__).resolve().parent
MOD_ROOT = HERE.parents[1]
PSD_PATH = HERE / "MoelotlBloodStove_Glow_Red_no_glow.psd"
TEXTURE_PATH = MOD_ROOT / "1.7" / "Textures" / "Moelotl_Glow" / "MoelotlBloodStove_Glow_Red.png"
PREVIEW_DIR = HERE / "previews"
MASK_PATH = PREVIEW_DIR / "flame_alpha_mask_512.png"
SILHOUETTE_PATH = PREVIEW_DIR / "flame_silhouette_on_black_512.png"
SCREENSHOT_PREVIEW = MOD_ROOT / ".screenshots" / "MoelotlBloodStove_Glow_Red_no_glow_preview.png"


def main() -> None:
    psd = PSDImage.open(PSD_PATH)
    if psd.size != (512, 512):
        raise ValueError(f"expected 512x512 PSD, got {psd.size}")

    layers = list(psd)
    for layer in layers:
        if layer.effects.enabled:
            raise RuntimeError(
                f"layer {layer.name!r} still has effects enabled "
                f"({[type(e).__name__ for e in layer.effects.items]}); disable them before exporting the silhouette"
            )
        if layer.has_effects():
            raise RuntimeError(f"layer {layer.name!r} still has an active effect")

    merged = psd.topil()
    if merged is None or merged.mode != "RGBA" or merged.size != (512, 512):
        raise ValueError("PSD merged preview is missing or not 512x512 RGBA")
    src = np.asarray(merged, dtype=np.uint8)
    alpha = src[..., 3]
    nonzero_alpha_bbox = Image.fromarray((alpha > 0).astype(np.uint8) * 255, "L").getbbox()
    if nonzero_alpha_bbox is None or alpha.min() != 0 or alpha.max() != 255:
        raise AssertionError(f"unexpected alpha range/bbox: {alpha.min()}..{alpha.max()} {nonzero_alpha_bbox}")

    # Dominant opaque body colour from the PSD. Current artwork: (197, 2, 12) = #C5020C.
    opaque_rgb = src[alpha == 255][:, :3]
    body_color, count = Counter(map(tuple, opaque_rgb.tolist())).most_common(1)[0]
    body_color = tuple(int(v) for v in body_color)
    hex_color = "#{:02X}{:02X}{:02X}".format(*body_color)

    out = np.empty((512, 512, 4), dtype=np.uint8)
    out[..., 0], out[..., 1], out[..., 2] = body_color
    out[..., 3] = alpha
    texture = Image.fromarray(out, "RGBA")
    TEXTURE_PATH.parent.mkdir(parents=True, exist_ok=True)
    texture.save(TEXTURE_PATH, format="PNG", optimize=True)

    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    Image.fromarray(alpha, "L").save(MASK_PATH)
    # For visual sanity only: straight alpha silhouette over black (no glow).
    silhouette_black = (out[..., :3].astype(np.float32) * (alpha[..., None].astype(np.float32) / 255.0))
    Image.fromarray(np.clip(np.rint(silhouette_black), 0, 255).astype(np.uint8), "RGB").save(SILHOUETTE_PATH)
    SCREENSHOT_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    Image.open(SILHOUETTE_PATH).save(SCREENSHOT_PREVIEW)

    # The outer border must have zero alpha, otherwise a glow kernel would clip at the edge.
    border = np.concatenate([alpha[0, :], alpha[-1, :], alpha[:, 0], alpha[:, -1]])
    assert int(border.max()) == 0, "silhouette touches the texture border"
    assert int(alpha.min()) == 0 and int(alpha.max()) == 255

    print(f"PSD: {PSD_PATH.name} ({PSD_PATH.stat().st_size} bytes) layers={len(layers)} effects_enabled={any(l.effects.enabled for l in layers)}")
    print(f"body colour: {body_color} {hex_color} ({count}/{len(opaque_rgb)} fully opaque pixels, {count / len(opaque_rgb):.1%})")
    print(f"alpha: 0..255, nonzero pixels={int((alpha > 0).sum())}, fully opaque={int((alpha == 255).sum())}, bbox={nonzero_alpha_bbox}")
    print(f"wrote {TEXTURE_PATH} ({TEXTURE_PATH.stat().st_size} bytes) {texture.size} {texture.mode} (RGB constant, alpha=shape mask; NO glow)")
    print("previews:", MASK_PATH.name, SILHOUETTE_PATH.name)


if __name__ == "__main__":
    main()
