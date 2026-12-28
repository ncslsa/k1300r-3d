import bpy
import bmesh
import math
import os
import sys
import json
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, "/home/antigravity/k1300r-3d/blender")

TEX_DIR  = "/home/antigravity/k1300r-3d/textures"
DATA_DIR = "/home/antigravity/k1300r-3d/data"
OUT_DIR  = "/home/antigravity/k1300r-3d/output"
RND_DIR  = "/home/antigravity/k1300r-3d/renders"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RND_DIR, exist_ok=True)

# Load verified 11-digit BMW K1300R RealOEM part catalog
with open(os.path.join(DATA_DIR, "k1300r_realoem_parts.json"), "r", encoding="utf-8") as f:
    REALOEM = json.load(f)
OEM_PARTS = REALOEM.get("parts", {})

# Clean scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0
root_col = scene.collection

# ---------------------------------------------------------------------------
# PBR MATERIALS (Extended V2 Palette including Copper Stator, Clutch Friction, Ignition Coils)
# ---------------------------------------------------------------------------
def load_img(name, colorspace='sRGB'):
    path = os.path.join(TEX_DIR, name)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img

def make_pbr_mat(name, base_color=(0.5,0.5,0.5,1), metallic=0.0, roughness=0.4,
                 coat=0.0, coat_rough=0.05, transmission=0.0, ior=1.50,
                 emission=None, emission_strength=0.0, alpha=1.0,
                 color_tex=None, normal_tex=None, rough_tex=None, uv_scale=(1,1)):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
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
        mat.blend_method = 'BLEND'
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
    "side_fairing":     make_pbr_mat("Mat_SideFairing_K1300R", (0.08, 0.085, 0.09, 1), metallic=0.12, roughness=0.46,
                                     color_tex="side_fairing_k1300r.png", uv_scale=(1.0, 1.0)),
    "matte_dark_grey":  make_pbr_mat("Mat_MatteDarkGrey", (0.045, 0.048, 0.052, 1), metallic=0.15, roughness=0.52),
    "frame_silver":     make_pbr_mat("Mat_Frame_Silver", (0.30, 0.32, 0.35, 1), metallic=0.86, roughness=0.28),
    "alu_bright":       make_pbr_mat("Mat_Alu_Bright", (0.68, 0.70, 0.73, 1), metallic=0.94, roughness=0.20),
    "engine_black":     make_pbr_mat("Mat_Engine_Black", (0.018, 0.020, 0.023, 1), metallic=0.38, roughness=0.38),
    "engine_steel":     make_pbr_mat("Mat_Engine_InternalSteel", (0.64, 0.67, 0.70, 1), metallic=0.95, roughness=0.18),
    "engine_bronze":    make_pbr_mat("Mat_Engine_Bronze", (0.66, 0.45, 0.20, 1), metallic=0.90, roughness=0.24),
    "engine_copper":    make_pbr_mat("Mat_Engine_CopperStator", (0.76, 0.32, 0.12, 1), metallic=0.94, roughness=0.26),
    "clutch_friction":  make_pbr_mat("Mat_Clutch_Friction", (0.20, 0.12, 0.07, 1), metallic=0.25, roughness=0.68),
    "ignition_red":     make_pbr_mat("Mat_Ignition_RedBoot", (0.68, 0.06, 0.05, 1), metallic=0.05, roughness=0.42),
    "ceramic_white":    make_pbr_mat("Mat_Spark_Ceramic", (0.88, 0.88, 0.86, 1), metallic=0.0, roughness=0.18, coat=0.6),
    "wheel_dark":       make_pbr_mat("Mat_Wheel_DarkGrey", (0.08, 0.085, 0.095, 1), metallic=0.78, roughness=0.26, coat=0.4),
    "tire_rubber":      make_pbr_mat("Mat_Tire_Rubber", (0.015, 0.016, 0.018, 1), metallic=0.0, roughness=0.84,
                                     color_tex="tire_tread_color.png", uv_scale=(2.0, 6.0)),
    "seat_leather":     make_pbr_mat("Mat_Seat_Leather", (0.018, 0.020, 0.023, 1), metallic=0.0, roughness=0.54),
    "rubber_grip":      make_pbr_mat("Mat_Rubber_Grip", (0.014, 0.015, 0.016, 1), metallic=0.0, roughness=0.76),
    "exhaust_tbr":      make_pbr_mat("Mat_Exhaust_TwoBrothers", (0.58, 0.55, 0.50, 1), metallic=0.92, roughness=0.24,
                                     color_tex="twobrothers_exhaust.png", uv_scale=(1.0, 1.0)),
    "exhaust_pipe":     make_pbr_mat("Mat_Exhaust_Header", (0.44, 0.34, 0.25, 1), metallic=0.92, roughness=0.28),
    "exhaust_bore":     make_pbr_mat("Mat_Exhaust_Bore", (0.008, 0.008, 0.009, 1), metallic=0.2, roughness=0.85),
    "brake_rotor":      make_pbr_mat("Mat_Brake_Rotor", (0.64, 0.66, 0.68, 1), metallic=0.94, roughness=0.20,
                                     color_tex="brake_rotor_color.png", uv_scale=(1.0, 1.0)),
    "caliper_dark":     make_pbr_mat("Mat_Caliper_Dark", (0.07, 0.075, 0.085, 1), metallic=0.82, roughness=0.28),
    "oil_guard":        make_pbr_mat("Mat_OilCooler_Guard", (0.72, 0.74, 0.76, 1), metallic=0.88, roughness=0.24,
                                     color_tex="oil_cooler_guard.png", uv_scale=(1.0, 1.0)),
    "windscreen":       make_pbr_mat("Mat_Windscreen_Smoked", (0.02, 0.025, 0.03, 1), metallic=0.08, roughness=0.05,
                                     coat=1.0, coat_rough=0.02, transmission=0.62, ior=1.50, alpha=0.58),
    "headlight_on":     make_pbr_mat("Mat_Headlight_Glow", (1.0, 0.96, 0.86, 1), metallic=0.0, roughness=0.08,
                                     emission=(1.0, 0.94, 0.78), emission_strength=4.2),
    "taillight_red":    make_pbr_mat("Mat_TailLight_Red", (0.75, 0.02, 0.02, 1), metallic=0.0, roughness=0.08,
                                     emission=(0.95, 0.05, 0.04), emission_strength=4.0),
    "orange_reflector": make_pbr_mat("Mat_Orange_Reflector", (0.90, 0.28, 0.01, 1), metallic=0.1, roughness=0.14, coat=1.0),
    "plate_k1300r":     make_pbr_mat("Mat_Plate_K1300R", (0.70, 0.06, 0.06, 1), metallic=0.18, roughness=0.28, coat=0.5,
                                     color_tex="plate_k1300r.png", uv_scale=(1.0, 1.0)),
    "wunderlich":       make_pbr_mat("Mat_Wunderlich_Slider", (0.05, 0.05, 0.06, 1), metallic=0.35, roughness=0.35,
                                     color_tex="wunderlich_slider.png", uv_scale=(1.0, 1.0)),
    "pannier_shell":    make_pbr_mat("Mat_Pannier_SilverShell", (0.34, 0.36, 0.38, 1), metallic=0.45, roughness=0.36, coat=0.3),
    "pannier_black":    make_pbr_mat("Mat_Pannier_BlackRib", (0.020, 0.022, 0.025, 1), metallic=0.08, roughness=0.56),
    "spring_white":     make_pbr_mat("Mat_Spring_White", (0.82, 0.84, 0.86, 1), metallic=0.08, roughness=0.25, coat=0.7),
    "rad_core":         make_pbr_mat("Mat_Radiator_Core", (0.025, 0.028, 0.032, 1), metallic=0.70, roughness=0.50),
}

# ---------------------------------------------------------------------------
# SHARED BMESH HELPERS (Matching CONTRACT.md)
# ---------------------------------------------------------------------------
PARTS_META = {}

def finalize_mesh(name, bm, mat_key, group_id, label_zh, oem_code, desc, explode_vec,
                  engine_explode_vec=None, smooth=True, bevel_w=0.0, subsurf_levels=0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_w > 0 and len(bm.edges) > 0:
        try:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect='EDGES', clamp_overlap=True)
        except Exception:
            pass
    uv_layer = bm.loops.layers.uv.verify()
    has_uv = any(l[uv_layer].uv.length > 1e-5 for f in bm.faces for l in f.loops)
    if not has_uv:
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for l in f.loops:
                co = l.vert.co
                if ax >= ay and ax >= az: l[uv_layer].uv = (co.y * 2.5, co.z * 2.5)
                elif ay >= ax and ay >= az: l[uv_layer].uv = (co.x * 2.5, co.z * 2.5)
                else: l[uv_layer].uv = (co.x * 2.5, co.y * 2.5)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh); bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.use_auto_smooth = True
        mesh.auto_smooth_angle = math.radians(40)

    obj = bpy.data.objects.new(name, mesh)
    root_col.objects.link(obj)
    obj.data.materials.append(MAT.get(mat_key, MAT["matte_dark_grey"]))

    if subsurf_levels > 0:
        mod = obj.modifiers.new("Subsurf", 'SUBSURF')
        mod.levels = subsurf_levels
        mod.render_levels = subsurf_levels

    # Enrich with verified 11-digit BMW RealOEM metadata!
    oem_info = OEM_PARTS.get(name, {})
    obj["bmw_oem_number"] = oem_info.get("oem_number", oem_code)
    obj["bmw_oem_group"]  = oem_info.get("oem_group", "")
    obj["bmw_label_zh"]   = oem_info.get("label", label_zh)

    PARTS_META[name] = {
        "name": name,
        "group": group_id,
        "mat": mat_key,
        "label": oem_info.get("label", label_zh),
        "oem": oem_info.get("oem_number", oem_code),
        "desc": oem_info.get("desc", desc),
        "explode": list(explode_vec),
        "engine_explode": list(engine_explode_vec) if engine_explode_vec else list(explode_vec),
    }
    return obj

def bm_box(bm, center, size, rot=(0,0,0)):
    m = Matrix.Translation(center) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)

def bm_cyl(bm, p1, p2, r1, r2=None, segs=24, cap=True):
    if r2 is None: r2 = r1
    v1, v2 = Vector(p1), Vector(p2)
    dv = v2 - v1
    if dv.length < 1e-6: return
    mid = (v1 + v2) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(dv.normalized())
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=dv.length, matrix=Matrix.Translation(mid) @ q.to_matrix().to_4x4())

def bm_sphere(bm, center, scale, segs=24, rings=14, rot=(0,0,0)):
    m = Matrix.Translation(center) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=m)

def bm_torus(bm, center, major_r, minor_r, maj_seg=44, min_seg=16, axis='Y', profile_aspect=1.0):
    cx, cy, cz = center
    uv_layer = bm.loops.layers.uv.verify()
    rings = []
    for i in range(maj_seg):
        th = 2*math.pi*i/maj_seg; ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(min_seg):
            ph = 2*math.pi*j/min_seg; cp, sp = math.cos(ph), math.sin(ph)
            rr, ww = major_r + minor_r*cp, minor_r*profile_aspect*sp
            if axis == 'Y': ring.append(bm.verts.new((cx+rr*ct, cy+ww, cz+rr*st)))
            elif axis == 'X': ring.append(bm.verts.new((cx+ww, cy+rr*ct, cz+rr*st)))
            else: ring.append(bm.verts.new((cx+rr*ct, cy+rr*st, cz+ww)))
        rings.append(ring)
    for i in range(maj_seg):
        r0, r1 = rings[i], rings[(i+1)%maj_seg]
        u0, u1 = i/maj_seg, (i+1)/maj_seg
        for j in range(min_seg):
            jn = (j+1)%min_seg; v0, v1 = j/min_seg, (j+1)/min_seg
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.loops[0][uv_layer].uv=(v0,u0); f.loops[1][uv_layer].uv=(v0,u1)
            f.loops[2][uv_layer].uv=(v1,u1); f.loops[3][uv_layer].uv=(v1,u0)

def bm_loft(bm, sections, closed_loop=True, cap_ends=True):
    rings = [[bm.verts.new(p) for p in sec] for sec in sections]
    n_sec, n_pts = len(rings), len(rings[0])
    uv_layer = bm.loops.layers.uv.verify()
    for i in range(n_sec - 1):
        r0, r1 = rings[i], rings[i+1]
        u0, u1 = i/max(1,n_sec-1), (i+1)/max(1,n_sec-1)
        for j in (range(n_pts) if closed_loop else range(n_pts-1)):
            jn = (j+1)%n_pts; v0, v1 = j/max(1,n_pts), (j+1)/max(1,n_pts)
            try:
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                f.loops[0][uv_layer].uv=(u0,v0); f.loops[1][uv_layer].uv=(u1,v0)
                f.loops[2][uv_layer].uv=(u1,v1); f.loops[3][uv_layer].uv=(u0,v1)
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
        if idx == 0: t = (Vector(pts[1]) - p).normalized()
        elif idx == len(pts)-1: t = (p - Vector(pts[-2])).normalized()
        else: t = (Vector(pts[idx+1]) - Vector(pts[idx-1])).normalized()
        up = Vector((0,0,1)) if abs(t.z) < 0.9 else Vector((1,0,0))
        side = t.cross(up).normalized(); ortho = side.cross(t).normalized()
        r = radii[idx] if isinstance(radii, (list, tuple)) else radii
        sections.append([p + (side*math.cos(2*math.pi*s/segs) + ortho*math.sin(2*math.pi*s/segs))*r for s in range(segs)])
    bm_loft(bm, sections, closed_loop=True, cap_ends=cap)

def bm_helix(bm, p1, p2, coil_r, wire_r, turns=7, steps_per_turn=12):
    v1, v2 = Vector(p1), Vector(p2)
    axis = v2 - v1; L, t = axis.length, axis.normalized()
    up = Vector((0,1,0)) if abs(t.y) < 0.9 else Vector((1,0,0))
    u = t.cross(up).normalized(); v = t.cross(u).normalized()
    tot = int(turns * steps_per_turn)
    pts = [v1 + t*(i/tot*L) + (u*math.cos(i/tot*turns*2*math.pi) + v*math.sin(i/tot*turns*2*math.pi))*coil_r for i in range(tot+1)]
    bm_tube(bm, pts, wire_r, segs=8, cap=True)

def bm_planar_panel(bm, p_bl, p_br, p_tr, p_tl, thickness=0.005):
    uv_layer = bm.loops.layers.uv.verify()
    v0, v1, v2, v3 = Vector(p_bl), Vector(p_br), Vector(p_tr), Vector(p_tl)
    n = (v1 - v0).cross(v3 - v0).normalized()
    off = -n * thickness
    fv = [bm.verts.new(v0), bm.verts.new(v1), bm.verts.new(v2), bm.verts.new(v3)]
    bv = [bm.verts.new(v0+off), bm.verts.new(v1+off), bm.verts.new(v2+off), bm.verts.new(v3+off)]
    ff = bm.faces.new(fv)
    ff.loops[0][uv_layer].uv=(0,0); ff.loops[1][uv_layer].uv=(1,0); ff.loops[2][uv_layer].uv=(1,1); ff.loops[3][uv_layer].uv=(0,1)
    bf = bm.faces.new(list(reversed(bv)))
    for l in bf.loops: l[uv_layer].uv=(0.02,0.02)
    for i in range(4):
        inext = (i+1)%4
        sf = bm.faces.new((fv[i], bv[i], bv[inext], fv[inext]))
        for l in sf.loops: l[uv_layer].uv=(0.02,0.02)

def bm_textured_disc(bm, center, radius, thickness, normal_axis='+Y', segs=40):
    uv_layer = bm.loops.layers.uv.verify()
    cx, cy, cz = center; sign = 1.0 if normal_axis.startswith('+') else -1.0; ax = normal_axis[-1]; ht = thickness*0.5
    fr, br = [], []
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

H = {
    "finalize": finalize_mesh, "box": bm_box, "cyl": bm_cyl, "sphere": bm_sphere,
    "torus": bm_torus, "loft": bm_loft, "tube": bm_tube, "helix": bm_helix,
    "panel": bm_planar_panel, "disc": bm_textured_disc,
}

# ---------------------------------------------------------------------------
# INTEGRATE ALL 3 SPECIALIST MODULES!
# ---------------------------------------------------------------------------
from mod_exterior import build_exterior
from mod_engine import build_engine
from mod_frame_exhaust import build_frame_exhaust

build_exterior(H)
build_engine(H)
build_frame_exhaust(H)

print(f"[V2 INTEGRATION] Built {len(PARTS_META)} modular parts with BMW K1300R RealOEM metadata!")

# Export V2 .blend & .glb
blend_path = os.path.join(OUT_DIR, "bmw_k1300r_v2_exploded.blend")
glb_path   = os.path.join(OUT_DIR, "bmw_k1300r_v2_exploded.glb")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
bpy.ops.export_scene.gltf(
    filepath=glb_path,
    export_format='GLB',
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT',
    export_apply=True,
    export_extras=True,
    export_image_format='AUTO',
    export_yup=True,
)
print(f"[EXPORT V2] Saved {blend_path} & {glb_path} ({os.path.getsize(glb_path)/1024/1024:.2f} MB)")

# ---------------------------------------------------------------------------
# V2 CYCLES VERIFICATION RENDERS (5 HIGH-CONTRAST STUDIO VIEWS)
# ---------------------------------------------------------------------------
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 32
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 5
scene.render.resolution_x = 1024
scene.render.resolution_y = 640
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
scene.view_settings.exposure = -0.30

world = bpy.data.worlds.new("ShowroomV2")
scene.world = world
world.use_nodes = True
wt = world.node_tree; wt.nodes.clear()
w_out = wt.nodes.new("ShaderNodeOutputWorld")
w_bg = wt.nodes.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.04, 0.048, 0.062, 1.0)
w_bg.inputs["Strength"].default_value = 0.58
wt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

bm_fl = bmesh.new()
bmesh.ops.create_grid(bm_fl, x_segments=1, y_segments=1, size=8.0, matrix=Matrix.Translation((0, 0, -0.002)))
fl_mesh = bpy.data.meshes.new("StudioFloor"); bm_fl.to_mesh(fl_mesh); bm_fl.free()
fl_obj = bpy.data.objects.new("StudioFloor", fl_mesh); root_col.objects.link(fl_obj)
fl_obj.data.materials.append(make_pbr_mat("Mat_StudioFloor", (0.022, 0.025, 0.030, 1), metallic=0.05, roughness=0.22, coat=0.5))

def add_area_light(name, loc, target, energy, sx, sy, color=(1,1,1)):
    ld = bpy.data.lights.new(name, type='AREA')
    ld.energy, ld.shape, ld.size, ld.size_y, ld.color = energy, 'RECTANGLE', sx, sy, color
    lo = bpy.data.objects.new(name, ld); root_col.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

add_area_light("OverheadSoftbox", (0.2, -0.6, 2.7), (0.0, 0.0, 0.55), 340, 3.2, 0.9, (1.0, 0.98, 0.95))
add_area_light("RimCool",         (-2.1, 1.9, 1.6), (0.0, 0.0, 0.55), 250, 2.2, 0.9, (0.78, 0.88, 1.0))
add_area_light("FrontKey",        (2.3, -1.6, 1.1), (0.2, 0.0, 0.52), 190, 1.5, 0.8, (1.0, 0.96, 0.92))
add_area_light("LeftFill",        (-0.8, 2.3, 1.1), (0.0, 0.0, 0.52), 160, 2.0, 0.8, (0.90, 0.94, 1.0))

cam_data = bpy.data.cameras.new("StudioCam")
cam_obj = bpy.data.objects.new("StudioCam", cam_data); root_col.objects.link(cam_obj)
scene.camera = cam_obj

def aim_cam(loc, target, lens=52):
    cam_data.lens = lens; cam_obj.location = loc
    cam_obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

def set_state(panniers=False, explode=0.0, engine_only=False):
    for name, meta in PARTS_META.items():
        obj = bpy.data.objects.get(name)
        if not obj: continue
        is_p = (meta["group"] == "pannier")
        is_e = (meta["group"] == "engine")
        vis = is_e if engine_only else ((not is_p) or panniers)
        vec = meta["engine_explode"] if engine_only else meta["explode"]
        obj.hide_render = not vis; obj.hide_viewport = not vis
        obj.location = Vector(vec) * explode
    fl_obj.hide_render = engine_only

set_state(panniers=False, explode=0.0)
aim_cam((2.25, -2.15, 1.04), (0.02, 0.0, 0.54), lens=54)
scene.render.filepath = os.path.join(RND_DIR, "v2_01_naked_34.png")
bpy.ops.render.render(write_still=True)

set_state(panniers=True, explode=0.0)
aim_cam((-2.15, -2.05, 1.06), (-0.12, 0.0, 0.58), lens=50)
scene.render.filepath = os.path.join(RND_DIR, "v2_02_touring_panniers.png")
bpy.ops.render.render(write_still=True)

set_state(panniers=False, explode=0.0)
aim_cam((-2.25, +1.85, 1.00), (-0.18, 0.0, 0.56), lens=52)
scene.render.filepath = os.path.join(RND_DIR, "v2_03_left_rear_plate.png")
bpy.ops.render.render(write_still=True)

set_state(panniers=True, explode=0.82)
aim_cam((2.80, -3.00, 1.50), (0.0, 0.0, 0.58), lens=43)
scene.render.filepath = os.path.join(RND_DIR, "v2_04_exploded_full.png")
bpy.ops.render.render(write_still=True)

set_state(panniers=False, explode=0.92, engine_only=True)
aim_cam((1.85, -1.95, 1.08), (0.10, 0.0, 0.48), lens=42)
scene.render.filepath = os.path.join(RND_DIR, "v2_05_exploded_engine_20parts.png")
bpy.ops.render.render(write_still=True)

print("V2 INTEGRATED GLB & ALL 5 STUDIO RENDERS COMPLETE!")
