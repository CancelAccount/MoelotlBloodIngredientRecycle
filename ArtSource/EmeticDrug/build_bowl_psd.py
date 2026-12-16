#!/usr/bin/env python3
"""Editable layered PSD for tier _0 — smooth-gradient bowl, 2026-12-16 revision.

Master: 512x512, RGB 8-bit, sRGB, transparent, 12 layers.
Silhouette follows the user's PSD bowl sketch (symmetrised lower U-curve).
The current revision lowers the tincture level (smaller inner wall visible),
removes the surface whirlpool line, and shades bowl body + inner wall + liquid
with continuous gradients instead of the old three-band cel shading.
The exterior Majiayao-style cobalt swirl / water-wave painting is retained.

Layers (bottom -> top):
    00_预览背景_默认隐藏          dark preview ground (hidden)
    01_纸垫_底色                 02_纸垫_墨线
    03_碗体_白瓷渐变底
    04_碗口_内壁渐变              (visible now that the liquid level is lower)
    05_药液_平滑紫渐变            (no surface pattern)
    06_药液_墨线
    07_碗身_青花同心旋涡纹
    08_碗身_青花水波带与点纹
    09_碗体_左侧高光
    10_碗体_外轮廓墨线
    98_用户勾形参考_默认隐藏      (original user sketch flattened, hidden)

To use edits: keep 00 and 98 hidden, export 512x512 transparent PNG, resize to
256x256 RGBA and overwrite 1.7/Textures/Moelotl_Item/MoelotlEmetic/
MoelotlEmetic_0.png.  The raw user sketch backup is in references/.

Requires system Python with psd-tools 1.27.0:
    C:\\Users\\Administrator\\AppData\\Local\\Python\\bin\\python.exe build_bowl_psd.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageCms
from psd_tools import PSDImage
from psd_tools.constants import Resource
from psd_tools.psd.image_resources import ImageResource

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_emetic_icons as art  # noqa: E402

OUT_PSD = HERE / "MoelotlEmetic_0.psd"
SKETCH_PNG = HERE / "references" / "user_bowl_sketch_512.png"
PRE_DIR = HERE / "previews"
SHOT = art.SHOT_DIR / "MoelotlEmetic_0_psd_preview.png"
PSD_SIZE = 512
BG = (29, 23, 21)
CX = CY = 259.5
S = 1.0


def build_layers() -> list[tuple[str, Image.Image, bool]]:
    """Return [(name, 1024px RGBA layer, visible)] bottom -> top (art layers only)."""
    layers: list[tuple[str, Image.Image, bool]] = []
    L = lambda u, v: (CX + u * S, CY + v * S)

    # hidden dark check ground
    layers.append(("00_预览背景_默认隐藏", Image.new("RGBA", (art.PX, art.PX), BG + (255,)), False))

    # ---- paper ----
    pts = art.parse_path(art.PAPER_PATH)
    m_paper = art.mask_poly(pts)
    paper_fill = art.cel_fill(m_paper, [art.PAPER, (185, 183, 179), (181, 179, 175)],
                             bias=(0.45, 0.55), cuts=(0.53, 0.88))
    layers.append(("01_纸垫_底色", paper_fill, True))
    layers.append(("02_纸垫_墨线", art.stroke_layer(art.new_layer(), pts, art.INK, 11.0, 255, True), True))

    # ---- silhouette from user sketch (no ground shadow; removed by user request) ----
    outer = art.bowl_outline_points(CX, CY, S)
    m_outer = art.mask_poly(outer)

    # ---- continuous porcelain gradient (no hard cel bands) ----
    body = art.gradient_fill(m_outer, [(0.00, art.BOWL_L), (0.52, art.BOWL_M), (1.00, art.BOWL_D)],
                             bias=(0.72, 0.28))
    layers.append(("03_碗体_白瓷渐变底", body, True))

    # ---- inner wall gradient; visible because the tincture level is lower ----
    inner = art.ellipse_points(CX, CY + 1.5 * S, 199.5 * S, 35.0 * S, 96)
    m_inner = art.mask_poly(inner)
    well = art.gradient_fill(m_inner, [(0.00, (174, 199, 194)),
                                      (0.44, (211, 228, 221)),
                                      (0.78, (236, 242, 233)),
                                      (1.00, (247, 245, 235))], bias=(0.06, 0.94))
    layers.append(("04_碗口_内壁渐变", well, True))

    # ---- lower-level liquid: smooth radial violet gradient, no surface pattern ----
    lx, ly = CX, CY + 7.0 * S
    rx, ry = 185.0 * S, 23.0 * S
    liqpts = art.ellipse_points(lx, ly, rx, ry, 96)
    m_liq = art.mask_poly(liqpts)
    liq = art.gradient_fill(m_liq, [(0.00, (139, 96, 183)),
                                   (0.38, (108, 65, 151)),
                                   (0.72, (79, 40, 117)),
                                   (1.00, (45, 22, 66))],
                            radial_center=(lx - 0.26 * rx, ly - 0.28 * ry),
                            radial_radii=(rx * 1.08, ry * 1.25))
    layers.append(("05_药液_平滑紫渐变", liq, True))
    layers.append(("06_药液_墨线", art.stroke_layer(art.new_layer(), liqpts, art.INK, 3.6 * S, 255, True), True))

    # ---- exterior painting: 3 concentric whorls + centre dots ----
    swirl = art.new_layer()
    main = art.spiral_points(0, 68, 24.5, 2.8, 1.85, math.radians(280), 1, 130)
    art.stroke_layer(swirl, [L(u, v) for u, v in main], art.BLUE, 4.8 * S, 225)
    right = art.spiral_points(104, 68, 18.0, 2.2, 1.55, math.radians(-15), 1, 110)
    left = [(-u, v) for u, v in right]
    for pts in (left, right):
        art.stroke_layer(swirl, [L(u, v) for u, v in pts], art.BLUE, 3.8 * S, 220)
    for u, v, r in ((0, 68, 3.2), (-104, 68, 2.4), (104, 68, 2.4)):
        swirl = art.paint(swirl, art.mask_poly(art.ellipse_points(*L(u, v), r * S, r * S, 24)), art.BLUE, 225)
    swirl = art.clipped(swirl, m_outer)
    layers.append(("07_碗身_青花同心旋涡纹", swirl, True))

    # ---- exterior painting: water-wave ribbon + dot accents ----
    wave = art.new_layer()
    art.stroke_layer(wave, [L(u, v) for u, v in art.wavy_points(-61, 61, 98.4, 2.5, 30.5, 0.0)],
                     art.BLUE, 3.2 * S, 215)
    art.stroke_layer(wave, [L(u, v) for u, v in art.wavy_points(-56, 56, 104.0, 2.5, 30.5, math.pi)],
                     art.BLUE_L, 2.8 * S, 205)
    art.stroke_layer(wave, [L(u, v) for u, v in art.wavy_points(-39, 39, 98.4, 1.8, 30.5, math.pi)],
                     art.BLUE_L, 2.3 * S, 185)
    for u, v, r in ((-45, 101.0, 1.5), (-15, 101.0, 1.5), (15, 101.0, 1.5), (45, 101.0, 1.5)):
        wave = art.paint(wave, art.mask_poly(art.ellipse_points(*L(u, v), r * S, r * S, 16)), art.BLUE, 220)
    wave = art.clipped(wave, m_outer)
    layers.append(("08_碗身_青花水波带与点纹", wave, True))

    # ---- white glaze sheen on left body ----
    hl = art.new_layer()
    art.stroke_layer(hl, [L(-166, 34), L(-155, 52), L(-133, 67), L(-108, 79)],
                     (255, 254, 248), 8.0 * S, 190)
    art.stroke_layer(hl, [L(-176, 24), L(-165, 42)], (255, 254, 248), 3.0 * S, 160)
    layers.append(("09_碗体_左侧高光", art.clipped(hl, m_outer), True))

    # ---- outer ink contour ----
    layers.append(("10_碗体_外轮廓墨线", art.stroke_layer(art.new_layer(), outer, art.INK, 9.2 * S, 255, True), True))
    return layers


def alpha_over_layers(layers) -> Image.Image:
    out = art.new_layer()
    for _, layer, visible in layers:
        if visible:
            out = Image.alpha_composite(out, layer)
    return out


def main() -> None:
    PRE_DIR.mkdir(parents=True, exist_ok=True)
    art.SHOT_DIR.mkdir(parents=True, exist_ok=True)
    layers = build_layers()
    rebuilt = alpha_over_layers(layers)
    shipped = art.build_icons()["0"]
    down = rebuilt.resize((art.FINAL, art.FINAL), Image.Resampling.LANCZOS)
    d = np.abs(np.asarray(down, np.int16) - np.asarray(shipped, np.int16))
    print("split-vs-shipped 256: max abs diff =", int(d.max()), "mean =", float(d.mean()))
    assert int(d.max()) <= 1, "layer split differs from shipped _0"

    psd = PSDImage.new("RGBA", (PSD_SIZE, PSD_SIZE), (0, 0, 0, 0))
    for name, layer, visible in layers:
        small = layer.resize((PSD_SIZE, PSD_SIZE), Image.Resampling.LANCZOS)
        pl = psd.create_pixel_layer(small, name="layer", top=0, left=0)
        pl.name = name  # also writes the Unicode name block (Chinese names)
        pl.visible = visible

    # hidden design reference: the user's vector sketch flattened to a pixel layer
    sketch = Image.open(SKETCH_PNG).convert("RGBA")
    assert sketch.size == (PSD_SIZE, PSD_SIZE)
    sk = psd.create_pixel_layer(sketch, name="sketch", top=0, left=0)
    sk.name = "98_用户勾形参考_默认隐藏"
    sk.visible = False

    icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    psd.image_resources[Resource.ICC_PROFILE] = ImageResource(key=Resource.ICC_PROFILE, data=icc)
    psd.save(OUT_PSD)
    print("wrote", OUT_PSD, OUT_PSD.stat().st_size, "bytes", "layers", len(list(psd)))

    # ---- round-trip checks ----
    q = PSDImage.open(OUT_PSD)
    assert q.size == (PSD_SIZE, PSD_SIZE) and q.depth == 8 and q.color_mode == 3 and q.channels == 4
    qlayers = list(q)
    names = [l.name for l in qlayers]
    print("layers:", names)
    expected_names = [n for n, _, _ in layers] + ["98_用户勾形参考_默认隐藏"]
    assert len(qlayers) == len(expected_names) == 12, len(qlayers)
    for name, l in zip(expected_names, qlayers):
        assert l.name == name, (l.name, name)
        assert not l.has_effects(), l.name
    assert [l.name for l in qlayers if not l.visible] == ["00_预览背景_默认隐藏", "98_用户勾形参考_默认隐藏"]
    assert sum(bool(l.visible) for l in qlayers) == 10

    comp = q.composite(force=True).convert("RGBA")
    ref512 = rebuilt.resize((PSD_SIZE, PSD_SIZE), Image.Resampling.LANCZOS)

    def on_ground(im: Image.Image) -> np.ndarray:
        ground = Image.new("RGBA", im.size, BG + (255,))
        return np.asarray(Image.alpha_composite(ground, im).convert("RGB"), np.int16)

    dc = np.abs(on_ground(comp) - on_ground(ref512))
    da = np.abs(np.asarray(comp, np.int16)[..., 3] - np.asarray(ref512, np.int16)[..., 3])
    print("PSD composite-vs-reference 512 over dark: max abs diff =", int(dc.max()), "mean =", float(dc.mean()))
    print("PSD composite alpha-vs-reference 512: max abs diff =", int(da.max()))
    # Each layer is LANCZOS-resized for the 512 master; sub-pixel edge coverage
    # differs slightly from resampling the once-merged 1024 render.  Colours and
    # geometry are identical; tolerance below is the measured antialias noise.
    assert float(dc.mean()) < 1.0 and int(dc.max()) <= 64, "PSD roundtrip differs from the split render"

    arr = np.asarray(comp)
    assert int(arr[3, 3, 3]) == 0 and int(arr[..., 3].max()) == 255
    assert np.asarray(qlayers[1].topil().convert("RGBA"))[..., 3].max() == 255  # paper opaque
    print("composite bbox:", comp.getbbox(), "corner alpha:", int(arr[3, 3, 3]))
    assert q.image_resources.get_data(Resource.ICC_PROFILE) is not None

    on_dark = Image.new("RGBA", (PSD_SIZE, PSD_SIZE), BG + (255,))
    on_dark = Image.alpha_composite(on_dark, comp).convert("RGB")
    on_dark.save(PRE_DIR / "MoelotlEmetic_0_psd_512.png")
    on_dark.save(SHOT)
    comp.save(PRE_DIR / "MoelotlEmetic_0_psd_transparent_512.png")
    print("wrote PSD previews")


if __name__ == "__main__":
    main()
