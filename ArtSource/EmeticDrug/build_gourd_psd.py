#!/usr/bin/env python3
"""Editable layered PSD for the redrawn _2 medicine gourd (2026-12-16 v2).

512x512, RGB 8-bit, sRGB, transparent; the gourd sits at its exact in-icon
position (the user's new sketch grid offset +248,+33 on the 512 canvas).
Visible layers contain the gourd only — no bowl, paper mat or ground shadow.
The user's new sketch is kept as a hidden guide.

Visible layers (bottom -> top), all produced by build_emetic_icons.build_gourd_layers():
    01_葫芦_墨紫渐变底
    02_葫芦_釉面高光
    03_葫芦_米金祥云
    04_葫芦_外轮廓墨线
    05_葫芦_红腰带
    06_葫芦_红腰带高光
    07_葫芦_红腰带墨边
    08_葫芦_红飘带
    09_葫芦_外轮廓墨线_复描
    10_葫芦_菱形结
    11_葫芦_金口沿
    12_木塞_渐变主体
    13_木塞_木纹与高光
    14_木塞_顶面亮部
    15_木塞_墨线

Hidden layers:
    00_预览背景_默认隐藏                  dark viewing ground
    98_用户新草图_默认隐藏                the user's sketch (extracted from their PSD edit)
    99_整图对照_默认隐藏_含碗与纸垫        current shipped _2 composite for context

Keep the three hidden layers hidden when exporting.  For game use: export
512x512 transparent PNG, resize to 256x256 RGBA, and replace/recomposite the
gourd in 1.7/Textures/Moelotl_Item/MoelotlEmetic/MoelotlEmetic_2.png.
Requires system Python with psd-tools 1.27.0.
"""

from __future__ import annotations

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

OUT_PSD = HERE / "MoelotlEmetic_2_Gourd.psd"
SKETCH_PNG = HERE / "references" / "gourd_user_sketch_512.png"
PRE_DIR = HERE / "previews"
SHOT = art.SHOT_DIR / "MoelotlEmetic_2_gourd_psd_preview.png"
PSD_SIZE = 512
BG = (29, 23, 21)


def composite_visible(layers: list[tuple[str, Image.Image]]) -> Image.Image:
    out = art.new_layer()
    for _name, layer in layers:
        out = Image.alpha_composite(out, layer)
    return out


def main() -> None:
    PRE_DIR.mkdir(parents=True, exist_ok=True)
    art.SHOT_DIR.mkdir(parents=True, exist_ok=True)

    layers = art.build_gourd_layers()
    rebuilt = composite_visible(layers)
    expected = art.draw_gourd(art.new_layer())
    de = np.abs(np.asarray(rebuilt, np.int16) - np.asarray(expected, np.int16))
    print("gourd layers vs draw_gourd 1024: max abs diff =", int(de.max()))
    assert int(de.max()) == 0, "gourd layer split differs from draw_gourd"
    print("visible layers:", len(layers))

    psd = PSDImage.new("RGBA", (PSD_SIZE, PSD_SIZE), (0, 0, 0, 0))
    bg = Image.new("RGBA", (PSD_SIZE, PSD_SIZE), BG + (255,))
    pl = psd.create_pixel_layer(bg, name="bg", top=0, left=0)
    pl.name = "00_预览背景_默认隐藏"
    pl.visible = False

    for name, layer in layers:
        small = layer.resize((PSD_SIZE, PSD_SIZE), Image.Resampling.LANCZOS)
        pl = psd.create_pixel_layer(small, name="layer", top=0, left=0)
        pl.name = name
        pl.visible = True

    sketch = Image.open(SKETCH_PNG).convert("RGBA")
    assert sketch.size == (PSD_SIZE, PSD_SIZE)
    sk = psd.create_pixel_layer(sketch, name="sketch", top=0, left=0)
    sk.name = "98_用户新草图_默认隐藏"
    sk.visible = False

    ctx = Image.open(art.OUT_DIR / "MoelotlEmetic_2.png").convert("RGBA").resize(
        (PSD_SIZE, PSD_SIZE), Image.Resampling.LANCZOS)
    ct = psd.create_pixel_layer(ctx, name="context", top=0, left=0)
    ct.name = "99_整图对照_默认隐藏_含碗与纸垫"
    ct.visible = False

    icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    psd.image_resources[Resource.ICC_PROFILE] = ImageResource(key=Resource.ICC_PROFILE, data=icc)
    psd.save(OUT_PSD)
    print("wrote", OUT_PSD, OUT_PSD.stat().st_size, "bytes", "layers", len(list(psd)))

    # -- roundtrip checks --------------------------------------------------
    q = PSDImage.open(OUT_PSD)
    ql = list(q)
    assert q.size == (PSD_SIZE, PSD_SIZE) and q.depth == 8 and q.color_mode == 3 and q.channels == 4
    expected_names = (["00_预览背景_默认隐藏"] + [n for n, _ in layers]
                      + ["98_用户新草图_默认隐藏", "99_整图对照_默认隐藏_含碗与纸垫"])
    assert len(ql) == len(expected_names) == 18, len(ql)
    for name, layer in zip(expected_names, ql):
        assert layer.name == name, (layer.name, name)
        assert not layer.has_effects(), layer.name
    hidden = [l.name for l in ql if not l.visible]
    assert hidden == ["00_预览背景_默认隐藏", "98_用户新草图_默认隐藏",
                      "99_整图对照_默认隐藏_含碗与纸垫"], hidden
    assert sum(bool(l.visible) for l in ql) == 15, sum(bool(l.visible) for l in ql)

    comp = q.composite(force=True).convert("RGBA")
    ref512 = rebuilt.resize((PSD_SIZE, PSD_SIZE), Image.Resampling.LANCZOS)

    def on_ground(im: Image.Image) -> np.ndarray:
        ground = Image.new("RGBA", im.size, BG + (255,))
        return np.asarray(Image.alpha_composite(ground, im).convert("RGB"), np.int16)

    d = np.abs(on_ground(comp) - on_ground(ref512))
    da = np.abs(np.asarray(comp, np.int16)[..., 3] - np.asarray(ref512, np.int16)[..., 3])
    print("PSD composite-vs-reference 512 over dark: max =", int(d.max()), "mean =", float(d.mean()))
    print("PSD alpha-vs-reference 512: max =", int(da.max()))
    assert float(d.mean()) < 1.0 and int(d.max()) <= 64, "PSD roundtrip differs from split render"
    arr = np.asarray(comp)
    assert int(arr[3, 3, 3]) == 0 and int(arr[..., 3].max()) == 255
    assert q.image_resources.get_data(Resource.ICC_PROFILE) is not None
    print("composite bbox:", comp.getbbox(), "corner alpha:", int(arr[3, 3, 3]))

    on_dark = Image.new("RGBA", (PSD_SIZE, PSD_SIZE), BG + (255,))
    on_dark = Image.alpha_composite(on_dark, comp).convert("RGB")
    on_dark.save(PRE_DIR / "MoelotlEmetic_2_gourd_psd_512.png")
    on_dark.save(SHOT)
    comp.save(PRE_DIR / "MoelotlEmetic_2_gourd_psd_transparent_512.png")
    print("wrote gourd PSD previews")


if __name__ == "__main__":
    main()
