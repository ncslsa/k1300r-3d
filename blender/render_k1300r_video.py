import bpy
import bmesh
import math
import os
import sys
import json
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, "/home/antigravity/k1300r-3d/blender")

TEX_DIR   = "/home/antigravity/k1300r-3d/textures"
DATA_DIR  = "/home/antigravity/k1300r-3d/data"
FRAME_DIR = "/home/antigravity/k1300r-3d/renders/video_frames"
os.makedirs(FRAME_DIR, exist_ok=True)

# Clean scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0
root_col = scene.collection

def load_img(name, colorspace='sRGB'):
    img = bpy.data.images.load(os.path.join(TEX_DIR, name), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img

def make_pbr_mat(name, base_color=(0.5,0.5,0.5,1), metallic=0.0, roughness=0.4,
                 coat=0.0, coat_rough=0.05, transmission=0.0, ior=1.50,
                 emission=None, emission_strength=0.0, alpha=1.0,
                 color_tex=None, normal_tex=None, rough_tex=None, uv_scale=(1,1)):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if color_tex or normal_tex or rough_tex:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        if color_tex:
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = load_img(color_tex, 'sRGB')
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if rough_tex:
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = load_img(rough_tex, 'Non-Color')
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Roughness"])
        if normal_tex:
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = load_img(normal_tex, 'Non-Color')
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 0.78
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
            nt.links.new(tex.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

MAT = {
    "paint_green":      make_pbr_mat("Mat_Paint_GreyGreen", (0.048, 0.074, 0.060, 1), metallic=0.72, roughness=0.16, coat=1.0, coat_rough=0.04),
    "carbon":           make_pbr_mat("Mat_Carbon_Twill", (0.03, 0.03, 0.035, 1), metallic=0.15, roughness=0.18, coat=1.0, coat_rough=0.05,
                                     color_tex="carbon_twill_color.png", normal_tex="carbon_twill_normal.png", rough_tex="carbon_twill_rough.png", uv_scale=(3.5, 3.5)),
    "side_fairing":     make_pbr_mat("Mat_SideFairing_K1300R", (0.08, 0.085, 0.09, 1), metallic=0.12, roughness=0.46, color_tex="side_fairing_k1300r.png"),
    "matte_dark_grey":  make_pbr_mat("Mat_MatteDarkGrey", (0.045, 0.048, 0.052, 1), metallic=0.15, roughness=0.52),
    "frame_silver":     make_pbr_mat("Mat_Frame_Silver", (0.30, 0.32, 0.35, 1), metallic=0.86, roughness=0.28),
    "alu_bright":       make_pbr_mat("Mat_Alu_Bright", (0.68, 0.70, 0.73, 1), metallic=0.94, roughness=0.20),
    "engine_black":     make_pbr_mat("Mat_Engine_Black", (0.018, 0.020, 0.023, 1), metallic=0.38, roughness=0.38),
    "engine_steel":     make_pbr_mat("Mat_Engine_InternalSteel", (0.64, 0.67, 0.70, 1), metallic=0.95, roughness=0.18),
    "engine_bronze":    make_pbr_mat("Mat_Engine_Bronze", (0.66, 0.45, 0.20, 1), metallic=0.90, roughness=0.24),
    "engine_copper":    make_pbr_mat("Mat_Engine_CopperStator", (0.78, 0.34, 0.12, 1), metallic=0.94, roughness=0.24),
    "clutch_friction":  make_pbr_mat("Mat_Clutch_Friction", (0.24, 0.14, 0.08, 1), metallic=0.25, roughness=0.65),
    "ignition_red":     make_pbr_mat("Mat_Ignition_RedBoot", (0.72, 0.07, 0.06, 1), metallic=0.06, roughness=0.40),
    "ceramic_white":    make_pbr_mat("Mat_Spark_Ceramic", (0.88, 0.88, 0.86, 1), metallic=0.0, roughness=0.18, coat=0.6),
    "wheel_dark":       make_pbr_mat("Mat_Wheel_DarkGrey", (0.08, 0.085, 0.095, 1), metallic=0.78, roughness=0.26, coat=0.4),
    "tire_rubber":      make_pbr_mat("Mat_Tire_Rubber", (0.016, 0.017, 0.019, 1), metallic=0.0, roughness=0.84, color_tex="tire_tread_color.png", uv_scale=(2.0, 6.0)),
    "seat_leather":     make_pbr_mat("Mat_Seat_Leather", (0.018, 0.020, 0.023, 1), metallic=0.0, roughness=0.54),
    "rubber_grip":      make_pbr_mat("Mat_Rubber_Grip", (0.014, 0.015, 0.016, 1), metallic=0.0, roughness=0.76),
    "exhaust_tbr":      make_pbr_mat("Mat_Exhaust_TwoBrothers", (0.58, 0.55, 0.50, 1), metallic=0.92, roughness=0.24, color_tex="twobrothers_exhaust.png"),
    "exhaust_pipe":     make_pbr_mat("Mat_Exhaust_Header", (0.44, 0.34, 0.25, 1), metallic=0.92, roughness=0.28),
    "exhaust_bore":     make_pbr_mat("Mat_Exhaust_Bore", (0.008, 0.008, 0.009, 1), metallic=0.2, roughness=0.85),
    "brake_rotor":      make_pbr_mat("Mat_Brake_Rotor", (0.64, 0.66, 0.68, 1), metallic=0.94, roughness=0.20, color_tex="brake_rotor_color.png"),
    "caliper_dark":     make_pbr_mat("Mat_Caliper_Dark", (0.07, 0.075, 0.085, 1), metallic=0.82, roughness=0.28),
    "oil_guard":        make_pbr_mat("Mat_OilCooler_Guard", (0.72, 0.74, 0.76, 1), metallic=0.88, roughness=0.24, color_tex="oil_cooler_guard.png"),
    "windscreen":       make_pbr_mat("Mat_Windscreen_Smoked", (0.025, 0.03, 0.038, 1), metallic=0.08, roughness=0.08, coat=1.0, coat_rough=0.04, alpha=0.58),
    "headlight_on":     make_pbr_mat("Mat_Headlight_Glow", (1.0, 0.96, 0.86, 1), metallic=0.0, roughness=0.08, emission=(1.0, 0.94, 0.78), emission_strength=4.5),
    "taillight_red":    make_pbr_mat("Mat_TailLight_Red", (0.78, 0.03, 0.03, 1), metallic=0.0, roughness=0.08, emission=(0.95, 0.06, 0.05), emission_strength=4.2),
    "orange_reflector": make_pbr_mat("Mat_Orange_Reflector", (0.90, 0.28, 0.01, 1), metallic=0.1, roughness=0.14, coat=1.0),
    "plate_k1300r":     make_pbr_mat("Mat_Plate_K1300R", (0.72, 0.06, 0.06, 1), metallic=0.18, roughness=0.28, coat=0.5, color_tex="plate_k1300r.png"),
    "wunderlich":       make_pbr_mat("Mat_Wunderlich_Slider", (0.05, 0.05, 0.06, 1), metallic=0.35, roughness=0.35, color_tex="wunderlich_slider.png"),
    "pannier_shell":    make_pbr_mat("Mat_Pannier_SilverShell", (0.36, 0.38, 0.41, 1), metallic=0.45, roughness=0.36, coat=0.3),
    "pannier_black":    make_pbr_mat("Mat_Pannier_BlackRib", (0.020, 0.022, 0.025, 1), metallic=0.08, roughness=0.56),
    "spring_white":     make_pbr_mat("Mat_Spring_White", (0.82, 0.84, 0.86, 1), metallic=0.08, roughness=0.25, coat=0.7),
    "rad_core":         make_pbr_mat("Mat_Radiator_Core", (0.025, 0.028, 0.032, 1), metallic=0.70, roughness=0.50),
}

PARTS_META = {}

def finalize_mesh(name, bm, mat_key, group_id, label_zh, oem_code, desc, explode_vec,
                  engine_explode_vec=None, smooth=True, bevel_w=0.0, subsurf_levels=0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_w > 0 and len(bm.edges) > 0:
        try: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect='EDGES', clamp_overlap=True)
        except Exception: pass
    uv_layer = bm.loops.layers.uv.verify()
    has_uv = any(l[uv_layer].uv.length > 1e-5 for f in bm.faces for l in f.loops)
    if not has_uv:
        for f in bm.faces:
            n = f.normal; ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for l in f.loops:
                co = l.vert.co
                if ax >= ay and ax >= az: l[uv_layer].uv = (co.y * 2.5, co.z * 2.5)
                elif ay >= ax and ay >= az: l[uv_layer].uv = (co.x * 2.5, co.z * 2.5)
                else: l[uv_layer].uv = (co.x * 2.5, co.y * 2.5)
    mesh = bpy.data.meshes.new(name + "_Mesh"); bm.to_mesh(mesh); bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.use_auto_smooth = True; mesh.auto_smooth_angle = math.radians(40)
    obj = bpy.data.objects.new(name, mesh); root_col.objects.link(obj)
    obj.data.materials.append(MAT.get(mat_key, MAT["matte_dark_grey"]))
    if subsurf_levels > 0:
        mod = obj.modifiers.new("Subsurf", 'SUBSURF')
        mod.levels = subsurf_levels; mod.render_levels = subsurf_levels
    PARTS_META[name] = {"obj": obj, "group": group_id, "explode": Vector(explode_vec)}
    return obj

def bm_box(bm, center, size, rot=(0,0,0)):
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(center) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1.0)))
def bm_cyl(bm, p1, p2, r1, r2=None, segs=24, cap=True):
    if r2 is None: r2 = r1
    v1, v2 = Vector(p1), Vector(p2); dv = v2 - v1
    if dv.length < 1e-6: return
    q = Vector((0,0,1)).rotation_difference(dv.normalized())
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=dv.length, matrix=Matrix.Translation((v1+v2)*0.5) @ q.to_matrix().to_4x4())
def bm_sphere(bm, center, scale, segs=24, rings=14, rot=(0,0,0)):
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=Matrix.Translation(center) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1.0)))
def bm_torus(bm, center, major_r, minor_r, maj_seg=44, min_seg=16, axis='Y', profile_aspect=1.0):
    cx, cy, cz = center; uv_layer = bm.loops.layers.uv.verify(); rings = []
    for i in range(maj_seg):
        th = 2*math.pi*i/maj_seg; ct, st = math.cos(th), math.sin(th); ring = []
        for j in range(min_seg):
            ph = 2*math.pi*j/min_seg; cp, sp = math.cos(ph), math.sin(ph)
            rr, ww = major_r + minor_r*cp, minor_r*profile_aspect*sp
            if axis == 'Y': ring.append(bm.verts.new((cx+rr*ct, cy+ww, cz+rr*st)))
            elif axis == 'X': ring.append(bm.verts.new((cx+ww, cy+rr*ct, cz+rr*st)))
            else: ring.append(bm.verts.new((cx+rr*ct, cy+rr*st, cz+ww)))
        rings.append(ring)
    for i in range(maj_seg):
        r0, r1 = rings[i], rings[(i+1)%maj_seg]; u0, u1 = i/maj_seg, (i+1)/maj_seg
        for j in range(min_seg):
            jn = (j+1)%min_seg; v0, v1 = j/min_seg, (j+1)/min_seg
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.loops[0][uv_layer].uv=(v0,u0); f.loops[1][uv_layer].uv=(v0,u1); f.loops[2][uv_layer].uv=(v1,u1); f.loops[3][uv_layer].uv=(v1,u0)
def bm_loft(bm, sections, closed_loop=True, cap_ends=True):
    rings = [[bm.verts.new(p) for p in sec] for sec in sections]; n_sec, n_pts = len(rings), len(rings[0])
    uv_layer = bm.loops.layers.uv.verify()
    for i in range(n_sec - 1):
        r0, r1 = rings[i], rings[i+1]; u0, u1 = i/max(1,n_sec-1), (i+1)/max(1,n_sec-1)
        for j in (range(n_pts) if closed_loop else range(n_pts-1)):
            jn = (j+1)%n_pts; v0, v1 = j/max(1,n_pts), (j+1)/max(1,n_pts)
            try:
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                f.loops[0][uv_layer].uv=(u0,v0); f.loops[1][uv_layer].uv=(u1,v0); f.loops[2][uv_layer].uv=(u1,v1); f.loops[3][uv_layer].uv=(u0,v1)
            except ValueError: pass
    if cap_ends and closed_loop:
        try: bm.faces.new(list(reversed(rings[0])))
        except ValueError: pass
        try: bm.faces.new(rings[-1])
        except ValueError: pass
def bm_tube(bm, pts, radii, segs=16, cap=True):
    sections = []
    for idx, p in enumerate(pts):
        p = Vector(p)
        t = (Vector(pts[1]) - p).normalized() if idx == 0 else ((p - Vector(pts[-2])).normalized() if idx == len(pts)-1 else (Vector(pts[idx+1]) - Vector(pts[idx-1])).normalized())
        up = Vector((0,0,1)) if abs(t.z) < 0.9 else Vector((1,0,0))
        side = t.cross(up).normalized(); ortho = side.cross(t).normalized()
        r = radii[idx] if isinstance(radii, (list, tuple)) else radii
        sections.append([p + (side*math.cos(2*math.pi*s/segs) + ortho*math.sin(2*math.pi*s/segs))*r for s in range(segs)])
    bm_loft(bm, sections, closed_loop=True, cap_ends=cap)
def bm_helix(bm, p1, p2, coil_r, wire_r, turns=7, steps_per_turn=12):
    v1, v2 = Vector(p1), Vector(p2); axis = v2 - v1; L, t = axis.length, axis.normalized()
    up = Vector((0,1,0)) if abs(t.y) < 0.9 else Vector((1,0,0))
    u = t.cross(up).normalized(); v = t.cross(u).normalized(); tot = int(turns * steps_per_turn)
    bm_tube(bm, [v1 + t*(i/tot*L) + (u*math.cos(i/tot*turns*2*math.pi) + v*math.sin(i/tot*turns*2*math.pi))*coil_r for i in range(tot+1)], wire_r, segs=8, cap=True)
def bm_planar_panel(bm, p_bl, p_br, p_tr, p_tl, thickness=0.005):
    uv_layer = bm.loops.layers.uv.verify()
    v0, v1, v2, v3 = Vector(p_bl), Vector(p_br), Vector(p_tr), Vector(p_tl)
    off = -(v1 - v0).cross(v3 - v0).normalized() * thickness
    fv = [bm.verts.new(v0), bm.verts.new(v1), bm.verts.new(v2), bm.verts.new(v3)]
    bv = [bm.verts.new(v0+off), bm.verts.new(v1+off), bm.verts.new(v2+off), bm.verts.new(v3+off)]
    ff = bm.faces.new(fv)
    ff.loops[0][uv_layer].uv=(0,0); ff.loops[1][uv_layer].uv=(1,0); ff.loops[2][uv_layer].uv=(1,1); ff.loops[3][uv_layer].uv=(0,1)
    bf = bm.faces.new(list(reversed(bv)))
    for l in bf.loops: l[uv_layer].uv=(0.02,0.02)
    for i in range(4):
        inext = (i+1)%4; sf = bm.faces.new((fv[i], bv[i], bv[inext], fv[inext]))
        for l in sf.loops: l[uv_layer].uv=(0.02,0.02)
def bm_textured_disc(bm, center, radius, thickness, normal_axis='+Y', segs=40):
    uv_layer = bm.loops.layers.uv.verify(); cx, cy, cz = center
    sign = 1.0 if normal_axis.startswith('+') else -1.0; ax = normal_axis[-1]; ht = thickness*0.5; fr, br = [], []
    for i in range(segs):
        a = 2*math.pi*i/segs; ca, sa = math.cos(a), math.sin(a)
        if ax=='Y': fr.append(bm.verts.new((cx+radius*ca, cy+sign*ht, cz+radius*sa))); br.append(bm.verts.new((cx+radius*ca, cy-sign*ht, cz+radius*sa)))
        elif ax=='X': fr.append(bm.verts.new((cx+sign*ht, cy+radius*ca, cz+radius*sa))); br.append(bm.verts.new((cx-sign*ht, cy+radius*ca, cz+radius*sa)))
        else: fr.append(bm.verts.new((cx+radius*ca, cy+radius*sa, cz+sign*ht))); br.append(bm.verts.new((cx+radius*ca, cy+radius*sa, cz-sign*ht)))
    cf = bm.verts.new((cx+(sign*ht if ax=='X' else 0), cy+(sign*ht if ax=='Y' else 0), cz+(sign*ht if ax=='Z' else 0)))
    cb = bm.verts.new((cx-(sign*ht if ax=='X' else 0), cy-(sign*ht if ax=='Y' else 0), cz-(sign*ht if ax=='Z' else 0)))
    for i in range(segs):
        inext=(i+1)%segs; a0,a1=2*math.pi*i/segs, 2*math.pi*inext/segs
        u0,v0=0.5+0.49*math.cos(a0),0.5+0.49*math.sin(a0); u1,v1=0.5+0.49*math.cos(a1),0.5+0.49*math.sin(a1)
        f1=bm.faces.new((cf,fr[i],fr[inext])); f1.loops[0][uv_layer].uv=(0.5,0.5); f1.loops[1][uv_layer].uv=(u0,v0); f1.loops[2][uv_layer].uv=(u1,v1)
        f2=bm.faces.new((cb,br[inext],br[i])); f2.loops[0][uv_layer].uv=(0.5,0.5); f2.loops[1][uv_layer].uv=(u1,v1); f2.loops[2][uv_layer].uv=(u0,v0)
        fs=bm.faces.new((fr[i],br[i],br[inext],fr[inext]))
        for l in fs.loops: l[uv_layer].uv=(0.5,0.99)

H = {"finalize": finalize_mesh, "box": bm_box, "cyl": bm_cyl, "sphere": bm_sphere,
     "torus": bm_torus, "loft": bm_loft, "tube": bm_tube, "helix": bm_helix,
     "panel": bm_planar_panel, "disc": bm_textured_disc}

from mod_exterior import build_exterior
from mod_engine import build_engine
from mod_frame_exhaust import build_frame_exhaust
build_exterior(H); build_engine(H); build_frame_exhaust(H)

# Showroom world + subtle reflective floor + 4 automotive softboxes
world = bpy.data.worlds.new("ShowroomVideo")
scene.world = world; world.use_nodes = True
wt = world.node_tree; wt.nodes.clear()
w_out = wt.nodes.new("ShaderNodeOutputWorld")
w_bg = wt.nodes.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.045, 0.055, 0.072, 1.0)
w_bg.inputs["Strength"].default_value = 0.72
wt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

bm_fl = bmesh.new()
bmesh.ops.create_grid(bm_fl, x_segments=1, y_segments=1, size=9.0, matrix=Matrix.Translation((0, 0, -0.002)))
fl_mesh = bpy.data.meshes.new("Floor"); bm_fl.to_mesh(fl_mesh); bm_fl.free()
fl_obj = bpy.data.objects.new("Floor", fl_mesh); root_col.objects.link(fl_obj)
fl_obj.data.materials.append(make_pbr_mat("Mat_Floor", (0.024, 0.028, 0.036, 1), metallic=0.08, roughness=0.26, coat=0.45))

def add_area_light(name, loc, target, energy, sx, sy, color=(1,1,1)):
    ld = bpy.data.lights.new(name, type='AREA')
    ld.energy, ld.shape, ld.size, ld.size_y, ld.color = energy, 'RECTANGLE', sx, sy, color
    lo = bpy.data.objects.new(name, ld); root_col.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

add_area_light("OverheadSoftbox", (0.2, -0.5, 2.9), (0.0, 0.0, 0.55), 380, 3.6, 1.2, (1.0, 0.98, 0.95))
add_area_light("RimCool",         (-2.2, 2.0, 1.7),  (0.0, 0.0, 0.55), 290, 2.6, 1.1, (0.78, 0.88, 1.0))
add_area_light("FrontKey",        (2.4, -1.7, 1.2),  (0.15, 0.0, 0.52), 240, 1.8, 0.9, (1.0, 0.96, 0.92))
add_area_light("LeftFill",        (-1.0, 2.4, 1.2),  (0.0, 0.0, 0.52), 220, 2.2, 0.9, (0.90, 0.94, 1.0))

# Fast Cycles CPU settings (clean & crisp for mobile MP4 after ffmpeg denoise!)
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 8
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.05
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 1
scene.cycles.glossy_bounces = 2
scene.cycles.transmission_bounces = 1
scene.render.resolution_x = 854
scene.render.resolution_y = 480
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
scene.view_settings.exposure = -0.15

cam_data = bpy.data.cameras.new("TurntableCam")
cam_obj = bpy.data.objects.new("TurntableCam", cam_data)
root_col.objects.link(cam_obj)
scene.camera = cam_obj

def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)

TOTAL_FRAMES = 150  # 10.0 seconds @ 15 fps (encoded smoothly at 30 fps)
start_angle = math.radians(-42.0)  # hero front-right 3/4

# Resume from existing frames (do not delete completed frames)
for idx in range(TOTAL_FRAMES):
    out_png = os.path.join(FRAME_DIR, f"frame_{idx:03d}.png")
    if os.path.exists(out_png) and os.path.getsize(out_png) > 10000:
        continue
    t = idx / (TOTAL_FRAMES - 1)  # 0.0 -> 1.0 (10 seconds)
    # 360-degree continuous smooth orbit (clockwise around the bike)
    angle = start_angle - t * 2.0 * math.pi

    # Explode curve:
    # 0.00 - 0.14: assembled hero intro (0%)
    # 0.14 - 0.44: smooth explode out (0% -> 92%)
    # 0.44 - 0.58: hold exploded (92%)
    # 0.58 - 0.86: smooth re-assemble back (92% -> 0%)
    # 0.86 - 1.00: assembled hero outro / seamless loop (0%)
    if t < 0.14:
        exp_val = 0.0
    elif t < 0.44:
        exp_val = 0.92 * smoothstep((t - 0.14) / 0.30)
    elif t < 0.58:
        exp_val = 0.92
    elif t < 0.86:
        exp_val = 0.92 * (1.0 - smoothstep((t - 0.58) / 0.28))
    else:
        exp_val = 0.0

    # Dynamic camera pull-back slightly during explosion so every part stays inside frame!
    dist = 3.15 + 1.10 * (exp_val / 0.92)
    height = 1.02 + 0.56 * (exp_val / 0.92)
    target = Vector((0.0, 0.0, 0.56 + 0.04 * (exp_val / 0.92)))
    cam_obj.location = Vector((math.cos(angle) * dist, math.sin(angle) * dist, height))
    cam_data.lens = 42.0 - 4.0 * (exp_val / 0.92)
    cam_obj.rotation_euler = (target - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()

    # Move all 63 modular parts (BMW Sport panniers stay visible and explode out too!)
    for name, info in PARTS_META.items():
        info["obj"].location = info["explode"] * exp_val

    scene.render.filepath = os.path.join(FRAME_DIR, f"frame_{idx:03d}.png")
    bpy.ops.render.render(write_still=True)
    if (idx + 1) % 15 == 0 or idx == 0:
        print(f"[VIDEO] Rendered frame {idx+1}/{TOTAL_FRAMES} (exp={exp_val:.2f})", flush=True)

print("ALL 150 VIDEO FRAMES COMPLETE!")
