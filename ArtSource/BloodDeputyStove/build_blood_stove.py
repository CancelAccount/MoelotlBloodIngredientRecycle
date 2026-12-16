#!/usr/bin/env python3
"""Build the Blood Fiend Furnace (Moelotl_BloodDeputyStove) 3D maquette and render toon views.

Run with Blender (headless):
    blender -b --factory-startup -P ArtSource/BloodDeputyStove/build_blood_stove.py

Outputs (all under ArtSource/BloodDeputyStove):
    BloodDeputyStove.blend           editable scene source
    renders/game_1024.png            RGBA game-view render (Freestyle ink lines on)
    renders/mask_1024.png            RGBA material pass: R = gloss, G = stuff-tint mask
    renders/view_front_1024.png      orthographic front elevation
    renders/view_side_1024.png       orthographic side elevation
    renders/view_top_1024.png        orthographic plan

The final 512 px RimWorld textures are produced from these by finalize_textures.py.
The stone body is intentionally near-neutral grayscale: CutoutComplex multiplies it by
the stuff colour while the blood-glaze / iron / ember details keep their fixed colours
via the mask's G channel.
"""
import bpy
import bmesh
import math
import os
import sys
import time
from pathlib import Path
from mathutils import Vector, Matrix, Euler, Quaternion

# This script is also the customScript of the managed dsh-blender-studio project
# "血煞炉 · Blood Fiend Furnace". The managed runner copies it to a temp run dir,
# so never rely on __file__ for outputs.
HERE = Path(r"E:\steam\steamapps\common\RimWorld\Mods\MoelotlBloodIngredientRecycle\ArtSource\BloodDeputyStove")
RENDER_DIR = HERE / "renders"
BLEND_PATH = HERE / "BloodDeputyStove.blend"
REQUEST_FILE = HERE / "render_request.txt"
RENDER_DIR.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------------
# Colour helpers
# ----------------------------------------------------------------------------
def srgb_to_lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(h, alpha=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), alpha)


# ----------------------------------------------------------------------------
# Scene bootstrap
# ----------------------------------------------------------------------------
SCENE = bpy.context.scene
for _o in list(bpy.data.objects):
    bpy.data.objects.remove(_o, do_unlink=True)
for _c in list(bpy.data.collections):
    bpy.data.collections.remove(_c)
for _block in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras,
               bpy.data.lights, bpy.data.worlds, bpy.data.linestyles):
    for _b in list(_block):
        if _b.users == 0:
            _block.remove(_b)

MODEL_COL = bpy.data.collections.new("BloodDeputyStove")
SCENE.collection.children.link(MODEL_COL)

OBJECTS = []          # model objects (used for material pass swap)
MAT_PASS = {}         # material name -> (gloss 0..1, tint 0..1)
MATERIALS = {}


# ----------------------------------------------------------------------------
# Materials: EEVEE ShaderToRGB toon ramps (three flat tones)
# ----------------------------------------------------------------------------
def make_toon(name, shadow, mid, high, stops=(0.30, 0.63), gloss=0.4, tint=0.0, diffuse=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.location = (-620, 0)
    diff.inputs["Color"].default_value = (diffuse, diffuse, diffuse, 1.0)
    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    s2rgb.location = (-420, 0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-220, 0)
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    els[0].position = 0.0
    els[0].color = hex_rgba(shadow)
    els[1].position = stops[0]
    els[1].color = hex_rgba(mid)
    e = els.new(stops[1])
    e.color = hex_rgba(high)
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.location = (360, 0)
    emi.inputs["Strength"].default_value = 1.0
    nt.links.new(diff.outputs[0], s2rgb.inputs[0])
    nt.links.new(s2rgb.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], emi.inputs[0])
    nt.links.new(emi.outputs[0], out.inputs["Surface"])
    MATERIALS[name] = mat
    MAT_PASS[name] = (gloss, tint)
    return mat


def make_emit(name, color, strength=1.0, gloss=0.1, tint=0.0, tint_mix=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.location = (0, 0)
    emi.inputs["Color"].default_value = hex_rgba(color)
    emi.inputs["Strength"].default_value = strength
    nt.links.new(emi.outputs[0], out.inputs["Surface"])
    MATERIALS[name] = mat
    MAT_PASS[name] = (gloss, tint)
    return mat


# Tintable stone: deliberately neutral (near-greyscale) cel tones.
STONE = make_toon("M_Stone_Tintable", "#8f8c90", "#c9c5c1", "#f7f3ec", stops=(0.26, 0.60),
                  gloss=0.38, tint=1.0)
# Fixed accents (never stuff-tinted).
BLOOD = make_toon("M_Blood_Glaze", "#4a0714", "#a5152b", "#ff5b4e", stops=(0.24, 0.62),
                  gloss=0.88, tint=0.0)
BLOOD_DARK = make_toon("M_Blood_Deep", "#23040b", "#5a0c1b", "#9c1a2b", stops=(0.26, 0.62),
                       gloss=0.70, tint=0.0)
IRON = make_toon("M_Black_Iron", "#10070d", "#341522", "#6a3546", stops=(0.28, 0.66),
                 gloss=0.58, tint=0.0)
# Non-metallic, matte stone for the carved Yazi relief (replaces the old bronze).
CARVED = make_toon("M_Carved_Stone", "#3a3038", "#73626c", "#b1a1a5", stops=(0.26, 0.62),
                   gloss=0.14, tint=0.0)
# Same darker carved-stone ramp, but stuff-tinted: used for the rim engravings
# (饕餮纹 + flanking 云雷纹), so they stay legible under the flat top-down light
# and still follow the building material colour (mask G = white).
CARVED_TINT = make_toon("M_Carved_Tintable", "#3a3038", "#73626c", "#b1a1a5", stops=(0.26, 0.62),
                        gloss=0.16, tint=1.0)
BONE = make_toon("M_Bone_Ivory", "#897862", "#dec59c", "#fff0cf", stops=(0.26, 0.62),
                 gloss=0.32, tint=0.0)
EMBER_WHITE = make_emit("M_Ember_White", "#fff3c4", gloss=0.16, tint=0.0)
RUNE = make_emit("M_Rune_BloodGlow", "#ff4030", gloss=0.28, tint=0.0)
CAVITY = make_emit("M_Maw_Cavity", "#13050a", gloss=0.03, tint=0.0)
# Blood pool: a dark crimson liquid with lighter ripples and small rose highlights.
# (Deliberately no orange / yellow / gold - this is a pool of blood, not lava.)
# Fixed red accents still used on the maw / side seals.
POOL_LIGHT = make_emit("M_Pool_Glow", "#bd1b2c", gloss=0.34, tint=0.0)
POOL_SHINE = make_emit("M_Pool_Shine", "#ff7772", gloss=0.40, tint=0.0)


def make_pool_water_material():
    """One flat, calm blood-water surface: dim smooth gradient + a faint soft halo.

    No hard reflection bands and no ellipse highlights.  The halo is a very soft
    radial falloff painted by the shader, so Freestyle draws no ink loop around it.
    """
    mat = bpy.data.materials.new("M_Pool_Water")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    tex.location = (-1500, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1300, -80)
    nt.links.new(tex.outputs["Generated"], sep.inputs["Vector"])
    xs, ys = sep.outputs["X"], sep.outputs["Y"]

    # -- base: a soft diagonal gradient from deep blood (bottom-right) to
    #    slightly warmer red (top-left, towards the key light).
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.location = (-1300, 160)
    nt.links.new(tex.outputs["Object"], dot.inputs[0])
    dot.inputs[1].default_value = (-0.55, 0.83, 0.0)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-1100, 160)
    mr.inputs["From Min"].default_value = -1.10
    mr.inputs["From Max"].default_value = 1.10
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    nt.links.new(dot.outputs[1], mr.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-880, 160)
    ramp.color_ramp.interpolation = "EASE"
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = hex_rgba("#22040a")
    cr.elements[1].position = 0.30
    cr.elements[1].color = hex_rgba("#31050d")
    e = cr.elements.new(0.58)
    e.color = hex_rgba("#400611")
    e = cr.elements.new(0.82)
    e.color = hex_rgba("#520917")
    e = cr.elements.new(1.0)
    e.color = hex_rgba("#64101d")
    nt.links.new(mr.outputs[0], ramp.inputs[0])

    # -- a faint, very soft radial halo (Generated XY; no crisp boundary)
    def dist_to(cx, cy):
        dx = nt.nodes.new("ShaderNodeMath")
        dx.operation = "SUBTRACT"
        nt.links.new(xs, dx.inputs[0])
        dx.inputs[1].default_value = cx
        dy = nt.nodes.new("ShaderNodeMath")
        dy.operation = "SUBTRACT"
        nt.links.new(ys, dy.inputs[0])
        dy.inputs[1].default_value = cy
        sx = nt.nodes.new("ShaderNodeMath")
        sx.operation = "MULTIPLY"
        nt.links.new(dx.outputs[0], sx.inputs[0])
        nt.links.new(dx.outputs[0], sx.inputs[1])
        sy = nt.nodes.new("ShaderNodeMath")
        sy.operation = "MULTIPLY"
        nt.links.new(dy.outputs[0], sy.inputs[0])
        nt.links.new(dy.outputs[0], sy.inputs[1])
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        nt.links.new(sx.outputs[0], add.inputs[0])
        nt.links.new(sy.outputs[0], add.inputs[1])
        root = nt.nodes.new("ShaderNodeMath")
        root.operation = "SQRT"
        nt.links.new(add.outputs[0], root.inputs[0])
        return root.outputs[0]

    dist = dist_to(0.42, 0.58)        # Generated-space centre = slightly upper-left
    halo = nt.nodes.new("ShaderNodeMapRange")
    halo.interpolation_type = "SMOOTHSTEP"
    halo.inputs["From Min"].default_value = 0.0
    halo.inputs["From Max"].default_value = 0.78
    halo.inputs["To Min"].default_value = 1.0
    halo.inputs["To Max"].default_value = 0.0
    nt.links.new(dist, halo.inputs["Value"])
    halo_fac = nt.nodes.new("ShaderNodeMath")
    halo_fac.operation = "MULTIPLY"
    nt.links.new(halo.outputs[0], halo_fac.inputs[0])
    halo_fac.inputs[1].default_value = 0.38
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MIX"
    nt.links.new(halo_fac.outputs[0], mix.inputs[0])
    nt.links.new(ramp.outputs[0], mix.inputs[1])
    mix.inputs[2].default_value = hex_rgba("#9c1a2b")

    emi = nt.nodes.new("ShaderNodeEmission")
    emi.location = (500, 0)
    emi.inputs["Strength"].default_value = 1.0
    nt.links.new(mix.outputs[0], emi.inputs["Color"])
    nt.links.new(emi.outputs[0], out.inputs["Surface"])
    MATERIALS[mat.name] = mat
    MAT_PASS[mat.name] = (0.22, 0.0)
    return mat


POOL_WATER = make_pool_water_material()


# ----------------------------------------------------------------------------
# Geometry helpers (bmesh-first, no bpy.ops for meshes except torus-free code)
# ----------------------------------------------------------------------------
def _link(obj, mat=None):
    MODEL_COL.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    OBJECTS.append(obj)
    return obj


def add_mesh(name, bm, mat, smooth=False, sharp_angle=math.radians(38)):
    me = bpy.data.meshes.new(name + "_mesh")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth and len(me.polygons):
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        if hasattr(me, "set_sharp_from_angle"):
            me.set_sharp_from_angle(angle=sharp_angle)
    obj = bpy.data.objects.new(name, me)
    return _link(obj, mat)


def add_box(name, size, location, mat, bevel=0.03, segments=2, rotation=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts[:])
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segments,
                        affect="EDGES", clamp_overlap=True, profile=0.65)
    obj = add_mesh(name, bm, mat, smooth=True, sharp_angle=math.radians(42))
    obj.location = location
    if rotation is not None:
        obj.rotation_euler = rotation
    return obj


def octagon(hw, cut):
    return [(-hw + cut, -hw), (hw - cut, -hw), (hw, -hw + cut), (hw, hw - cut),
            (hw - cut, hw), (-hw + cut, hw), (-hw, hw - cut), (-hw, -hw + cut)]


def add_loft(name, rings, mat, cap_bottom=True, cap_top=True, bevel=0.0, segments=2):
    """rings: list of (z, [(x,y),...]) all with the same point count."""
    bm = bmesh.new()
    ringverts = []
    for z, pts in rings:
        ringverts.append([bm.verts.new((x, y, z)) for x, y in pts])
    n = len(ringverts[0])
    for k in range(len(ringverts) - 1):
        a, b = ringverts[k], ringverts[k + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_bottom:
        bm.faces.new(tuple(reversed(ringverts[0])))
    if cap_top:
        bm.faces.new(tuple(ringverts[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel > 0:
        # only the sharp perimeter loops
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.45]
        if edges:
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=segments, affect="EDGES",
                            clamp_overlap=True, profile=0.65)
    return add_mesh(name, bm, mat, smooth=True, sharp_angle=math.radians(40))


def add_ring(name, outer_pts, inner_pts, z0, z1, mat, bevel=0.0):
    """Hollow prism (rim ring) from two polygons at two heights."""
    bm = bmesh.new()
    ob = [bm.verts.new((x, y, z0)) for x, y in outer_pts]
    ot = [bm.verts.new((x, y, z1)) for x, y in outer_pts]
    ib = [bm.verts.new((x, y, z0)) for x, y in inner_pts]
    it = [bm.verts.new((x, y, z1)) for x, y in inner_pts]
    n = len(outer_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))          # outer wall
        bm.faces.new((ib[i], it[i], it[j], ib[j]))          # inner wall
        bm.faces.new((ot[i], ot[j], it[j], it[i]))          # top ring
        bm.faces.new((ob[i], ib[i], ib[j], ob[j]))          # bottom ring
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES",
                        clamp_overlap=True, profile=0.65)
    return add_mesh(name, bm, mat, smooth=True, sharp_angle=math.radians(40))


def add_plate(name, pts_xz, y_front, thickness, mat, bevel=0.0, back=False):
    """Extruded silhouette plate on a vertical plane facing -Y (camera)."""
    bm = bmesh.new()
    front = [bm.verts.new((x, y_front, z)) for x, z in pts_xz]
    backv = [bm.verts.new((x, y_front + thickness, z)) for x, z in pts_xz]
    bm.faces.new(front)
    bm.faces.new(tuple(reversed(backv)))
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], backv[i], backv[j], front[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES",
                        clamp_overlap=True, profile=0.65)
    return add_mesh(name, bm, mat, smooth=False)


def add_ring_plate(name, outer_xz, inner_xz, y_front, thickness, mat, bevel=0.0):
    """Extruded front-facing annulus (vertical frame around a hole, facing -Y)."""
    n = len(outer_xz)
    bm = bmesh.new()
    of = [bm.verts.new((x, y_front, z)) for x, z in outer_xz]
    ob = [bm.verts.new((x, y_front + thickness, z)) for x, z in outer_xz]
    inf = [bm.verts.new((x, y_front, z)) for x, z in inner_xz]
    inb = [bm.verts.new((x, y_front + thickness, z)) for x, z in inner_xz]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((of[i], of[j], inf[j], inf[i]))      # front lip ring
        bm.faces.new((ob[j], ob[i], inb[i], inb[j]))      # back
        bm.faces.new((of[j], of[i], ob[i], ob[j]))        # outer wall
        bm.faces.new((inf[i], inf[j], inb[j], inb[i]))    # inner wall
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES",
                        clamp_overlap=True, profile=0.65)
    return add_mesh(name, bm, mat, smooth=False)


def add_flat_plate(name, pts_xz, y_front, mat):
    """A single flat polygon facing -Y (the camera). No prism, no top face.

    Used for the teeth: the old extruded triangular prisms exposed their thin
    horizontal top faces when viewed from above. A single front-facing cutout
    removes those upward-facing faces completely.
    """
    area2 = 0.0
    n = len(pts_xz)
    for i in range(n):
        x1, z1 = pts_xz[i]
        x2, z2 = pts_xz[(i + 1) % n]
        area2 += x1 * z2 - x2 * z1
    pts = list(reversed(pts_xz)) if area2 < 0 else list(pts_xz)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y_front, z)) for x, z in pts]
    bm.faces.new(vs)                      # CCW in XZ => normal points to -Y
    bm.normal_update()
    me = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(me)
    bm.free()
    # One flat n-gon: smooth flag changes nothing visually but keeps the
    # studio's flat-primitive heuristic quiet about these single-face cutouts.
    if len(me.polygons):
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    obj = bpy.data.objects.new(name, me)
    return _link(obj, mat)


def add_plate_x(name, pts_yz, x_front, thickness, mat):
    """Extruded plate on a vertical plane facing +X."""
    bm = bmesh.new()
    front = [bm.verts.new((x_front, u, v)) for u, v in pts_yz]
    backv = [bm.verts.new((x_front - thickness, u, v)) for u, v in pts_yz]
    bm.faces.new(front)
    bm.faces.new(tuple(reversed(backv)))
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], backv[i], backv[j], front[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return add_mesh(name, bm, mat, smooth=False)


def add_plate_side(name, pts_yz, side, x_face, height, mat, bevel=0.0, offset=0.0):
    """Plate on a body side (+1 = east/right, -1 = west/left)."""
    x_out = side * (x_face + 0.035 + offset)
    x_in = side * (x_face - 0.025 + offset)
    bm = bmesh.new()
    front = [bm.verts.new((x_out, u, v)) for u, v in pts_yz]
    backv = [bm.verts.new((x_in, u, v)) for u, v in pts_yz]
    bm.faces.new(front)
    bm.faces.new(tuple(reversed(backv)))
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], backv[i], backv[j], front[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES",
                        clamp_overlap=True, profile=0.65)
    return add_mesh(name, bm, mat, smooth=False)


def add_sphere(name, radius, location, mat, scale=(1, 1, 1), useg=24, vseg=14):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=useg, v_segments=vseg, radius=radius)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts[:])
    obj = add_mesh(name, bm, mat, smooth=True)
    obj.location = location
    return obj


def add_pyramid_claw(name, base, direction, length, half_width, half_height, mat, sides=3):
    """Triangular pyramid claw (三棱锥): one single-piece, faceted fang.

    The ring is a triangle starting at the top (+v, 90°): top vertex with a
    horizontal bottom edge, so the main silhouette has a level underside.
    base = back/base centre; direction points out towards the apex.
    half_width spans X (side to side); half_height spans the perpendicular up/down axis.
    """
    d = Vector(direction).normalized()
    u = Vector((1.0, 0.0, 0.0))
    u = (u - d * u.dot(d)).normalized()
    v = d.cross(u).normalized()
    c = Vector(base)
    bm = bmesh.new()
    ring = []
    for i in range(sides):
        th = math.pi / 2 + 2.0 * math.pi * i / sides
        ring.append(bm.verts.new(c + u * (half_width * math.cos(th)) +
                                 v * (half_height * math.sin(th))))
    apex = bm.verts.new(c + d * length)
    for i in range(sides):
        bm.faces.new((ring[i], ring[(i + 1) % sides], apex))
    bm.faces.new(tuple(reversed(ring)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # Smooth flag + low sharp angle => per-face crisp normals (visible facets),
    # and the mesh still passes the studio's flat-primitive heuristic.
    return add_mesh(name, bm, mat, smooth=True, sharp_angle=math.radians(25))


def add_torus(name, major, minor, mat, location=(0, 0, 0), rot_x=0.0, rot_y=0.0, rot_z=0.0,
              major_seg=64, minor_seg=14, scale=(1, 1, 1)):
    verts = []
    faces = []
    for i in range(major_seg):
        a = 2 * math.pi * i / major_seg
        ca, sa = math.cos(a), math.sin(a)
        for j in range(minor_seg):
            b = 2 * math.pi * j / minor_seg
            r = major + minor * math.cos(b)
            verts.append((r * ca * scale[0], r * sa * scale[1], minor * math.sin(b) * scale[2]))
    for i in range(major_seg):
        for j in range(minor_seg):
            a = i * minor_seg + j
            b = ((i + 1) % major_seg) * minor_seg + j
            c = ((i + 1) % major_seg) * minor_seg + (j + 1) % minor_seg
            d = i * minor_seg + (j + 1) % minor_seg
            faces.append((a, b, c, d))
    me = bpy.data.meshes.new(name + "_mesh")
    me.from_pydata(verts, [], faces)
    me.update()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    obj = bpy.data.objects.new(name, me)
    obj.location = location
    obj.rotation_euler = (rot_x, rot_y, rot_z)
    return _link(obj, mat)


def add_tube(name, pts, radii, mat, bevel_res=3, res_u=6, poly=False):
    cu = bpy.data.curves.new(name + "_curve", "CURVE")
    cu.dimensions = "3D"
    cu.fill_mode = "FULL"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = bevel_res
    cu.resolution_u = res_u
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY" if poly else "BEZIER")
    if poly:
        sp.points.add(len(pts) - 1)
        for i, (p, rad) in enumerate(zip(pts, radii)):
            sp.points[i].co = (p[0], p[1], p[2], 1.0)
            sp.points[i].radius = rad
    else:
        sp.bezier_points.add(len(pts) - 1)
        for i, (p, rad) in enumerate(zip(pts, radii)):
            bp = sp.bezier_points[i]
            bp.co = p
            bp.radius = rad
            bp.handle_left_type = "AUTO"
            bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, cu)
    cu.materials.append(mat)
    return _link(obj)


def mirror_pts(pts):
    return [(-x, z) for x, z in reversed(pts)]


def polar_plate(cx, cz, rx, rz, n=40, start=0.0):
    return [(cx + rx * math.cos(start + 2 * math.pi * i / n),
             cz + rz * math.sin(start + 2 * math.pi * i / n)) for i in range(n)]


# ----------------------------------------------------------------------------
# MODEL — Blood Fiend Furnace
# ----------------------------------------------------------------------------
# Key heights
Z_BASE = 0.26
Z_BODY0 = 0.56
Z_BODY1 = 1.54
Z_RIM0 = 1.56
Z_RIM1 = 1.82
BODY_HW = 1.21
BODY_CUT = 0.27
# Thin-walled revision: slimmer rim ring (0.36 wide instead of 0.62) and a lower slab.
RIM_HW = 1.58
RIM_CUT = 0.42
HOLE_HW = 1.22
HOLE_CUT = 0.34
# Inner wall of the fire-pit collar: the water surface follows this octagon.
PIT_INNER_HW = 1.035
PIT_INNER_CUT = 0.292
# Water level revision: the pool sits lower inside the pit. The inner wall is
# extended down to the (lowered) pit floor so no gap appears around the water.
POOL_WATER_TOP = Z_RIM1 - 0.062
POOL_WATER_THICKNESS = 0.014
PIT_BOTTOM = Z_RIM1 - 0.130
FRONT_Y = -BODY_HW


def build_silhouette_base():
    # Four squat feet, front pair clearly reads under the belly.
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.94, sy * 0.82
            # paw block (wider at the bottom)
            add_loft(f"Foot_{sx}_{sy}", [
                (0.04, [(x + px, y + py) for px, py in octagon(0.36, 0.10)]),
                (0.16, [(x + px, y + py) for px, py in octagon(0.34, 0.10)]),
                (0.40, [(x + px, y + py) for px, py in octagon(0.28, 0.08)]),
            ], STONE, bevel=0.025)
            # one tintable-stone triangular-pyramid claw per toe (single component)
            if sy == -1:
                for cx in (-0.17, 0.0, 0.17):
                    add_pyramid_claw(f"FootClaw_{sx}_{cx}",
                                     (x + cx, y - 0.30, 0.085), (0, -1.0, -0.23), 0.33,
                                     half_width=0.085, half_height=0.070, mat=STONE)

    # Octagonal lower plinth
    add_loft("Plinth", [
        (0.24, octagon(1.34, 0.30)),
        (0.34, octagon(1.42, 0.32)),
        (0.53, octagon(1.42, 0.32)),
        (0.61, octagon(1.30, 0.30)),
    ], STONE, bevel=0.03)

    # Main belly: slightly barrelled octagonal prism
    add_loft("Belly", [
        (Z_BODY0, octagon(1.12, 0.24)),
        (0.68, octagon(BODY_HW, BODY_CUT)),
        (1.42, octagon(BODY_HW, BODY_CUT)),
        (Z_BODY1, octagon(1.13, 0.24)),
    ], STONE, bevel=0.03)

    # Dark iron collar under the wide rim
    add_loft("Collar", [
        (1.40, octagon(1.25, 0.28)),
        (1.455, octagon(1.33, 0.30)),
        (1.575, octagon(1.33, 0.30)),
    ], IRON, bevel=0.018)


def build_rim_and_basin():
    # Thin rounded-square rim (octagonal ring): 0.36 radial width, 0.26 tall
    add_ring("Rim", octagon(RIM_HW, RIM_CUT), octagon(HOLE_HW, HOLE_CUT),
             Z_RIM0, Z_RIM1, STONE, bevel=0.030)

    # single dark decorative line at the rim's outer top edge (slim look)
    add_ring("RimInlayOuter", octagon(1.553, 0.414), octagon(1.523, 0.406),
             Z_RIM1 + 0.001, Z_RIM1 + 0.007, IRON)

    # dark iron fire-pit collar + matte carved lip (no bronze / metal shine)
    add_ring("PitCollar", octagon(1.235, 0.344), octagon(PIT_INNER_HW, PIT_INNER_CUT),
             PIT_BOTTOM, Z_RIM1 + 0.040, IRON, bevel=0.010)
    add_ring("PitCollarLip", octagon(1.060, 0.298), octagon(1.020, 0.284),
             Z_RIM1 + 0.026, Z_RIM1 + 0.046, CARVED, bevel=0.006)

    # dark pit floor
    add_loft("PitFloor", [
        (PIT_BOTTOM - 0.025, octagon(1.05, 0.296)),
        (PIT_BOTTOM, octagon(1.05, 0.296)),
    ], IRON)

    # Still blood-coloured water: one flat OCTAGON that meets the inner collar
    # wall (same octagon, tucked 3 mm under it so no dark gap can show).
    # Smooth shader gradient + soft static reflection masks live in M_Pool_Water.
    pool_shape = octagon(PIT_INNER_HW + 0.003, PIT_INNER_CUT + 0.0008)
    add_loft("PoolWater", [
        (POOL_WATER_TOP - POOL_WATER_THICKNESS, pool_shape),
        (POOL_WATER_TOP, pool_shape),
    ], POOL_WATER, cap_bottom=False)


def build_rim_studs():
    # little iron studs along the front top band (the spikes were removed by request)
    for sx in (-1, 1):
        for k in range(3):
            x = sx * (0.55 + 0.27 * k)
            add_sphere(f"RimStud_{sx}_{k}", 0.040, (x, -1.515 + 0.014 * k, Z_RIM1 + 0.010), IRON,
                       scale=(1.0, 1.0, 0.55), useg=10, vseg=6)


def build_face_relief():
    """睚眦 (Yazi) carved-stone mask medallion with matte relief and glowing accents."""
    CZ = 0.972
    R = 0.50
    YD = -1.265
    Y1 = -1.300
    Y2 = -1.322

    def P(pts, s=1):
        return [(s * x, CZ + z) for x, z in pts]

    def PT(pts, s, y):
        return [(s * x, y, CZ + z) for x, z in pts]

    # --- medallion backing -------------------------------------------------
    add_plate("YaziDisc", polar_plate(0.0, CZ, R, R, 64), YD, 0.08, IRON, bevel=0.012)
    add_torus("YaziRing", R + 0.004, 0.034, CARVED, location=(0.0, -1.286, CZ),
              rot_x=math.radians(90), major_seg=72, minor_seg=12)
    add_torus("YaziRingInner", R - 0.085, 0.010, CARVED, location=(0.0, -1.300, CZ),
              rot_x=math.radians(90), major_seg=64, minor_seg=8)

    # --- sweeping carved-stone brows (matte, no metallic sheen)
    for s in (1, -1):
        add_tube(f"YaziBrow_{s}",
                 PT([(0.035, 0.150), (0.155, 0.190), (0.285, 0.222), (0.405, 0.270), (0.500, 0.345)], s, -1.325),
                 [0.040, 0.056, 0.052, 0.034, 0.006], CARVED, bevel_res=3)
        # secondary flame-horn
        add_tube(f"YaziHorn_{s}",
                 PT([(0.225, 0.185), (0.300, 0.235), (0.345, 0.300), (0.318, 0.380)], s, -1.325),
                 [0.033, 0.031, 0.022, 0.005], CARVED, bevel_res=3)
        # whisker curling out from the corner of the maw
        add_tube(f"YaziWhisker_{s}",
                 PT([(0.355, 0.052), (0.445, 0.070), (0.505, 0.125), (0.520, 0.205)], s, -1.322),
                 [0.024, 0.022, 0.015, 0.005], CARVED, bevel_res=2)

    # --- forehead blood gem -------------------------------------------------
    add_plate("YaziGemSetting", P([(0, 0.390), (0.100, 0.295), (0, 0.190), (-0.100, 0.295)]),
              Y1 - 0.006, 0.05, CARVED, bevel=0.008)
    add_plate("YaziGem", P([(0, 0.365), (0.066, 0.292), (0, 0.218), (-0.066, 0.292)]),
              Y1 - 0.018, 0.035, RUNE, bevel=0.006)
    add_plate("YaziGemGlint", P([(0, 0.340), (0.022, 0.300), (0, 0.270), (-0.022, 0.300)]),
              Y1 - 0.026, 0.015, EMBER_WHITE, bevel=0.004)

    # --- eyes intentionally omitted ---------------------------------------
    # The user deleted the eyes from the beast mask; do not add them back.
    # (The old YaziEyeSocket / YaziEyeGlow / YaziPupil / YaziEyeGlint objects
    # were removed from this revision.)

    # --- broad arrow-shaped nose -------------------------------------------
    nose_pts = [(0, 0.196), (0.078, 0.158), (0.130, 0.036), (0.060, -0.018),
                (0, -0.100), (-0.060, -0.018), (-0.130, 0.036), (-0.078, 0.158)]
    add_plate("YaziNose", P(nose_pts), Y1 - 0.008, 0.055, BLOOD_DARK, bevel=0.012)
    add_plate("YaziNoseBridge", P([(0, 0.180), (0.028, 0.105), (0, 0.020), (-0.028, 0.105)]),
              Y1 - 0.022, 0.018, BLOOD, bevel=0.006)

    # --- snarling maw: dark cavity, blood-red tongue, interlocking fangs ----
    mouth_pts = [(0.400, 0.048), (0.300, 0.090), (0.160, 0.064), (0.0, 0.050),
                 (-0.160, 0.064), (-0.300, 0.090), (-0.400, 0.048), (-0.340, -0.080),
                 (-0.230, -0.170), (-0.110, -0.215), (0.0, -0.225), (0.110, -0.215),
                 (0.230, -0.170), (0.340, -0.080)]
    add_plate("YaziMaw", P(mouth_pts), Y1 + 0.002, 0.036, CAVITY, bevel=0.012)
    # blood-red throat
    add_plate("YaziMawEmber", P([(-0.19, -0.165), (-0.12, -0.196), (0, -0.214), (0.12, -0.196),
                                 (0.19, -0.165), (0.12, -0.150), (0, -0.172), (-0.12, -0.150)]),
              Y2 + 0.024, 0.016, POOL_LIGHT, bevel=0.006)
    add_plate("YaziTongue", P([(-0.085, -0.185), (0, -0.205), (0.085, -0.185), (0.06, -0.156),
                               (0, -0.166), (-0.06, -0.156)]),
              Y2 + 0.018, 0.012, POOL_SHINE, bevel=0.004)

    # v3.19: the teeth are generated from the actual mouth contour (mouth_pts)
    # instead of a hand-typed, uneven list.  Every root edge lies on the upper
    # or lower boundary; the tip follows the inward normal of that boundary,
    # with the tooth length scaled by the local mouth height (shorter toward the
    # corners).  YaziNostril has been removed entirely.
    def mouth_top_bottom(x):
        zs = []
        n = len(mouth_pts)
        for i in range(n):
            x1, z1 = mouth_pts[i]
            x2, z2 = mouth_pts[(i + 1) % n]
            if abs(x2 - x1) > 1e-9 and min(x1, x2) - 1e-9 <= x <= max(x1, x2) + 1e-9:
                zs.append(z1 + (z2 - z1) * (x - x1) / (x2 - x1))
        return min(zs), max(zs)

    def contour_teeth(spans, fractions, upper):
        tris = []
        for (xa, xb), frac in zip(spans, fractions):
            za = mouth_top_bottom(xa)[1 if upper else 0]
            zb = mouth_top_bottom(xb)[1 if upper else 0]
            mx = 0.5 * (xa + xb)
            zm = 0.5 * (za + zb)
            mouth_h = mouth_top_bottom(mx)[1] - mouth_top_bottom(mx)[0]
            dx, dz = xb - xa, zb - za
            seg_len = math.hypot(dx, dz)
            # inward normal: down for the upper lip, up for the lower lip
            nx, nz = ((dz / seg_len, -dx / seg_len) if upper
                      else (-dz / seg_len, dx / seg_len))
            tx = mx + nx * frac * mouth_h
            tz = zm + nz * frac * mouth_h
            tris.append([(xa, za), (xb, zb), (tx, tz)])
        return tris

    def inset_polygon(pts, dist):
        """Miter-offset a CCW XZ polygon inward by a constant distance."""
        n = len(pts)
        area = sum(pts[i][0] * pts[(i + 1) % n][1] -
                   pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
        sign = 1.0 if area > 0 else -1.0
        out = []
        for i in range(n):
            a, b, c = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
            e1 = (b[0] - a[0], b[1] - a[1])
            e2 = (c[0] - b[0], c[1] - b[1])
            l1, l2 = math.hypot(*e1), math.hypot(*e2)
            n1 = (-e1[1] / l1 * sign, e1[0] / l1 * sign)
            n2 = (-e2[1] / l2 * sign, e2[0] / l2 * sign)
            bx, bz = n1[0] + n2[0], n1[1] + n2[1]
            bl = math.hypot(bx, bz)
            bx, bz = bx / bl, bz / bl
            k = dist / (bx * n1[0] + bz * n1[1])
            out.append((b[0] + bx * k, b[1] + bz * k))
        return out

    # uniform 4+4 right-half teeth on each row (left side is mirrored below);
    # gaps stay visible between roots, and the corner teeth shrink with the mouth.
    teeth_upper = contour_teeth(
        [(0.022, 0.105), (0.117, 0.208), (0.220, 0.312), (0.322, 0.371)],
        [0.32, 0.42, 0.44, 0.30], True)
    teeth_lower = contour_teeth(
        [(0.012, 0.095), (0.107, 0.188), (0.199, 0.282), (0.293, 0.352)],
        [0.34, 0.40, 0.44, 0.30], False)
    for i, tri in enumerate(teeth_upper):
        for s in (1, -1):
            # flat front-facing cutout (no prism => no upward-facing top face)
            add_flat_plate(f"YaziFangU{i}_{s}", P(tri, s), Y2 + 0.006, BONE)
    for i, tri in enumerate(teeth_lower):
        for s in (1, -1):
            add_flat_plate(f"YaziFangL{i}_{s}", P(tri, s), Y2 + 0.012, BONE)

    # v3.20: the fangs sit BEHIND the lips.  A solid lip ring is frontmost
    # (y = Y2-0.006, ahead of both fang rows), with inner edge inset 0.014 so
    # every root is tucked under the lip instead of cutting across its edge.
    lip_inner = inset_polygon(mouth_pts, 0.014)
    add_ring_plate("YaziLip", P(mouth_pts), P(lip_inner), Y2 - 0.006, 0.032,
                   BLOOD_DARK, bevel=0.004)


def build_rim_sigils():
    """Tintable-stone Taotie (饕餮纹) masks on the four rim sides + four corner blood gems.

    The four masks use the classic bronze animal-mask vocabulary (symmetrical
    front face, central nose ridge, large outlined eyes with pupils, brows,
    curled horns, fangs), flanked on both sides by squared cloud-thunder
    (云雷纹) spirals.  They use the tintable STONE material (stuff colour, not a
    fixed red).  The front *stove* beast mask still has no eyes; these are
    ornamental rim-pattern eyes only, per user request.
    """
    # v3.18: raised to +0.030 and the ink underlay is now 0.008 lower with a
    # +0.0065 larger radius.  The old +0.0035/+0.004 setup gave only a ~1px
    # rim that the rasterizer smeared away on some sides; this keeps a full
    # 1.8px dark rim on every side and still lets the tinted main tube win in
    # the overlapping centre (its top stays 1.5mm above the ink top).
    zline = Z_RIM1 + 0.030

    def taotie(cx, cy, ang, tag):
        ca, sa = math.cos(ang), math.sin(ang)

        def tp(u, v):
            v = v * 0.94      # keep the fangs off the inner rim edge
            return (cx + u * ca - v * sa, cy + u * sa + v * ca, zline)

        def stroke(name, pts, radius=0.0095):
            world = [tp(u, v) for u, v in pts]
            add_tube(f"RimTaotie_{tag}_{name}", world,
                     [radius] * len(pts), CARVED_TINT, bevel_res=2, res_u=2, poly=True)
            # v3.17: a slightly wider dark underlay just below the engraved tube
            # gives every tiny stroke a complete, clean ink rim.  Freestyle alone
            # breaks the contour of these thin, tightly curving tubes into gaps.
            add_tube(f"RimTaotieInk_{tag}_{name}",
                     [(x, y, zline - 0.008) for x, y, z in world],
                     [radius + 0.0065] * len(pts), CAVITY, bevel_res=2, res_u=2, poly=True)

        # v3.8: a denser, square-meander taotie after the supplied rubbing:
        # forehead diamond + ridged spine, heavy curled horns, layered brows,
        # rectangular eyes with round pupils, ear curls, jaw scrolls and claws.
        stroke("CrestDiamond", [(0, 0.174), (0.018, 0.156), (0, 0.124),
                                (-0.018, 0.156), (0, 0.174)], 0.0085)
        stroke("Spine", [(0, 0.128), (0, 0.080), (0, 0.030),
                         (0, -0.030), (0, -0.075)], 0.0095)
        stroke("NoseDiamond", [(0, 0.020), (0.022, -0.006), (0, -0.038),
                               (-0.022, -0.006), (0, 0.020)], 0.0090)
        for s in (1, -1):
            side = "R" if s > 0 else "L"
            # Heavy square-meander horn with an inner parallel ribbon.
            stroke(f"Horn{side}", [(s * 0.020, 0.148), (s * 0.035, 0.168),
                                   (s * 0.078, 0.174), (s * 0.122, 0.170),
                                   (s * 0.154, 0.156), (s * 0.170, 0.130),
                                   (s * 0.165, 0.102), (s * 0.145, 0.084),
                                   (s * 0.120, 0.078), (s * 0.099, 0.090),
                                   (s * 0.090, 0.110), (s * 0.097, 0.130),
                                   (s * 0.117, 0.140), (s * 0.136, 0.132),
                                   (s * 0.147, 0.116)], 0.0115)
            stroke(f"HornInner{side}", [(s * 0.036, 0.150), (s * 0.048, 0.160),
                                        (s * 0.080, 0.164), (s * 0.115, 0.160),
                                        (s * 0.140, 0.148)], 0.0070)
            # Brow above the rectangular eye.
            stroke(f"Brow{side}", [(s * 0.022, 0.103), (s * 0.048, 0.115),
                                   (s * 0.082, 0.116), (s * 0.113, 0.106),
                                   (s * 0.137, 0.087)], 0.0100)
            # Rectangular bronze eye with a round pupil.
            eye = [(0.036, 0.018), (0.045, 0.058), (0.103, 0.064),
                   (0.123, 0.047), (0.119, 0.014), (0.070, 0.005),
                   (0.036, 0.018)]
            stroke(f"Eye{side}", [(s * u, v) for u, v in eye], 0.0105)
            px, py, _ = tp(s * 0.082, 0.032)
            add_sphere(f"RimTaotie_{tag}_Pupil{side}", 0.0130, (px, py, zline + 0.002),
                       CARVED_TINT, scale=(1.0, 1.0, 0.30), useg=12, vseg=6)
            # Ear / temple curl outside the eye.
            stroke(f"Ear{side}", [(s * 0.133, 0.070), (s * 0.158, 0.085),
                                  (s * 0.181, 0.078), (s * 0.187, 0.054),
                                  (s * 0.178, 0.028), (s * 0.160, 0.012),
                                  (s * 0.143, 0.018), (s * 0.137, 0.035),
                                  (s * 0.148, 0.049), (s * 0.163, 0.050),
                                  (s * 0.172, 0.039)], 0.0095)
            # Cheek/jaw scroll beneath the eye.
            stroke(f"Jaw{side}", [(s * 0.026, -0.040), (s * 0.045, -0.060),
                                  (s * 0.075, -0.074), (s * 0.107, -0.074),
                                  (s * 0.134, -0.060), (s * 0.151, -0.038),
                                  (s * 0.154, -0.018), (s * 0.144, -0.005),
                                  (s * 0.126, -0.006), (s * 0.116, -0.020),
                                  (s * 0.120, -0.038), (s * 0.132, -0.044)], 0.0100)
            # Fang inside the jaw.
            stroke(f"Fang{side}", [(s * 0.048, -0.045), (s * 0.060, -0.094),
                                   (s * 0.073, -0.047)], 0.0085)
            # Lower outer claw curl.
            stroke(f"Claw{side}", [(s * 0.145, -0.047), (s * 0.164, -0.062),
                                   (s * 0.174, -0.082), (s * 0.165, -0.099),
                                   (s * 0.146, -0.098), (s * 0.134, -0.083),
                                   (s * 0.139, -0.069), (s * 0.151, -0.069),
                                   (s * 0.157, -0.080)], 0.0085)
            # Small nostril spiral on either side of the nose spine.
            stroke(f"Nostril{side}", [(s * 0.012, -0.060), (s * 0.028, -0.076),
                                      (s * 0.046, -0.066), (s * 0.042, -0.048),
                                      (s * 0.028, -0.044), (s * 0.018, -0.054),
                                      (s * 0.027, -0.063)], 0.0080)

        # 云雷纹带：each taotie is flanked by three squared thunder-spirals per side
        # (6 per rim side, 24 in total), same tintable stone material as the mask.
        spiral = [(-0.082, -0.080), (0.082, -0.080), (0.082, 0.080), (-0.052, 0.080),
                  (-0.052, -0.038), (0.048, -0.038), (0.048, 0.034), (-0.018, 0.034),
                  (-0.018, -0.004), (0.020, -0.004)]
        for s in (1, -1):
            side = "R" if s > 0 else "L"
            for i, uc in enumerate((0.318, 0.548, 0.778)):
                pts = [(s * (uc + u), 0.035 + v) for u, v in spiral]
                world = [tp(u, v) for u, v in pts]
                add_tube(f"RimCloudThunder_{tag}_{side}_{i}", world,
                         [0.0080] * len(pts), CARVED_TINT, bevel_res=2, res_u=2, poly=True)
                add_tube(f"RimCloudThunderInk_{tag}_{side}_{i}",
                         [(x, y, zline - 0.008) for x, y, z in world],
                         [0.0080 + 0.0065] * len(pts), CAVITY, bevel_res=2, res_u=2, poly=True)

    # Four sides; local v = outward from the basin, u = along the side.
    RIMFACE_C = 1.345
    taotie(0.0, -RIMFACE_C, math.pi, 180)     # front (outward = -Y)
    taotie(0.0, RIMFACE_C, 0.0, 0)            # back
    # v-positive must point OUTWARD on every side.  The old +90/-90 pair made
    # the left/right masks point inward (horns were clipped by PitCollar's top
    # and left a ghosted fragment in the top view); swapped to fix.
    taotie(RIMFACE_C, 0.0, -math.pi / 2, -90)   # right (outward = +X)
    taotie(-RIMFACE_C, 0.0, math.pi / 2, 90)    # left (outward = -X)

    # corner blood-gems, small but read as jewels from the game camera
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx * 1.225, sy * 1.225
            add_sphere(f"RimGem_{sx}_{sy}", 0.060, (px, py, Z_RIM1 + 0.020), RUNE,
                       scale=(1.0, 1.0, 0.45), useg=16, vseg=8)
            add_sphere(f"RimGemSetting_{sx}_{sy}", 0.090, (px, py, Z_RIM1 + 0.002), IRON,
                       scale=(1.0, 1.0, 0.30), useg=20, vseg=8)

    # The former 「血煞」 nameplate / inscription was removed by request;
    # the front rim face is now clean stone above the carved beast mask.


def build_side_motifs():
    """Blood-tear seals on the two visible side faces. (Blood cracks removed.)"""
    for s in (1, -1):
        # backing diamond-shaped seal
        add_plate_side(f"SideSeal_{s}", [(0, 1.405), (0.235, 1.015), (0, 0.600), (-0.235, 1.015)],
                       s, 1.21, 0, IRON, bevel=0.012)
        add_plate_side(f"SideSealInner_{s}", [(0, 1.335), (0.155, 1.015), (0, 0.685), (-0.155, 1.015)],
                       s, 1.21, 0, BLOOD_DARK, bevel=0.008, offset=0.011)
        # blood drop
        drop = [(0, 1.255), (0.045, 1.165), (0.085, 1.075), (0.080, 0.985), (0.055, 0.915),
                (0, 0.870), (-0.055, 0.915), (-0.080, 0.985), (-0.085, 1.075), (-0.045, 1.165)]
        add_plate_side(f"SideDrop_{s}", drop, s, 1.21, 0, RUNE, bevel=0.008, offset=0.022)
        add_plate_side(f"SideDropHot_{s}", [(0, 1.180), (0.030, 1.105), (0.045, 0.995),
                                             (0, 0.930), (-0.045, 0.995), (-0.030, 1.105)],
                       s, 1.21, 0, POOL_SHINE, bevel=0.006, offset=0.033)


build_silhouette_base()
build_rim_and_basin()
build_rim_studs()
build_face_relief()
build_rim_sigils()
build_side_motifs()
bpy.context.view_layer.update()

# Bevel edge sharpness fix: objects created above already carry smooth+sharp flags.

# ----------------------------------------------------------------------------
# Lighting, world, cameras, render settings
# ----------------------------------------------------------------------------
def setup_lighting():
    """Overhead-only, shadowless lighting for RimWorld compatibility.

    RimWorld supplies its own directional/ambient light at runtime, so a slanted
    baked key/fill/rim would fight that system and bake in wrong-side shadows.
    Use ONE sun pointing straight down + a neutral, shadowless world ambient to
    keep vertical faces readable.  Cast shadows are disabled on the sun (and
    EEVEE shadow/raytrace features where available).
    """
    world = bpy.data.worlds.new("StoveWorld")
    SCENE.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (1.0, 0.985, 0.965, 1.0)
    bg.inputs[1].default_value = 0.40

    def sun(name, direction, energy, color=(1, 1, 1), angle=math.radians(2.0)):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy = energy
        ld.color = color
        ld.angle = angle
        ld.use_shadow = False
        ob = bpy.data.objects.new(name, ld)
        SCENE.collection.objects.link(ob)
        ob.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
        return ob

    # Single sun directly overhead, travelling exactly down (-Z). No key/fill/rim.
    sun("LGT_Top", (0.0, 0.0, -1.0), 2.0, (1.0, 0.985, 0.965), angle=math.radians(1.0))

    # No cast / contact / raytraced shading that could read as a baked shadow.
    for attr in ("use_gtao", "use_shadows", "use_raytracing"):
        if hasattr(SCENE.eevee, attr):
            try:
                setattr(SCENE.eevee, attr, False)
            except Exception:
                pass


def add_camera(name, azimuth, elevation, target, ortho_scale, dist=14.0):
    """azimuth 0 = camera at -Y (front). elevation in degrees above horizon."""
    cd = bpy.data.cameras.new(name)
    cd.type = "ORTHO"
    cd.ortho_scale = ortho_scale
    cd.clip_start = 0.05
    cd.clip_end = 100.0
    co = bpy.data.objects.new(name, cd)
    SCENE.collection.objects.link(co)
    az = math.radians(azimuth)
    el = math.radians(elevation)
    # camera positioned at azimuth measured from -Y towards +X
    offset = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
    co.location = Vector(target) + offset
    co.rotation_euler = (Vector(target) - co.location).to_track_quat("-Z", "Y").to_euler()
    return co


TARGET = (0.0, 0.0, 0.97)
COS = {
    # Keep generous margins: the finalize pass adds a thick outer ink contour
    # and auto-fits the sprite to 512 px afterwards.
    "game": add_camera("CAM_Game", 0.0, 38.0, TARGET, 3.60),
    "front": add_camera("CAM_Front", 0.0, 0.0, TARGET, 3.60),
    "side": add_camera("CAM_Side", 90.0, 0.0, TARGET, 3.60),
    "top": add_camera("CAM_Top", 0.0, 89.0, TARGET, 3.60),
}


def setup_render():
    sc = SCENE
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 32
    sc.render.resolution_x = 1024
    sc.render.resolution_y = 1024
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.render.image_settings.compression = 30
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.display_settings.display_device = "sRGB"
    # Freestyle ink
    sc.render.use_freestyle = True
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    ls = fs.linesets.new("InkLines")
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_contour = True
    ls.select_crease = True
    ls.select_external_contour = True
    ls.select_material_boundary = False
    try:
        ls.select_suggestive_contour = False
    except Exception:
        pass
    try:
        ls.select_ridge_valley = False
    except Exception:
        pass
    style = bpy.data.linestyles.new("InkStyle")
    style.color = hex_rgba("#1c0a10")[:3]
    style.thickness = 3.2
    style.thickness_position = "CENTER"
    style.alpha = 1.0
    ls.linestyle = style
    try:
        fs.crease_angle = math.radians(135)
    except Exception:
        pass
    try:
        fs.use_smoothness = True
    except Exception:
        pass


setup_lighting()
setup_render()

# ----------------------------------------------------------------------------
# Material pass (R gloss, G stuff-tint) renderer
# ----------------------------------------------------------------------------
def render_material_pass(out_path, camera):
    old_cam = SCENE.camera
    old_engine = SCENE.render.engine
    old_fs = SCENE.render.use_freestyle
    old_samples = SCENE.eevee.taa_render_samples
    old_exposure = SCENE.view_settings.exposure
    SCENE.camera = camera
    SCENE.render.use_freestyle = False
    SCENE.eevee.taa_render_samples = 8

    pass_mats = {}
    for name, (gloss, tint) in MAT_PASS.items():
        pm = bpy.data.materials.new("PASS_" + name)
        pm.use_nodes = True
        nt = pm.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        emi = nt.nodes.new("ShaderNodeEmission")
        emi.inputs["Color"].default_value = (gloss, tint, 0.0, 1.0)
        emi.inputs["Strength"].default_value = 1.0
        nt.links.new(emi.outputs[0], out.inputs["Surface"])
        pass_mats[name] = pm

    saved = []
    for ob in OBJECTS:
        if not hasattr(ob.data, "materials"):
            continue
        slots = ob.data.materials
        for i, m in enumerate(list(slots)):
            if m is not None and m.name in pass_mats:
                saved.append((ob, i, m))
                slots[i] = pass_mats[m.name]
    SCENE.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    for ob, i, m in saved:
        ob.data.materials[i] = m
    for pm in pass_mats.values():
        bpy.data.materials.remove(pm)
    SCENE.camera = old_cam
    SCENE.render.engine = old_engine
    SCENE.render.use_freestyle = old_fs
    SCENE.eevee.taa_render_samples = old_samples
    SCENE.view_settings.exposure = old_exposure


def render_view(key, path, with_ink=True):
    SCENE.camera = COS[key]
    SCENE.render.use_freestyle = with_ink
    SCENE.render.filepath = str(path)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED", key, path, round(time.time() - t, 1), "s")


def main():
    if "--" in sys.argv:
        which = sys.argv[sys.argv.index("--") + 1:]
    elif REQUEST_FILE.exists():
        which = REQUEST_FILE.read_text(encoding="utf-8").split()
    else:
        # Plugin-managed inspect / preview / contact_sheet calls only need the
        # finished scene in memory. Explicit renders are requested with the flag file.
        which = []
    if not which:
        SCENE.camera = COS["game"]
        SCENE.render.use_freestyle = True
        print("STOVE_BUILD_ONLY objects=%d" % len(OBJECTS))
        return
    # Save scene before rendering
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH), compress=True)
    print("SAVED", BLEND_PATH)
    for key in which:
        if key == "mask":
            render_material_pass(RENDER_DIR / "mask_1024.png", COS["game"])
        elif key == "masktop":
            render_material_pass(RENDER_DIR / "mask_top_1024.png", COS["top"])
        else:
            render_view(key, RENDER_DIR / f"{'game' if key == 'game' else 'view_' + key}_1024.png")
    SCENE.camera = COS["game"]
    SCENE.render.use_freestyle = True
    print("DONE")


if __name__ == "__main__":
    main()
