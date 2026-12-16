#!/usr/bin/env python3
"""Build the neutral 256x256 shape mask for the procedural blood-mist shader.

The shader (1.7/Shaders/MoelotlBloodMist.frag.glsl) computes the whole dynamic
blood mist procedurally: radial mask * domain-warped FBM turbulence + time.
This PNG is only the soft radial boundary (and doubles as a harmless static
soft-blob fallback).  It is NOT the old borrowed item icon and has no baked
noise/frames.

Output: 1.7/Textures/Moelotl_Fleck/MoelotlBloodMist.png
        256x256 RGBA, RGB constant (126,12,24) = #7E0C18, alpha radial falloff.

Run: python build_mask.py  (Pillow + numpy)
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
MOD_ROOT = HERE.parents[1]
OUT = MOD_ROOT / "1.7" / "Textures" / "Moelotl_Fleck" / "MoelotlBloodMist.png"

SIZE = 256
COLOR = (126, 12, 24)
RX, RY = 0.93, 0.87
ALPHA_POWER = 1.15


def main() -> None:
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    u = (xx + 0.5) / SIZE * 2.0 - 1.0
    v = (yy + 0.5) / SIZE * 2.0 - 1.0
    radius = np.sqrt((u / RX) ** 2 + (v / RY) ** 2)
    alpha = np.clip(1.0 - radius, 0.0, 1.0) ** ALPHA_POWER
    # Keep a clean zero border (bilinear sampling outside the blob stays zero).
    alpha[alpha < 0.002] = 0.0
    a8 = np.clip(np.rint(alpha * 255.0), 0, 255).astype(np.uint8)

    rgba = np.empty((SIZE, SIZE, 4), dtype=np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = COLOR
    rgba[..., 3] = a8
    OUT.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(OUT, optimize=True)

    ys, xs = np.where(a8 > 0)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes) {SIZE}x{SIZE} RGBA constant #{COLOR[0]:02X}{COLOR[1]:02X}{COLOR[2]:02X}")
    print(f"alpha nonzero={int((a8 > 0).sum())} bbox={xs.min()},{ys.min()}..{xs.max()},{ys.max()} border max={int(max(a8[0].max(), a8[-1].max(), a8[:,0].max(), a8[:,-1].max()))}")


if __name__ == "__main__":
    main()
