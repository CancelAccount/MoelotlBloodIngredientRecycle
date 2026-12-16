#!/usr/bin/env python3
"""Compose the review / turn-around sheet for the Blood Fiend Furnace art source.

2400 x 1250 PNG, dark plum paper, four rendered views (game hero + three
orthographic elevations) + palette + technical caption.

Run:  python ArtSource/BloodDeputyStove/compose_review_sheet.py
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
RENDERS = HERE / "renders"
MOD_ROOT = HERE.parents[1]
FINAL_SPRITE = MOD_ROOT / "1.7" / "Textures" / "Moelotl_Buildings" / "MoelotlBloodDeputyStove_north.png"
OUT = RENDERS / "BloodFiendFurnace_three_views.png"
OUT_SHOT = MOD_ROOT / ".screenshots" / "BloodFiendFurnace_three_views.png"

W, H = 2400, 1250
INK = (27, 10, 16)
CREAM = (244, 232, 212)
MUTED = (183, 156, 142)
GOLD = (242, 190, 106)
ACCENT = (255, 106, 78)
CARD = (35, 21, 29)
CARD2 = (29, 17, 24)
BORDER = (96, 45, 57)


def fnt(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(Path(r"C:\Windows\Fonts") / name), size)


F_TITLE = fnt("msyhbd.ttc", 94)
F_SUB = fnt("msyh.ttc", 32)
F_OVER = fnt("msyhbd.ttc", 19)
F_H2 = fnt("msyhbd.ttc", 28)
F_LABEL = fnt("msyhbd.ttc", 30)
F_EN = fnt("segoeui.ttf", 16)
F_SMALL = fnt("msyh.ttc", 16)
F_SMALL_B = fnt("msyhbd.ttc", 16)
F_FOOT = fnt("msyh.ttc", 14)
F_MIX = fnt("msyh.ttc", 16)


def text(draw: ImageDraw.ImageDraw, xy, s, font, fill=CREAM, anchor="la"):
    draw.text(xy, s, font=font, fill=fill, anchor=anchor)


def premult_resize(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    arr = np.asarray(im).astype(np.float32) / 255.0
    a = arr[..., 3:4]
    pm = np.concatenate([arr[..., :3] * a, a], axis=2)
    pmi = Image.fromarray(np.clip(pm * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGBA")
    r = pmi.resize(size, Image.Resampling.LANCZOS)
    rarr = np.asarray(r).astype(np.float32) / 255.0
    a2 = rarr[..., 3:4]
    rgb = np.where(a2 > 1e-5, rarr[..., :3] / np.maximum(a2, 1e-5), 0.0)
    return Image.fromarray(np.clip(np.concatenate([rgb, a2], axis=2) * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGBA")


def add_outer_outline(im: Image.Image, radius: int = 12, soften: float = 1.8,
                      color=(27, 10, 16)) -> Image.Image:
    arr = np.asarray(im).astype(np.float32) / 255.0
    alpha = arr[..., 3]
    solid = (alpha > 0.5).astype(np.uint8) * 255
    dil = Image.fromarray(solid, "L").filter(ImageFilter.MaxFilter(2 * radius + 1))
    dil = dil.filter(ImageFilter.GaussianBlur(soften))
    da = np.asarray(dil).astype(np.float32) / 255.0
    oa = np.clip((da - 0.10) / 0.80, 0, 1)
    ol = np.zeros((im.height, im.width, 4), dtype=np.uint8)
    ol[..., 0], ol[..., 1], ol[..., 2] = color
    ol[..., 3] = np.clip(oa * 255.0 + 0.5, 0, 255).astype(np.uint8)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(Image.fromarray(ol, "RGBA"))
    out.alpha_composite(im)
    return out


def fit_center(im: Image.Image, box_w: int, box_h: int, pad: int = 12) -> Image.Image:
    a = np.asarray(im.getchannel("A"))
    bb = Image.fromarray(np.where(a > 8, 255, 0).astype(np.uint8)).getbbox()
    crop = im.crop(bb)
    cw, ch = crop.size
    scale = min((box_w - 2 * pad) / cw, (box_h - 2 * pad) / ch)
    nw, nh = max(1, int(round(cw * scale))), max(1, int(round(ch * scale)))
    res = premult_resize(crop, (nw, nh))
    out = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    out.alpha_composite(res, ((box_w - nw) // 2, (box_h - nh) // 2))
    return out


def rounded_card(dst: Image.Image, box, fill, outline, radius=24, width=2):
    d = ImageDraw.Draw(dst)
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def main() -> int:
    # --- background: dark plum vertical gradient + warm halo behind the hero ---
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    bg0 = np.array([25, 13, 19], dtype=np.float32)
    bg1 = np.array([12, 6, 10], dtype=np.float32)
    bg = bg0[None, None, :] * (1 - yy[..., None]) + bg1[None, None, :] * yy[..., None]
    bg = np.repeat(bg, W, axis=1)
    xx = np.arange(W, dtype=np.float32)[None, :]
    yyv = np.arange(H, dtype=np.float32)[:, None]
    r2 = ((xx - 450) / 620.0) ** 2 + ((yyv - 690) / 620.0) ** 2
    halo = np.exp(-r2 * 1.8)[..., None] * np.array([70, 18, 28], dtype=np.float32)
    bg = bg + halo
    canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    d = ImageDraw.Draw(canvas)
    # top hairline
    d.line([(56, 206), (2344, 206)], fill=(93, 48, 60), width=1)

    # --- title block -------------------------------------------------------------
    text(d, (58, 44), "MOELOTL  ·  ART SOURCE  /  BLOOD FIEND FURNACE", F_OVER, GOLD)
    text(d, (52, 66), "血煞炉", F_TITLE, CREAM)
    text(d, (344, 112), "三视图  ·  THREE-VIEW MAQUETTE", F_SUB, MUTED)
    text(d, (2340, 70), "512 × 512  ·  CutoutComplex  ·  Graphic_Multi", F_EN, MUTED, "ra")
    text(d, (2340, 98), "Blender 5.3.1  ·  EEVEE  ·  Shader-to-RGB 三阶色带  ·  Freestyle 墨线", F_MIX, MUTED, "ra")

    # --- hero card ----------------------------------------------------------------
    hx, hy, hw, hh = 56, 226, 820, 940
    rounded_card(canvas, (hx, hy, hx + hw, hy + hh), CARD2, BORDER, radius=28)
    # inner glow behind the object
    glow = Image.new("RGBA", (hw - 2, hh - 2), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for r, alpha in [(380, 12), (310, 16), (235, 18)]:
        gd.ellipse([(hw - 2) // 2 - r, (hh - 2) // 2 - r + 20, (hw - 2) // 2 + r, (hh - 2) // 2 + r + 20],
                   fill=(140, 30, 45, alpha))
    glow = glow.filter(ImageFilter.GaussianBlur(28))
    canvas.alpha_composite(glow, (hx + 1, hy + 1))

    sprite = Image.open(RENDERS / "game_outlined_1024.png").convert("RGBA")
    # game_outlined has transparent margins; fit it to the card.
    hero = fit_center(sprite, 800, 830, pad=14)
    canvas.alpha_composite(hero, (hx + 10, hy + 74))
    d = ImageDraw.Draw(canvas)
    text(d, (hx + 32, hy + 24), "游戏主视角", F_LABEL, CREAM)
    text(d, (hx + 218, hy + 36), "IN-GAME SPRITE  ·  3.5 TILES", F_EN, GOLD)
    text(d, (hx + 32, hy + hh - 54), "38° 俯视角 · 与普通返魂炉同尺寸的独立血煞建筑", F_SMALL, MUTED)
    text(d, (hx + hw - 30, hy + hh - 54), "01", F_EN, GOLD, "ra")

    # --- three orthographic views ------------------------------------------------
    rx = 908
    rw = 1436
    cap = 20
    pw = (rw - 2 * cap) // 3
    py, ph = 292, 494
    views = [
        ("正视图", "FRONT ELEVATION", "view_front_1024.png", "0° · 正交"),
        ("侧视图", "SIDE ELEVATION", "view_side_1024.png", "90° · 正交"),
        ("俯视图", "TOP PLAN", "view_top_1024.png", "90° · 正交"),
    ]
    for i, (zh, en, fn, note) in enumerate(views):
        x = rx + i * (pw + cap)
        rounded_card(canvas, (x, py, x + pw, py + ph), CARD2, BORDER, radius=24)
        im = Image.open(RENDERS / fn).convert("RGBA")
        im = add_outer_outline(im, radius=12, soften=1.8)
        panel = fit_center(im, pw - 24, pw - 24, pad=8)
        canvas.alpha_composite(panel, (x + 12, py + 10))
        d = ImageDraw.Draw(canvas)
        d.line([(x + 24, py + ph - 72), (x + pw - 24, py + ph - 72)], fill=(63, 36, 47), width=1)
        text(d, (x + 26, py + ph - 62), zh, F_LABEL, CREAM)
        text(d, (x + 128, py + ph - 50), en, F_EN, GOLD)
        text(d, (x + pw - 26, py + ph - 48), note, F_SMALL, MUTED, "ra")
        text(d, (x + pw - 26, py + 18), f"0{i + 2}", F_EN, MUTED, "ra")

    # --- palette / technical block ----------------------------------------------
    bx, by, bw, bh = rx, 812, rw, 354
    rounded_card(canvas, (bx, by, bx + bw, by + bh), (24, 14, 20), BORDER, radius=24)
    d = ImageDraw.Draw(canvas)
    text(d, (bx + 28, by + 18), "三阶色板 / PALETTE", F_H2, CREAM)
    text(d, (bx + bw - 28, by + 27), "Cel ramp = shadow · mid · highlight", F_EN, MUTED, "ra")

    rows = [
        ("石料 · stuff", ["#8f8c90", "#c9c5c1", "#f7f3ec"], "遮罩白（R=G）· 随建材染色"),
        ("血釉", ["#4a0714", "#a5152b", "#ff5b4e"], "遮罩黑 · 固定色"),
        ("焦铁", ["#10070d", "#341522", "#6a3546"], "遮罩黑 · 固定色"),
        ("骨牙", ["#897862", "#dec59c", "#fff0cf"], "遮罩黑 · 固定色"),
        ("刻石", ["#3a3038", "#73626c", "#b1a1a5"], "遮罩黑 · 哑光无金属"),
        ("血池", ["#22040a", "#400611", "#8f1929"], "遮罩黑 · 静态水面 · 暗淡光晕"),
    ]
    sw_w, sw_h = 206, 44
    gap_x = (bw - 56 - 6 * sw_w) // 5
    for i, (name, cols, note) in enumerate(rows):
        sx = bx + 28 + i * (sw_w + gap_x)
        sy = by + 72
        for j, hx_col in enumerate(cols):
            rgb = tuple(int(hx_col[k:k + 2], 16) for k in (1, 3, 5))
            d.rounded_rectangle([sx + j * (sw_w // 3), sy, sx + (j + 1) * (sw_w // 3) + (2 if j < 2 else 0), sy + sw_h],
                                radius=7, fill=rgb + (255,))
        text(d, (sx, sy + sw_h + 8), name, F_SMALL_B, CREAM)
        text(d, (sx, sy + sw_h + 30), note, F_SMALL, MUTED)

    d.line([(bx + 28, by + 196), (bx + bw - 28, by + 196)], fill=(63, 36, 47), width=1)
    spec = [
        "资产  1.7/Textures/Moelotl_Buildings/  ·  主图 MoelotlBloodDeputyStove_north.png  ·  遮罩 MoelotlBloodDeputyStove_northm.png",
        "遮罩  纯黑白（R=G=B）：白 = 随 stuff 染色  ·  黑 = 固定色  ·  A = 与主图同轮廓（CutoutComplex：R 染色，G=colorTwo 白；无光泽通道）  —— 实际命名 _northm（无下划线）",
        "构成  睚眦石雕圆徽（刻石眉角/须 · 骨牙 · 血玉；中央兽面无眼） · 薄壁八方炉口 · 四边饕餮纹（v3.8 拓片式加密 · 带纹样眼）+ 两侧云雷纹（材料色） · 四角血珠 · 八边形静止血池 · 血泪侧印",
        "修订  无眼兽面；静态血池 · 暗淡光晕；尖牙单面贴片；饕餮纹加密；BloodCrack 已删；纹样可染刻石；单灯顶光无影；单组件可染三棱锥爪；顶部描边补全；无鼻孔、16 牙随嘴形；唇盖牙根",
        "渲染  三渲二 3D 母版：三阶硬色带 + 墨线；外轮廓 16px@1024 后处理；Blender 5.3.1 EEVEE · 2026-12-15 修订 v3",
    ]
    for i, line in enumerate(spec):
        text(d, (bx + 28, by + 204 + i * 26), line, F_SMALL, CREAM if i == 0 else MUTED)

    # --- footer ------------------------------------------------------------------
    d.line([(56, 1192), (2344, 1192)], fill=(93, 48, 60), width=1)
    text(d, (56, 1204), "MOELOTL BLOOD INGREDIENT RECYCLE  /  ArtSource · BloodDeputyStove", F_FOOT, MUTED)
    text(d, (2344, 1204), "血煞炉  ·  Blood Fiend Furnace  ·  review sheet v3.20（薄壁 · 八边形静止血池 · 暗淡光晕 · 16牙随嘴形 · 无鼻孔 · 唇盖牙根 · 单组件可染三棱锥爪 · 两侧云雷纹 · 可染刻石 · 垂直顶光 · 纹样描边补全）", F_FOOT, MUTED, "ra")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(OUT, "PNG", optimize=True)
    OUT_SHOT.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(OUT_SHOT, "PNG", optimize=True)
    print("saved", OUT, canvas.size, OUT.stat().st_size)
    print("saved", OUT_SHOT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
