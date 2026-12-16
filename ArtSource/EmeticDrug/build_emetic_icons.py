#!/usr/bin/env python3
"""Draw the three stack-tier icons for Moelotl 翻江酊 (emetic tincture).

Style references consulted (do not copy pixels):
  * MoeLotl 3292351432 Axolotl_Apparel/TreasureGourd/TreasureGourd.png
      -> dark aubergine/navy ceramic, cream-gold curling cloud swirls,
         cinnabar cord tied at the waist.
  * MoeLotl: Rigor Mortis 3454053400 InsectBlood/InsectBloodA.png
      -> wide bowl silhouette, thick rough black outer ink line,
         large vivid liquid surface with simple soft ripples.
         (The shipped bowl is white porcelain per user feedback; no dark glaze.)
  * User-provided Majiayao painted-pottery reference
      (references/majiayao_vortex_reference.png)
      -> concentric whirlpool spirals over a parallel wavy-water ribbon with
         dot accents; reinterpreted as cobalt-blue painting on white porcelain.
  * User's bowl sketch in MoelotlEmetic_0.psd (2026-12-16 17:18, 组 1)
      -> outer/inner rim ellipses + hand-drawn lower U-curve.  The lower curve
         is mirrored and smoothed in bowl_lower_y(); the final silhouette is a
         wide shallow bowl, no longer the old tall plugin bowl.
  * User's NEW gourd sketch added to MoelotlEmetic_2_Gourd.psd (2026-12-16 17:56)
      -> wide flat-topped stopper + broad neck, larger round lower bulb, one big
         top swirl and a smiling pair of curls + arc below, diamond knot on the
         right waist with two ribbon ends.  Redrawn as clean splines (guide only,
         not traced 1:1). Hidden copy: references/gourd_user_sketch_512.png.

Tier contents (final smooth / lowered-liquid round, 2026-12-16):
  _0  one wide shallow white-porcelain medicine bowl; the violet liquid sits
      lower with a plain smooth radial gradient (NO surface pattern); the bowl
      body and inner wall are smooth gradients; 3 cobalt concentric whorls +
      water-wave band + dots remain on the exterior
  _1  TWO white-porcelain medicine bowls (the porcelain-bottle draft is removed;
      its renderer and outline constant are no longer retained below), both
      scaled copies of the new sketch silhouette / pattern
  _2  white-porcelain bowl + the redrawn ink-violet medicine gourd: wide
      flat-topped wooden stopper over an antique-gold collar, broad neck, round
      lower bulb with a smiling cloud-face motif, right-side knot + two ribbons
All three sit on the same grey hand-drawn paper mat used by the upstream
Axolotl pills.  Authoring resolution 512 (2x supersampled), shipped 256 RGBA.

Outputs:
  1.7/Textures/Moelotl_Item/MoelotlEmetic/MoelotlEmetic_0.png  (1 dose)
  1.7/Textures/Moelotl_Item/MoelotlEmetic/MoelotlEmetic_1.png  (middle)
  1.7/Textures/Moelotl_Item/MoelotlEmetic/MoelotlEmetic_2.png  (full stack)
  ArtSource/EmeticDrug/previews/emetic_stack_preview.png       (768x256 three-tier sheet)
  .screenshots/MoelotlEmetic_stack_preview.png
  .screenshots/MoelotlEmetic_0..2_preview.png

Only Pillow + numpy are needed.  Run: python build_emetic_icons.py
"""

from __future__ import annotations

import math
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageChops

HERE = Path(__file__).resolve().parent
MOD_ROOT = HERE.parents[1]
OUT_DIR = MOD_ROOT / "1.7" / "Textures" / "Moelotl_Item" / "MoelotlEmetic"
PRE_DIR = HERE / "previews"
SHOT_DIR = MOD_ROOT / ".screenshots"

A = 512                 # logical authoring grid (matches upstream 512px item sheets)
SS = 2                  # supersample while drawing
PX = A * SS             # 1024 pixels
FINAL = 256             # shipping size

# ---- palette (tuned against the two upstream references) -------------------
INK = (19, 14, 18)
INK_SOFT = (54, 38, 46)

PAPER = (188, 186, 182)
PAPER_HI = (211, 208, 201)

BOWL_L = (253, 251, 244)     # white porcelain, lit side (warm ivory)
BOWL_M = (233, 240, 232)     # faint celadon middle tone
BOWL_D = (190, 211, 205)     # cool porcelain shadow
BOWL_LIP = (248, 245, 235)
BOWL_LIP_D = (172, 192, 185)

LIQ_HI = (210, 177, 237)
LIQ_L = (123, 76, 171)
LIQ_M = (83, 42, 121)
LIQ_D = (46, 23, 68)

BLUE = (57, 77, 118)
BLUE_L = (100, 126, 162)

GOURD_L = (92, 74, 108)       # ink-violet glaze, based on TreasureGourd
GOURD_M = (62, 48, 78)
GOURD_D = (38, 29, 51)
GOURD_DD = (25, 20, 35)
GOURD_HI = (152, 128, 172)
CREAM = (232, 213, 163)
CREAM_L = (250, 238, 198)
CREAM_D = (166, 141, 96)

RED = (168, 53, 45)
RED_L = (211, 103, 80)
RED_D = (105, 30, 29)
GOLD = (190, 151, 91)

# hand-drawn paper mat, same bbox family as the upstream Axolotl pill icons
PAPER_PATH = ("M20 310C86 270 169 218 253 184C334 220 416 260 492 300"
              "C433 349 337 407 240 447C159 406 81 354 20 310Z")


# ============================================================================
#  small vector / raster helpers
# ============================================================================

TOKEN = re.compile(r"[MLCQZ]|-?\d+(?:\.\d+)?")


def parse_path(d: str) -> list[tuple[float, float]]:
    """Sample one SVG sub-path (M/L/C/Q/Z) into a dense polyline in 24-grid."""
    tok = TOKEN.findall(d)
    i = 0
    pts: list[tuple[float, float]] = []
    while i < len(tok):
        cmd = tok[i]
        i += 1
        if cmd == "M":
            x, y = float(tok[i]), float(tok[i + 1]); i += 2
            pts = [(x, y)]
        elif cmd == "L":
            x, y = float(tok[i]), float(tok[i + 1]); i += 2
            pts.append((x, y))
        elif cmd == "C":
            x1, y1, x2, y2, x3, y3 = map(float, tok[i:i + 6]); i += 6
            p0 = pts[-1]
            for j in range(1, 25):
                t = j / 24.0
                u = 1.0 - t
                pts.append((u**3*p0[0] + 3*u*u*t*x1 + 3*u*t*t*x2 + t**3*x3,
                            u**3*p0[1] + 3*u*u*t*y1 + 3*u*t*t*y2 + t**3*y3))
        elif cmd == "Q":
            x1, y1, x2, y2 = map(float, tok[i:i + 4]); i += 4
            p0 = pts[-1]
            for j in range(1, 19):
                t = j / 18.0; u = 1.0 - t
                pts.append((u*u*p0[0] + 2*u*t*x1 + t*t*x2,
                            u*u*p0[1] + 2*u*t*y1 + t*t*y2))
        # Z: polygon rasterisation closes implicitly; don't duplicate the point.
    return pts


def path24(d: str, mapper) -> list[tuple[float, float]]:
    return [mapper(x, y) for x, y in parse_path(d)]


def mapper_for(cx: float, cy: float, k: float, ay: float, ky: float | None = None):
    """Map 24-grid coords to authoring pixels. k = x scale, ky = optional y scale."""
    ky = k if ky is None else ky
    return lambda x, y: (cx + (x - 12.0) * k, cy + (y - ay) * ky)


def new_mask() -> Image.Image:
    return Image.new("L", (PX, PX), 0)


def new_layer() -> Image.Image:
    return Image.new("RGBA", (PX, PX), (0, 0, 0, 0))


def _sp(points):
    return [(x * SS, y * SS) for x, y in points]


def mask_poly(points) -> Image.Image:
    m = new_mask()
    ImageDraw.Draw(m).polygon(_sp(points), fill=255)
    return m


def ellipse_points(cx: float, cy: float, rx: float, ry: float, n: int = 96, angle: float = 0.0):
    ca, sa = math.cos(angle), math.sin(angle)
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        out.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return out


def solid(mask: Image.Image, color, alpha: int = 255) -> Image.Image:
    a = np.asarray(mask)
    if alpha != 255:
        a = (a.astype(np.uint16) * alpha // 255).astype(np.uint8)
    out = np.empty((PX, PX, 4), np.uint8)
    out[..., 0], out[..., 1], out[..., 2] = color
    out[..., 3] = a
    return Image.fromarray(out, "RGBA")


def paint(dst: Image.Image, mask: Image.Image, color, alpha: int = 255) -> Image.Image:
    return Image.alpha_composite(dst, solid(mask, color, alpha))


def cel_fill(mask: Image.Image, colors, bias=(0.70, 0.30), cuts=(0.40, 0.72)) -> Image.Image:
    """Three-band hard cel shading across the mask bbox (light->dark)."""
    b = mask.getbbox()
    if b is None:
        return new_layer()
    x0, y0, x1, y1 = b
    xs = (np.arange(x1 - x0, dtype=np.float32) / max(1, x1 - x0 - 1))[None, :]
    ys = (np.arange(y1 - y0, dtype=np.float32) / max(1, y1 - y0 - 1))[:, None]
    t = bias[0] * xs + bias[1] * ys
    idx = np.where(t < cuts[0], 0, np.where(t < cuts[1], 1, 2))
    cmap = np.asarray(colors, np.uint8)
    rgb = cmap[idx]
    out = np.zeros((PX, PX, 4), np.uint8)
    out[y0:y1, x0:x1, :3] = rgb
    out[y0:y1, x0:x1, 3] = np.asarray(mask)[y0:y1, x0:x1]
    return Image.fromarray(out, "RGBA")


def gradient_fill(mask: Image.Image, stops, bias=(0.72, 0.28),
                  radial_center=None, radial_radii=None) -> Image.Image:
    """Continuous smooth-colour fill inside a mask.

    stops: [(position 0..1, (r,g,b)), ...].  By default t is a linear diagonal
    gradient across the mask bbox using `bias`; if radial_center/radial_radii
    (512 authoring coords) are given, t is normalised elliptical distance
    from that centre instead.  Unlike cel_fill this never quantises the colour
    into bands — the bowl body and liquid are shaded with this.
    """
    b = mask.getbbox()
    if b is None:
        return new_layer()
    x0, y0, x1, y1 = b
    xs = (np.arange(x0, x1, dtype=np.float32) + 0.5)[None, :]
    ys = (np.arange(y0, y1, dtype=np.float32) + 0.5)[:, None]
    if radial_center is not None and radial_radii is not None:
        t = np.sqrt(((xs - radial_center[0] * SS) / (radial_radii[0] * SS)) ** 2
                    + ((ys - radial_center[1] * SS) / (radial_radii[1] * SS)) ** 2)
        t = np.clip(t, 0.0, 1.0).astype(np.float32)
    else:
        xn = (xs - x0) / max(1, x1 - x0 - 1)
        yn = (ys - y0) / max(1, y1 - y0 - 1)
        t = np.clip(bias[0] * xn + bias[1] * yn, 0.0, 1.0).astype(np.float32)
    positions = np.asarray([p for p, _ in stops], np.float32)
    colors = np.asarray([c for _, c in stops], np.float32)
    rgb = np.stack([np.interp(t, positions, colors[:, k]) for k in range(3)], axis=-1)
    out = np.zeros((PX, PX, 4), np.uint8)
    out[y0:y1, x0:x1, :3] = np.clip(np.rint(rgb), 0, 255).astype(np.uint8)
    out[y0:y1, x0:x1, 3] = np.asarray(mask)[y0:y1, x0:x1]
    return Image.fromarray(out, "RGBA")


def stroke_layer(layer: Image.Image, points, color, width: float, alpha: int = 255,
                 closed: bool = False) -> Image.Image:
    """Draw a round-capped stroke in authoring units onto an RGBA layer."""
    dr = ImageDraw.Draw(layer)
    p = [(x * SS, y * SS) for x, y in points]
    w = max(1, int(round(width * SS)))
    if closed:
        p = p + [p[0]]
    if len(p) >= 2:
        dr.line(p, fill=color + (alpha,), width=w, joint="curve")
    if not closed:
        r = w / 2.0
        for x, y in (p[0], p[-1]):
            dr.ellipse((x - r, y - r, x + r, y + r), fill=color + (alpha,))
    return layer


def draw_stroke(dst: Image.Image, points, color, width: float, alpha: int = 255,
                closed: bool = False) -> Image.Image:
    lay = new_layer()
    stroke_layer(lay, points, color, width, alpha, closed)
    return Image.alpha_composite(dst, lay)


def clipped(layer: Image.Image, mask: Image.Image) -> Image.Image:
    la = ImageChops.multiply(layer.getchannel("A"), mask)
    layer.putalpha(la)
    return layer


def add_clipped(dst: Image.Image, layer: Image.Image, mask: Image.Image) -> Image.Image:
    return Image.alpha_composite(dst, clipped(layer, mask))


def add_ink(dst: Image.Image, points, width: float = 10.0, closed: bool = False,
            color=INK) -> Image.Image:
    return draw_stroke(dst, points, color, width, 255, closed)


def composite_layer(dst: Image.Image, layer: Image.Image) -> Image.Image:
    return Image.alpha_composite(dst, layer)


# ============================================================================
#  paper mat + ground shadows
# ============================================================================

def draw_paper(dst: Image.Image) -> Image.Image:
    pts = parse_path(PAPER_PATH)
    m = mask_poly(pts)
    # Very gentle two-tone paper shading (top-left a little lighter).
    src = cel_fill(m, [PAPER, (185, 183, 179), (181, 179, 175)], bias=(0.45, 0.55), cuts=(0.53, 0.88))
    dst = Image.alpha_composite(dst, src)
    dst = add_ink(dst, pts, 11.0, closed=True)
    return dst


# ============================================================================
#  tier _0: white-porcelain bowl, shape taken from the user's PSD sketch
# ============================================================================

# The artist sketched a wider/shallower hand-drawn bowl in MoelotlEmetic_0.psd
# on 2026-12-16: outer rim ellipse (50..468 x 218..301 including stroke),
# inner ellipse and a hand-painted lower U-curve.  The lower curve was averaged
# left/right around x=259.5 to remove its skew, then smoothed with a degree-6
# fit (max residual ~0.3 px); a tiny u^6 end correction makes it meet the
# outer ellipse at x=259.5±205.5.  All subsequent tiers reuse this silhouette.
BOWL_CX = 259.5              # rim-ellipse centre in the 512 sketch canvas
BOWL_CY = 259.5
BOWL_RX = 205.5
BOWL_RY = 38.5
BOWL_LOWER_COEF = (-538.9579, 1315.7357, -1247.6282, 530.488,
                   -178.6637, 6.9244, 377.0394)
_BOWL_LOWER_FIX = float(np.polyval(BOWL_LOWER_COEF, 1.0)) - BOWL_CY


def bowl_lower_y(dx: float) -> float:
    u = min(abs(dx) / BOWL_RX, 1.0)
    return float(np.polyval(BOWL_LOWER_COEF, u) - _BOWL_LOWER_FIX * (u ** 6))


def bowl_outline_points(cx: float, cy: float, s: float = 1.0):
    """Closed silhouette: symmetric U-curve then upper rim ellipse arc."""
    pts = []
    for i in range(0, 101):
        dx = -BOWL_RX + 2 * BOWL_RX * i / 100
        pts.append((cx + dx * s, cy + (bowl_lower_y(dx) - BOWL_CY) * s))
    for i in range(1, 96):
        ang = math.pi * i / 96
        pts.append((cx + BOWL_RX * s * math.cos(ang), cy - BOWL_RY * s * math.sin(ang)))
    return pts


def wavy_points(u0: float, u1: float, base: float, amp: float, period: float,
                phase: float = 0.0, n: int = 90):
    pts = []
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        pts.append((u, base + amp * math.sin(2 * math.pi * (u - u0) / period + phase)))
    return pts


def draw_bowl(dst: Image.Image, cx: float, cy: float, s: float = 1.0) -> Image.Image:
    """Wide shallow white-porcelain bowl + Majiayao-style cobalt swirl / wave band.

    (cx, cy) = centre of the outer rim ellipse; s = uniform scale (1.0 = the
    artist's 512 px PSD sketch).  Majiayao reference (user, 2026-12-16):
    concentric whirlpool spirals in a painted band above a parallel wavy-water
    ribbon with dot accents; adapted here as cobalt-blue underglaze painting
    on a white porcelain bowl.
    """
    def L(u, v):
        return (cx + u * s, cy + v * s)

    outer = bowl_outline_points(cx, cy, s)
    m_outer = mask_poly(outer)
    # Smooth continuous porcelain gradient (no hard cel bands).
    obj = gradient_fill(m_outer, [(0.00, BOWL_L), (0.52, BOWL_M), (1.00, BOWL_D)],
                        bias=(0.72, 0.28))

    # The inner wall is visible because the liquid level sits lower in the bowl.
    inner = ellipse_points(cx, cy + 1.5 * s, 199.5 * s, 35.0 * s, 96)
    m_inner = mask_poly(inner)
    well = gradient_fill(m_inner, [(0.00, (174, 199, 194)),
                                  (0.44, (211, 228, 221)),
                                  (0.78, (236, 242, 233)),
                                  (1.00, (247, 245, 235))], bias=(0.06, 0.94))
    obj = Image.alpha_composite(obj, well)

    # ---- lower-level violet tincture: no surface pattern, only a smooth gradient ----
    lx, ly = cx, cy + 7.0 * s
    rx, ry = 185.0 * s, 23.0 * s
    liqpts = ellipse_points(lx, ly, rx, ry, 96)
    m_liq = mask_poly(liqpts)
    liq = gradient_fill(m_liq, [(0.00, (139, 96, 183)),
                               (0.38, (108, 65, 151)),
                               (0.72, (79, 40, 117)),
                               (1.00, (45, 22, 66))],
                        radial_center=(lx - 0.26 * rx, ly - 0.28 * ry),
                        radial_radii=(rx * 1.08, ry * 1.25))
    obj = Image.alpha_composite(obj, liq)
    obj = add_ink(obj, liqpts, 3.6 * s, closed=True)

    # ---- 马家窑式青花外壁纹样: 三个同心螺旋涡纹 + 水波带 + 小圆点 ----
    gl = new_layer()
    main = spiral_points(0, 68, 24.5, 2.8, 1.85, math.radians(280), 1, 130)
    stroke_layer(gl, [L(u, v) for u, v in main], BLUE, 4.8 * s, 225)
    right = spiral_points(104, 68, 18.0, 2.2, 1.55, math.radians(-15), 1, 110)
    left = [(-u, v) for u, v in right]
    for pts in (left, right):
        stroke_layer(gl, [L(u, v) for u, v in pts], BLUE, 3.8 * s, 220)
    for u, v, r in ((0, 68, 3.2), (-104, 68, 2.4), (104, 68, 2.4)):
        gl = paint(gl, mask_poly(ellipse_points(*L(u, v), r * s, r * s, 24)), BLUE, 225)

    # parallel water-wave ribbon under the whorls + dot accents (Majiayao water band)
    stroke_layer(gl, [L(u, v) for u, v in wavy_points(-61, 61, 98.4, 2.5, 30.5, 0.0)],
                 BLUE, 3.2 * s, 215)
    stroke_layer(gl, [L(u, v) for u, v in wavy_points(-56, 56, 104.0, 2.5, 30.5, math.pi)],
                 BLUE_L, 2.8 * s, 205)
    stroke_layer(gl, [L(u, v) for u, v in wavy_points(-39, 39, 98.4, 1.8, 30.5, math.pi)],
                 BLUE_L, 2.3 * s, 185)
    for u, v, r in ((-45, 101.0, 1.5), (-15, 101.0, 1.5), (15, 101.0, 1.5), (45, 101.0, 1.5)):
        gl = paint(gl, mask_poly(ellipse_points(*L(u, v), r * s, r * s, 16)), BLUE, 220)
    obj = add_clipped(obj, gl, m_outer)

    # ---- white-glaze sheen on the left side ----
    hl = new_layer()
    stroke_layer(hl, [L(-166, 34), L(-155, 52), L(-133, 67), L(-108, 79)], (255, 254, 248), 8.0 * s, 190)
    stroke_layer(hl, [L(-176, 24), L(-165, 42)], (255, 254, 248), 3.0 * s, 160)
    obj = add_clipped(obj, hl, m_outer)

    # ---- thick ink contour of the final silhouette ----
    obj = add_ink(obj, outer, 9.2 * s, closed=True)
    return Image.alpha_composite(dst, obj)


def spiral_points(cx, cy, r_out, r_in, turns, start_rad, direction=1, n=96):
    """A spiral in the same 24-unit space the vessel outlines come from."""
    pts = []
    for i in range(n + 1):
        u = i / n
        th = start_rad + direction * 2.0 * math.pi * turns * u
        r = r_out + (r_in - r_out) * u
        pts.append((cx + r * math.cos(th), cy + r * math.sin(th)))
    return pts


def catmull_rom_closed(points, per=4):
    """Dense closed Catmull-Rom polyline through a few control points.

    Keep `per` modest: the resulting point count still gives a smooth 1024px
    outline, while very dense Pillow lines with curved joints can crack.
    """
    pts = np.asarray(points, dtype=np.float64)
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for t in np.linspace(0.0, 1.0, per, endpoint=False):
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t
                       + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                       + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t)
            out.append((float(q[0]), float(q[1])))
    return out


# ============================================================================
#  tier _2: ink-violet medicine gourd, redrawn 2026-12-16 from the user's
#  new sketch: wide mouth + straight stopper, right-side waist knot / two
#  ribbon tails, one large upper swirl, and a smiling two-curl lower cloud.
# ============================================================================

GOURD_ART_OX, GOURD_ART_OY = 248.0, 33.0
GOURD_BODY_LEFT = [
    (86.0, 45.0), (85.0, 56.0), (85.5, 71.0), (91.0, 91.0),
    (75.0, 101.5), (58.0, 116.0), (45.0, 133.0), (37.5, 151.0),
    (33.5, 169.0), (35.0, 187.0), (42.5, 209.0), (50.5, 225.0),
    (36.0, 247.0), (20.5, 263.0), (10.0, 284.0), (4.0, 308.0),
    (2.5, 322.0), (4.0, 340.0), (11.0, 360.0), (27.0, 378.0),
    (48.0, 391.0), (77.0, 400.0), (108.0, 405.0), (121.0, 406.0),
]
GOURD_BODY_LOCAL = GOURD_BODY_LEFT + [(242 - x, y) for x, y in reversed(GOURD_BODY_LEFT[:-1])]
GOURD_CORK_LOCAL = [
    (121, 2.7), (143, 4.0), (155, 7.8), (156.0, 14.0),
    (156.6, 24.0), (157.2, 32.0), (156.8, 38.0),
    (149, 41.0), (136, 42.2), (121, 42.5), (106, 42.2), (93, 41.0), (85.2, 38.0),
    (84.8, 32.0), (85.4, 24.0), (86.0, 14.0), (87, 7.8), (99, 4.0),
]


def build_gourd_layers() -> list[tuple[str, Image.Image]]:
    """Bottom -> top 1024px RGBA layers for the redrawn _2 gourd.

    Coordinates follow the user's 2026-12-16 sketch layer (local 241x407 grid
    at +248,+33 in the 512 canvas) but the shape is redrawn as clean splines:
    the sketch is a guide, not a 1:1 pixel copy.
    """
    def GP(point):
        return (GOURD_ART_OX + point[0], GOURD_ART_OY + point[1])

    def GPL(points):
        return [GP(pt) for pt in points]

    layers: list[tuple[str, Image.Image]] = []

    # -- body silhouette ------------------------------------------------------
    outer = GPL(catmull_rom_closed(GOURD_BODY_LOCAL, 4))
    m_outer = mask_poly(outer)
    body = gradient_fill(m_outer, [(0.00, GOURD_L), (0.56, GOURD_M), (1.00, GOURD_D)],
                         bias=(0.74, 0.26))
    layers.append(("01_葫芦_墨紫渐变底", body))

    # -- soft glaze shine on the two bulbs' left flanks -----------------------
    hl = new_layer()
    stroke_layer(hl, GPL(parse_path("M69 122C58 136 52 153 55 171")), GOURD_HI, 6.8, 120)
    stroke_layer(hl, GPL(parse_path("M63 132C56 143 52 154 53 164")), (190, 169, 206), 2.4, 160)
    stroke_layer(hl, GPL(parse_path("M30 271C22 287 18 305 22 324")), GOURD_HI, 7.2, 130)
    stroke_layer(hl, GPL(parse_path("M25 286C20 299 19 312 23 323")), (190, 169, 206), 2.4, 150)
    layers.append(("02_葫芦_釉面高光", clipped(hl, m_outer)))

    # -- cream-gold face motif: one top spiral, two lower curls + a smile ----
    cloud = new_layer()
    sw = spiral_points(121, 140, 27.0, 10.0, 0.84, math.radians(160), -1, 72)
    sw = [(x, 140 + (y - 140) * 0.88) for x, y in sw]
    stroke_layer(cloud, GPL(sw), CREAM, 7.8, 248)
    sw2 = spiral_points(121, 140, 23.0, 9.8, 0.76, math.radians(160), -1, 58)
    sw2 = [(x, 140 + (y - 140) * 0.88) for x, y in sw2]
    stroke_layer(cloud, GPL(sw2), CREAM_L, 2.4, 190)

    left_curl = spiral_points(77, 308, 21.5, 7.0, 0.93, math.radians(-30), -1, 48)
    left_curl2 = spiral_points(77, 308, 18.8, 7.1, 0.84, math.radians(-30), -1, 40)
    for flip in (False, True):
        sp = [(242 - x, y) for x, y in left_curl] if flip else left_curl
        sp2 = [(242 - x, y) for x, y in left_curl2] if flip else left_curl2
        stroke_layer(cloud, GPL(sp), CREAM, 7.6, 248)
        stroke_layer(cloud, GPL(sp2), CREAM_L, 2.2, 185)

    stroke_layer(cloud, GPL(parse_path("M95 326C105 336 136 336 148 326")), CREAM, 7.3, 248)
    stroke_layer(cloud, GPL(parse_path("M99 328C108 334 132 334 144 327")), CREAM_L, 2.1, 185)
    layers.append(("03_葫芦_米金祥云", clipped(cloud, m_outer)))

    layers.append(("04_葫芦_外轮廓墨线",
                   stroke_layer(new_layer(), outer, INK, 10.2, 255, True)))

    # -- waist band, clipped to the silhouette at its wide ends --------------
    band_top = GPL(parse_path("M44 221C62 230 91 235 121 235C151 235 179 230 198 222"))
    band_bottom = GPL(parse_path("M45 247C67 253 94 258 121 258C148 258 177 254 199 246"))
    m_band = ImageChops.multiply(mask_poly(band_top + list(reversed(band_bottom))), m_outer)
    layers.append(("05_葫芦_红腰带", solid(m_band, RED)))
    band_hi = stroke_layer(new_layer(), GPL(parse_path(
        "M59 235C79 244 101 247 121 247C143 247 162 244 180 237")), RED_L, 2.5, 205)
    layers.append(("06_葫芦_红腰带高光", clipped(band_hi, m_band)))
    band_edges = new_layer()
    stroke_layer(band_edges, band_top, INK, 7.4, 255)
    stroke_layer(band_edges, band_bottom, INK, 7.4, 255)
    layers.append(("07_葫芦_红腰带墨边", clipped(band_edges, m_outer)))

    # -- two ribbon tails from the right-hand knot (no bow loops) ------------
    tails = [
        ("M184 245C177 263 176 281 183 296C188 307 197 318 207 322",
         "M181 260C178 273 177 284 181 294C186 307 194 316 202 320"),
        ("M197 246C206 250 211 258 214 268C217 277 221 285 225 291",
         "M202 249C208 253 212 260 215 268C219 278 222 285 226 290"),
    ]
    tl = new_layer()
    for path, hi in tails:
        pts = GPL(parse_path(path))
        tl = draw_stroke(tl, pts, INK, 19.0, 255)
        tl = draw_stroke(tl, pts, RED, 11.8, 255)
        tl = draw_stroke(tl, GPL(parse_path(hi)), RED_L, 2.3, 185)
    layers.append(("08_葫芦_红飘带", clipped(tl, m_outer)))

    # redraw contour after band / ribbons so the edge ink keeps its width
    layers.append(("09_葫芦_外轮廓墨线_复描",
                   stroke_layer(new_layer(), outer, INK, 10.2, 255, True)))

    # -- diamond knot at the right waist (not a bow) --------------------------
    kp = GPL([(188.0, 217.5), (201.5, 232.5), (189.5, 247.5), (176.0, 232.5)])
    kl = new_layer()
    kl = paint(kl, mask_poly(kp), RED)
    kl = add_ink(kl, kp, 7.2, closed=True)
    kl = paint(kl, mask_poly(GPL([(188.4, 223.0), (196.4, 232.4),
                                  (189.4, 242.0), (181.0, 232.5)])), RED_L, 190)
    layers.append(("10_葫芦_菱形结", kl))

    # -- wide antique-gold mouth collar --------------------------------------
    col_c = GP((121.0, 44.5))
    col_pts = ellipse_points(col_c[0], col_c[1], 40.0, 11.5, 96)
    col_mask = mask_poly(col_pts)
    col = gradient_fill(col_mask, [(0.0, (240, 214, 157)), (0.55, GOLD), (1.0, (112, 78, 49))],
                        bias=(0.22, 0.78))
    col_hi = stroke_layer(new_layer(), GPL(parse_path("M89 42.0C96 36.5 110 35.0 121 35.0")),
                          CREAM_L, 2.3, 185)
    col = add_clipped(col, col_hi, col_mask)
    col = add_ink(col, col_pts, 6.4, closed=True)
    layers.append(("11_葫芦_金口沿", col))

    # -- wooden stopper: broad flat top, slightly narrower at the top --------
    cork_pts = GPL(catmull_rom_closed(GOURD_CORK_LOCAL, 4))
    mc = mask_poly(cork_pts)
    cork_base = gradient_fill(mc, [(0.0, (211, 173, 119)), (0.42, (177, 136, 85)),
                                  (1.0, (104, 71, 43))], bias=(0.33, 0.67))
    layers.append(("12_木塞_渐变主体", cork_base))

    grain = new_layer()
    for path, w, a in [
        ("M96 18C94 24 94 31 96 38", 2.0, 120),
        ("M104 15C102 22 103 31 106 39", 1.7, 105),
        ("M141 18C143 25 143 33 140 40", 2.0, 115),
        ("M147 16C149 22 150 29 149 35", 1.6, 95),
    ]:
        stroke_layer(grain, GPL(parse_path(path)), (88, 58, 33), w, a)
    stroke_layer(grain, GPL(parse_path("M91 19C90 26 90 32 92 37")), (224, 192, 140), 2.4, 130)
    layers.append(("13_木塞_木纹与高光", clipped(grain, mc)))

    top_c = GP((121.0, 13.2))
    top_pts = ellipse_points(top_c[0], top_c[1], 31.4, 7.1, 56)
    top_layer = gradient_fill(mask_poly(top_pts),
                              [(0.0, (230, 202, 150)), (0.56, (192, 153, 101)),
                               (1.0, (136, 98, 61))], bias=(0.28, 0.72))
    top_layer = Image.alpha_composite(top_layer, stroke_layer(
        new_layer(), ellipse_points(top_c[0], top_c[1], 23.0, 4.6, 44),
        (116, 82, 48), 2.1, 125, True))
    layers.append(("14_木塞_顶面亮部", top_layer))

    ink = stroke_layer(new_layer(), cork_pts, INK, 7.8, 255, True)
    ink = Image.alpha_composite(ink, stroke_layer(new_layer(), top_pts, INK, 4.0, 255, True))
    layers.append(("15_木塞_墨线", ink))
    return layers


def draw_gourd(dst: Image.Image) -> Image.Image:
    """Composite the redrawn gourd (no bowl, mat or ground shadow)."""
    for _name, layer in build_gourd_layers():
        dst = Image.alpha_composite(dst, layer)
    return dst


# ============================================================================
#  compose the three tiers
# ============================================================================

def build_icons() -> dict[str, Image.Image]:
    icons = {}

    # _0: a single small bowl on the shared paper mat -------------------------
    a = new_layer()
    a = draw_paper(a)
    a = draw_bowl(a, 259.5, 259.5, 1.0)
    icons["0"] = a.resize((FINAL, FINAL), Image.Resampling.LANCZOS)

    # _1: two white porcelain bowls (the porcelain bottle was removed by user request)
    b = new_layer()
    b = draw_paper(b)
    b = draw_bowl(b, 335, 290, 0.65)
    b = draw_bowl(b, 165, 338, 0.65)
    icons["1"] = b.resize((FINAL, FINAL), Image.Resampling.LANCZOS)

    # _2: larger bowl in front, enlarged ink-violet gourd behind ---------------
    c = new_layer()
    c = draw_paper(c)
    c = draw_gourd(c)
    c = draw_bowl(c, 160, 346, 0.70)
    icons["2"] = c.resize((FINAL, FINAL), Image.Resampling.LANCZOS)
    return icons


def main() -> None:
    PRE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    icons = build_icons()
    for n, im in icons.items():
        path = OUT_DIR / f"MoelotlEmetic_{n}.png"
        im.save(path, optimize=True)
        im.save(SHOT_DIR / f"MoelotlEmetic_{n}_preview.png")
        print(f"wrote {path} {im.size} {im.mode}")

    # 3-up sheet at 256, on the same warm-dark background as the glow previews
    sheet = Image.new("RGBA", (FINAL * 3, FINAL), (29, 23, 21, 255))
    for i, n in enumerate(("0", "1", "2")):
        sheet.alpha_composite(icons[n], (i * FINAL, 0))
    sheet.convert("RGB").save(PRE_DIR / "emetic_stack_preview.png")
    sheet.convert("RGB").save(SHOT_DIR / "MoelotlEmetic_stack_preview.png")
    print("wrote 3-up preview")


if __name__ == "__main__":
    main()
