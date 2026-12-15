#!/usr/bin/env python3
"""Turn the 1024 px EEVEE/Freestyle renders into RimWorld-ready 512 px textures.

Outputs
-------
1.7/Textures/Moelotl_Buildings/MoelotlBloodDeputyStove_north.png
    512x512 RGBA sprite (thick ink outline included).
1.7/Textures/Moelotl_Buildings/MoelotlBloodDeputyStove_northm.png
    512x512 RGBA black-and-white mask for Graphic_Multi + CutoutComplex:
      R = G = B = the tint mask (white = follows the stuff colour, black = fixed)
      A = same silhouette alpha as the sprite (CutoutComplex MaskGate multiplies
          the mask RGB by alpha)

    Verified in the local RimWorld 1.7 CutoutComplex.frag.glsl: R multiplies
    _Color and G multiplies _ColorTwo. This building has no <colorTwo> (default
    white), so a single grayscale tint mask is sufficient: R does the stuff
    tint, G has no visible effect. There is NO gloss channel in that shader.

NOTE on the mask filename: RimWorld's Graphic_Multi concatenates
`path + "_north" + "m"` when maskPath is empty (GrindingTable_northm.png is
an upstream example), so the file is `_northm.png` - NOT `_north_m.png`.
The main directional file must therefore be `_north.png`, otherwise the
engine never looks for `_northm.png`.

Also writes review previews under ArtSource/BloodDeputyStove/renders/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
MOD_ROOT = HERE.parents[1]
RENDERS = HERE / "renders"
OUT_DIR = MOD_ROOT / "1.7" / "Textures" / "Moelotl_Buildings"

SRC_SPRITE = RENDERS / "game_1024.png"
SRC_PASS = RENDERS / "mask_1024.png"
OUT_SPRITE = OUT_DIR / "MoelotlBloodDeputyStove_north.png"
OUT_MASK = OUT_DIR / "MoelotlBloodDeputyStove_northm.png"

# --- tunables (in 1024 px source space) ------------------------------------
OUTLINE_RADIUS = 16          # thick outer ink contour (8 px at 512)
OUTLINE_SOFTEN = 2.2
OUTLINE_COLOR = (27, 10, 16)  # #1b0a10, same warm ink as Freestyle lines
FIT_PADDING = 12             # transparent pixels around the thick outline at 1024
FINAL = 512


def premult_resize_square(im: Image.Image, box: tuple[float, float, float, float], size: int) -> Image.Image:
    """Crop an arbitrary float box, box-filter via LANCZOS with premultiplied alpha, resize."""
    x0, y0, x1, y1 = box
    arr = np.asarray(im).astype(np.float32) / 255.0
    a = arr[..., 3:4]
    pm = np.concatenate([arr[..., :3] * a, a], axis=2)
    pm_img = Image.fromarray(np.clip(pm * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGBA")
    res = pm_img.resize((size, size), Image.Resampling.LANCZOS, box=(x0, y0, x1, y1))
    r = np.asarray(res).astype(np.float32) / 255.0
    a2 = r[..., 3:4]
    rgb = np.where(a2 > 1e-5, r[..., :3] / np.maximum(a2, 1e-5), 0.0)
    return Image.fromarray(np.clip(np.concatenate([rgb, a2], axis=2) * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGBA")


def smoothstep(lo: float, hi: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def pad_rgba(im: Image.Image, pad: int) -> Image.Image:
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    out.paste(im, (pad, pad))
    return out


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    orig = Image.open(SRC_SPRITE).convert("RGBA")
    W, H = orig.size
    assert (W, H) == (1024, 1024), (W, H)
    arr = np.asarray(orig).astype(np.float32) / 255.0
    alpha = arr[..., 3]
    ab = Image.fromarray(np.where(alpha > 0.02, 255, 0).astype(np.uint8)).getbbox()
    print("source alpha bbox:", ab, "size", (ab[2] - ab[0], ab[3] - ab[1]))

    # --- external ink contour ------------------------------------------------
    solid = (alpha > 0.5).astype(np.uint8) * 255
    dil = Image.fromarray(solid, "L").filter(ImageFilter.MaxFilter(2 * OUTLINE_RADIUS + 1))
    two_px = OUTLINE_RADIUS  # MaxFilter pads keep square corners; soften them
    dil = dil.filter(ImageFilter.GaussianBlur(OUTLINE_SOFTEN))
    arr_dil = np.asarray(dil).astype(np.float32) / 255.0
    outline_a = np.clip((arr_dil - 0.10) / 0.80, 0.0, 1.0)
    outline_arr = np.zeros((H, W, 4), dtype=np.uint8)
    outline_arr[..., 0] = OUTLINE_COLOR[0]
    outline_arr[..., 1] = OUTLINE_COLOR[1]
    outline_arr[..., 2] = OUTLINE_COLOR[2]
    outline_arr[..., 3] = np.clip(outline_a * 255.0 + 0.5, 0, 255).astype(np.uint8)
    outline_img = Image.fromarray(outline_arr, "RGBA")

    PAD = 80
    composed = Image.new("RGBA", (W + 2 * PAD, H + 2 * PAD), (0, 0, 0, 0))
    composed.alpha_composite(outline_img, (PAD, PAD))
    composed.alpha_composite(orig, (PAD, PAD))
    composed.crop((PAD, PAD, PAD + W, PAD + H)).save(RENDERS / "game_outlined_1024.png")

    # --- fit the composed sprite into a square box with a small safe margin ---
    comp_a = np.asarray(composed.getchannel("A"))
    bb = Image.fromarray(np.where(comp_a > 6, 255, 0).astype(np.uint8)).getbbox()
    print("outlined alpha bbox:", bb, "size", (bb[2] - bb[0], bb[3] - bb[1]))
    cw, ch = bb[2] - bb[0], bb[3] - bb[1]
    side = max(cw, ch) + 2 * FIT_PADDING
    cx, cy = (bb[0] + bb[2]) / 2.0, (bb[1] + bb[3]) / 2.0
    box = (cx - side / 2.0, cy - side / 2.0, cx + side / 2.0, cy + side / 2.0)
    print("crop box:", tuple(round(v, 1) for v in box), "side", round(side, 1))
    sprite = premult_resize_square(composed, box, FINAL)
    sprite.save(OUT_SPRITE, "PNG", optimize=True)
    print("saved", OUT_SPRITE, sprite.size, OUT_SPRITE.stat().st_size, "bytes")

    # --- mask ---------------------------------------------------------------
    pass_img = pad_rgba(Image.open(SRC_PASS).convert("RGBA"), PAD)
    # Resample the material pass channels with the exact same crop + scale.
    # (no premultiplication here: the pass is an already-antialiased data map)
    pass_f = Image.fromarray(np.asarray(pass_img).astype(np.float32).astype(np.uint8), "RGBA")

    def channel_resized(ch: int) -> np.ndarray:
        c = pass_f.getchannel(ch).resize((FINAL, FINAL), Image.Resampling.LANCZOS, box=box)
        return np.asarray(c).astype(np.float32) / 255.0

    g_ch = channel_resized(1)

    # v3.16: use the material-pass tint region DIRECTLY.  Do not multiply it by
    # sprite luminance ("ink_gate") any more: that heuristic chewed thin
    # taotie/cloud lines into speckle and made the outline of the fixed-colour
    # beast medallion ragged.  The material pass is rendered without Freestyle,
    # so its G channel is the exact, clean per-material tint region.
    tint_ch = np.clip(g_ch, 0.0, 1.0)

    # Gentle cleanup: values very close to 0/1 become exact to avoid speckle.
    tint_ch[tint_ch < 0.02] = 0.0
    tint_ch[tint_ch > 0.985] = 1.0
    tint_byte = np.clip(tint_ch * 255.0 + 0.5, 0, 255).astype(np.uint8)

    a_ch = np.asarray(sprite.getchannel("A")).astype(np.float32) / 255.0
    mask_arr = np.zeros((FINAL, FINAL, 4), dtype=np.uint8)
    mask_arr[..., 0] = tint_byte
    mask_arr[..., 1] = tint_byte
    mask_arr[..., 2] = tint_byte
    mask_arr[..., 3] = np.clip(a_ch * 255.0 + 0.5, 0, 255).astype(np.uint8)
    mask = Image.fromarray(mask_arr, "RGBA")
    mask.save(OUT_MASK, "PNG", optimize=True)
    print("saved", OUT_MASK, mask.size, OUT_MASK.stat().st_size, "bytes")

    # --- diagnostics ---------------------------------------------------------
    g255 = mask_arr[..., 0]
    opaque = a_ch > 0.5
    print("white/black tint-mask coverage: %.1f%% of opaque pixels are fully tintable, %.1f%% fixed."
          % (100.0 * (g255[opaque] > 240).sum() / max(1, opaque.sum()),
             100.0 * (g255[opaque] < 16).sum() / max(1, opaque.sum())))
    print("tint mask range inside: min %d max %d" % (mask_arr[..., 0][a_ch > .5].min(), mask_arr[..., 0][a_ch > .5].max()))
    print("sprite alpha bbox:", sprite.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox())

    # Black/white tint mask visualisation for review
    gray_vis = Image.fromarray(np.stack([mask_arr[..., 0]] * 3, axis=2), "RGB")
    gray_vis.save(RENDERS / "mask_gray_visual.png")
    gray_vis.save(RENDERS / "mask_G_visual.png")
    gray_vis.save(RENDERS / "mask_R_visual.png")

    # --- tint preview: stone colours multiplied through the black/white mask ---
    stone_colors = [
        ("Marble", (232, 226, 214)),
        ("Sandstone", (190, 164, 116)),
        ("Granite", (126, 124, 122)),
        ("Slate", (84, 84, 90)),
    ]
    tile = 360
    gap = 14
    label_h = 34
    sheet = Image.new("RGB", (len(stone_colors) * tile + (len(stone_colors) + 1) * gap,
                               tile + label_h + 2 * gap), (24, 13, 18))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 18)
    except Exception:
        font = ImageFont.load_default()
    for i, (name, col) in enumerate(stone_colors):
        base = np.asarray(sprite).astype(np.float32) / 255.0
        g = (mask_arr[..., 0].astype(np.float32) / 255.0)[..., None]
        tint = np.array(col, dtype=np.float32) / 255.0
        rgb = base[..., :3] * (1.0 - g + g * tint[None, None, :])
        rgba = np.concatenate([rgb, base[..., 3:4]], axis=2)
        timg = Image.fromarray(np.clip(rgba * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGBA")
        # checker background for transparency
        chk = Image.new("RGB", (tile, tile), (46, 33, 38))
        d = ImageDraw.Draw(chk)
        for yy in range(0, tile, 20):
            for xx in range(0, tile, 20):
                if (xx // 20 + yy // 20) % 2:
                    d.rectangle([xx, yy, xx + 19, yy + 19], fill=(56, 41, 47))
        timg = timg.resize((tile, tile), Image.Resampling.LANCZOS)
        chk.paste(timg, (0, 0), timg)
        x = gap + i * (tile + gap)
        sheet.paste(chk, (x, gap))
        draw.text((x + 6, gap + tile + 4), f"{name}  stuff tint preview", fill=(233, 210, 172), font=font)
    sheet.save(RENDERS / "preview_stuff_tints.png")
    print("saved", RENDERS / "preview_stuff_tints.png")

    # 512 review on dark background
    dark = Image.new("RGBA", (FINAL, FINAL), (26, 13, 18, 255))
    dark.alpha_composite(sprite)
    dark.convert("RGB").save(RENDERS / "preview_512_dark.png")

    return 0


if __name__ == "__main__":
    sys.exit(main())
