import bpy
import bmesh
import math
import os
import json
from mathutils import Vector, Matrix, Euler

TEX_DIR = "/home/antigravity/k1300r-3d/textures"
OUT_DIR = "/home/antigravity/k1300r-3d/output"
RND_DIR = "/home/antigravity/k1300r-3d/renders"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RND_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. CLEAN SCENE
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0
root_col = scene.collection

# ---------------------------------------------------------------------------
# 2. DEEP AUTOMOTIVE PBR MATERIALS (Calibrated for AgX / Showroom Realism)
# ---------------------------------------------------------------------------
def load_img(name, colorspace='sRGB'):
    path = os.path.join(TEX_DIR, name)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img

def make_pbr_mat(name, base_color=(0.5,0.5,0.5,1), metallic=0.0, roughness=0.4,
                 coat=0.0, coat_rough=0.06, transmission=0.0, ior=1.50,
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
            nm.inputs["Strength"].default_value = 0.75
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
            nt.links.new(tex.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

MAT = {
    # Deep metallic grey-green (Silk/Ostra Grey-Green Metallic, rich dark tone under studio light!)
    "paint_green": make_pbr_mat("Mat_Paint_GreyGreen", (0.048, 0.072, 0.058, 1), metallic=0.72, roughness=0.17, coat=1.0, coat_rough=0.04),
    # Glossy 2x2 twill carbon fiber
    "carbon": make_pbr_mat("Mat_Carbon_Twill", (0.03, 0.03, 0.035, 1), metallic=0.15, roughness=0.18, coat=1.0, coat_rough=0.05,
                           color_tex="carbon_twill_color.png", normal_tex="carbon_twill_normal.png", rough_tex="carbon_twill_rough.png", uv_scale=(3.5, 3.5)),
    # Matte dark grey side fairing with BMW roundel + K1300R
    "side_fairing": make_pbr_mat("Mat_SideFairing_K1300R", (0.08, 0.085, 0.09, 1), metallic=0.12, roughness=0.48,
                                 color_tex="side_fairing_k1300r.png", uv_scale=(1.0, 1.0)),
    "matte_dark_grey": make_pbr_mat("Mat_MatteDarkGrey", (0.045, 0.048, 0.052, 1), metallic=0.15, roughness=0.52),
    # Cast aluminum main bridge frame (satin gunmetal silver)
    "frame_silver": make_pbr_mat("Mat_Frame_Silver", (0.30, 0.32, 0.34, 1), metallic=0.86, roughness=0.30),
    # Bright machined aluminum
    "alu_bright": make_pbr_mat("Mat_Alu_Bright", (0.68, 0.70, 0.72, 1), metallic=0.94, roughness=0.20),
    # True deep satin black engine & subframe
    "engine_black": make_pbr_mat("Mat_Engine_Black", (0.018, 0.020, 0.022, 1), metallic=0.38, roughness=0.38),
    # Internal engine machined aluminum/steel & bronze cam lobes
    "engine_steel": make_pbr_mat("Mat_Engine_InternalSteel", (0.62, 0.65, 0.68, 1), metallic=0.95, roughness=0.18),
    "engine_bronze": make_pbr_mat("Mat_Engine_Bronze", (0.64, 0.44, 0.20, 1), metallic=0.90, roughness=0.24),
    # Dark gunmetal grey sport wheels
    "wheel_dark": make_pbr_mat("Mat_Wheel_DarkGrey", (0.08, 0.085, 0.095, 1), metallic=0.78, roughness=0.26, coat=0.4),
    # Deep matte black Pirelli tire rubber
    "tire_rubber": make_pbr_mat("Mat_Tire_Rubber", (0.015, 0.016, 0.018, 1), metallic=0.0, roughness=0.84,
                                color_tex="tire_tread_color.png", uv_scale=(2.0, 6.0)),
    # Deep black leather seat & knee pads
    "seat_leather": make_pbr_mat("Mat_Seat_Leather", (0.018, 0.020, 0.023, 1), metallic=0.0, roughness=0.54),
    "rubber_grip": make_pbr_mat("Mat_Rubber_Grip", (0.014, 0.015, 0.016, 1), metallic=0.0, roughness=0.76),
    # Two Brothers Racing brushed titanium muffler
    "exhaust_tbr": make_pbr_mat("Mat_Exhaust_TwoBrothers", (0.58, 0.55, 0.50, 1), metallic=0.92, roughness=0.24,
                                color_tex="twobrothers_exhaust.png", uv_scale=(1.0, 1.0)),
    "exhaust_pipe": make_pbr_mat("Mat_Exhaust_Header", (0.44, 0.34, 0.25, 1), metallic=0.92, roughness=0.28),
    "exhaust_bore": make_pbr_mat("Mat_Exhaust_Bore", (0.008, 0.008, 0.009, 1), metallic=0.2, roughness=0.85),
    # Cross-drilled brake rotor & dark radial caliper
    "brake_rotor": make_pbr_mat("Mat_Brake_Rotor", (0.64, 0.66, 0.68, 1), metallic=0.94, roughness=0.20,
                                color_tex="brake_rotor_color.png", uv_scale=(1.0, 1.0)),
    "caliper_dark": make_pbr_mat("Mat_Caliper_Dark", (0.07, 0.075, 0.085, 1), metallic=0.82, roughness=0.28),
    # Oil cooler guard
    "oil_guard": make_pbr_mat("Mat_OilCooler_Guard", (0.72, 0.74, 0.76, 1), metallic=0.88, roughness=0.24,
                              color_tex="oil_cooler_guard.png", uv_scale=(1.0, 1.0)),
    # Smoked sport windscreen
    "windscreen": make_pbr_mat("Mat_Windscreen_Smoked", (0.02, 0.025, 0.03, 1), metallic=0.08, roughness=0.05,
                               coat=1.0, coat_rough=0.02, transmission=0.62, ior=1.50, alpha=0.58),
    # Headlight & Taillight emissive
    "headlight_on": make_pbr_mat("Mat_Headlight_Glow", (1.0, 0.96, 0.86, 1), metallic=0.0, roughness=0.08,
                                 emission=(1.0, 0.94, 0.78), emission_strength=4.2),
    "taillight_red": make_pbr_mat("Mat_TailLight_Red", (0.75, 0.02, 0.02, 1), metallic=0.0, roughness=0.08,
                                  emission=(0.95, 0.05, 0.04), emission_strength=4.0),
    "orange_reflector": make_pbr_mat("Mat_Orange_Reflector", (0.90, 0.28, 0.01, 1), metallic=0.1, roughness=0.14, coat=1.0),
    "plate_k1300r": make_pbr_mat("Mat_Plate_K1300R", (0.70, 0.06, 0.06, 1), metallic=0.18, roughness=0.28, coat=0.5,
                                 color_tex="plate_k1300r.png", uv_scale=(1.0, 1.0)),
    "wunderlich": make_pbr_mat("Mat_Wunderlich_Slider", (0.05, 0.05, 0.06, 1), metallic=0.35, roughness=0.35,
                               color_tex="wunderlich_slider.png", uv_scale=(1.0, 1.0)),
    # BMW Sport Pannier silver-grey shell & deep matte black ribs
    "pannier_shell": make_pbr_mat("Mat_Pannier_SilverShell", (0.34, 0.36, 0.38, 1), metallic=0.45, roughness=0.36, coat=0.3),
    "pannier_black": make_pbr_mat("Mat_Pannier_BlackRib", (0.020, 0.022, 0.025, 1), metallic=0.08, roughness=0.56),
    "spring_white": make_pbr_mat("Mat_Spring_White", (0.82, 0.84, 0.86, 1), metallic=0.08, roughness=0.25, coat=0.7),
    "rad_core": make_pbr_mat("Mat_Radiator_Core", (0.025, 0.028, 0.032, 1), metallic=0.70, roughness=0.50),
}

# ---------------------------------------------------------------------------
# 3. GEOMETRY HELPERS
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
                if ax >= ay and ax >= az:
                    l[uv_layer].uv = (co.y * 2.5, co.z * 2.5)
                elif ay >= ax and ay >= az:
                    l[uv_layer].uv = (co.x * 2.5, co.z * 2.5)
                else:
                    l[uv_layer].uv = (co.x * 2.5, co.y * 2.5)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.use_auto_smooth = True
        mesh.auto_smooth_angle = math.radians(40)

    obj = bpy.data.objects.new(name, mesh)
    root_col.objects.link(obj)
    obj.data.materials.append(MAT[mat_key])

    if subsurf_levels > 0:
        mod = obj.modifiers.new("Subsurf", 'SUBSURF')
        mod.levels = subsurf_levels
        mod.render_levels = subsurf_levels

    PARTS_META[name] = {
        "name": name,
        "group": group_id,
        "mat": mat_key,
        "label": label_zh,
        "oem": oem_code,
        "desc": desc,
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
    m = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=dv.length, matrix=m)

def bm_sphere(bm, center, scale, segs=24, rings=14, rot=(0,0,0)):
    m = Matrix.Translation(center) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=m)

def bm_torus(bm, center, major_r, minor_r, maj_seg=48, min_seg=18, axis='Y', profile_aspect=1.0):
    cx, cy, cz = center
    uv_layer = bm.loops.layers.uv.verify()
    rings = []
    for i in range(maj_seg):
        theta = 2.0 * math.pi * i / maj_seg
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(min_seg):
            phi = 2.0 * math.pi * j / min_seg
            cp, sp = math.cos(phi), math.sin(phi)
            rr = major_r + minor_r * cp
            ww = minor_r * profile_aspect * sp
            if axis == 'Y':
                v = bm.verts.new((cx + rr * ct, cy + ww, cz + rr * st))
            elif axis == 'X':
                v = bm.verts.new((cx + ww, cy + rr * ct, cz + rr * st))
            else:
                v = bm.verts.new((cx + rr * ct, cy + rr * st, cz + ww))
            ring.append(v)
        rings.append(ring)
    for i in range(maj_seg):
        r0, r1 = rings[i], rings[(i + 1) % maj_seg]
        u0, u1 = i / maj_seg, (i + 1) / maj_seg
        for j in range(min_seg):
            jn = (j + 1) % min_seg
            v0, v1 = j / min_seg, (j + 1) / min_seg
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.loops[0][uv_layer].uv = (v0, u0)
            f.loops[1][uv_layer].uv = (v0, u1)
            f.loops[2][uv_layer].uv = (v1, u1)
            f.loops[3][uv_layer].uv = (v1, u0)

def bm_loft(bm, sections, closed_loop=True, cap_ends=True):
    rings = [[bm.verts.new(p) for p in sec] for sec in sections]
    n_sec, n_pts = len(rings), len(rings[0])
    uv_layer = bm.loops.layers.uv.verify()
    for i in range(n_sec - 1):
        r0, r1 = rings[i], rings[i + 1]
        u0, u1 = i / max(1, n_sec - 1), (i + 1) / max(1, n_sec - 1)
        rng_j = range(n_pts) if closed_loop else range(n_pts - 1)
        for j in rng_j:
            jn = (j + 1) % n_pts
            v0, v1 = j / max(1, n_pts), (j + 1) / max(1, n_pts)
            try:
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                f.loops[0][uv_layer].uv = (u0, v0)
                f.loops[1][uv_layer].uv = (u1, v0)
                f.loops[2][uv_layer].uv = (u1, v1)
                f.loops[3][uv_layer].uv = (u0, v1)
            except ValueError:
                pass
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
        elif idx == len(pts) - 1: t = (p - Vector(pts[-2])).normalized()
        else: t = (Vector(pts[idx + 1]) - Vector(pts[idx - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        side = t.cross(up).normalized()
        ortho = side.cross(t).normalized()
        r = radii[idx] if isinstance(radii, (list, tuple)) else radii
        sections.append([p + (side * math.cos(2*math.pi*s/segs) + ortho * math.sin(2*math.pi*s/segs)) * r for s in range(segs)])
    bm_loft(bm, sections, closed_loop=True, cap_ends=cap)

def bm_helix(bm, p1, p2, coil_r, wire_r, turns=7, steps_per_turn=12):
    v1, v2 = Vector(p1), Vector(p2)
    axis = v2 - v1
    L, t = axis.length, axis.normalized()
    up = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
    u = t.cross(up).normalized()
    v = t.cross(u).normalized()
    total = int(turns * steps_per_turn)
    pts = [v1 + t*(i/total*L) + (u*math.cos(i/total*turns*2*math.pi) + v*math.sin(i/total*turns*2*math.pi))*coil_r for i in range(total+1)]
    bm_tube(bm, pts, wire_r, segs=8, cap=True)

def bm_planar_panel(bm, p_bl, p_br, p_tr, p_tl, thickness=0.005):
    uv_layer = bm.loops.layers.uv.verify()
    v0, v1, v2, v3 = Vector(p_bl), Vector(p_br), Vector(p_tr), Vector(p_tl)
    n = (v1 - v0).cross(v3 - v0).normalized()
    off = -n * thickness
    fv = [bm.verts.new(v0), bm.verts.new(v1), bm.verts.new(v2), bm.verts.new(v3)]
    bv = [bm.verts.new(v0+off), bm.verts.new(v1+off), bm.verts.new(v2+off), bm.verts.new(v3+off)]
    ff = bm.faces.new(fv)
    ff.loops[0][uv_layer].uv = (0, 0); ff.loops[1][uv_layer].uv = (1, 0)
    ff.loops[2][uv_layer].uv = (1, 1); ff.loops[3][uv_layer].uv = (0, 1)
    bf = bm.faces.new(list(reversed(bv)))
    for l in bf.loops: l[uv_layer].uv = (0.02, 0.02)
    for i in range(4):
        inext = (i + 1) % 4
        sf = bm.faces.new((fv[i], bv[i], bv[inext], fv[inext]))
        for l in sf.loops: l[uv_layer].uv = (0.02, 0.02)

def bm_textured_disc(bm, center, radius, thickness, normal_axis='+Y', segs=40):
    uv_layer = bm.loops.layers.uv.verify()
    cx, cy, cz = center
    sign = 1.0 if normal_axis.startswith('+') else -1.0
    ax = normal_axis[-1]
    fr, br = [], []
    ht = thickness * 0.5
    for i in range(segs):
        a = 2 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        if ax == 'Y':
            fr.append(bm.verts.new((cx + radius*ca, cy + sign*ht, cz + radius*sa)))
            br.append(bm.verts.new((cx + radius*ca, cy - sign*ht, cz + radius*sa)))
        elif ax == 'X':
            fr.append(bm.verts.new((cx + sign*ht, cy + radius*ca, cz + radius*sa)))
            br.append(bm.verts.new((cx - sign*ht, cy + radius*ca, cz + radius*sa)))
        else:
            fr.append(bm.verts.new((cx + radius*ca, cy + radius*sa, cz + sign*ht)))
            br.append(bm.verts.new((cx + radius*ca, cy + radius*sa, cz - sign*ht)))
    cf = bm.verts.new((cx+(sign*ht if ax=='X' else 0), cy+(sign*ht if ax=='Y' else 0), cz+(sign*ht if ax=='Z' else 0)))
    cb = bm.verts.new((cx-(sign*ht if ax=='X' else 0), cy-(sign*ht if ax=='Y' else 0), cz-(sign*ht if ax=='Z' else 0)))
    for i in range(segs):
        inext = (i + 1) % segs
        a0, a1 = 2*math.pi*i/segs, 2*math.pi*inext/segs
        u0, v0 = 0.5 + 0.49*math.cos(a0), 0.5 + 0.49*math.sin(a0)
        u1, v1 = 0.5 + 0.49*math.cos(a1), 0.5 + 0.49*math.sin(a1)
        f1 = bm.faces.new((cf, fr[i], fr[inext]))
        f1.loops[0][uv_layer].uv=(0.5,0.5); f1.loops[1][uv_layer].uv=(u0,v0); f1.loops[2][uv_layer].uv=(u1,v1)
        f2 = bm.faces.new((cb, br[inext], br[i]))
        f2.loops[0][uv_layer].uv=(0.5,0.5); f2.loops[1][uv_layer].uv=(u1,v1); f2.loops[2][uv_layer].uv=(u0,v0)
        fs = bm.faces.new((fr[i], br[i], br[inext], fr[inext]))
        for l in fs.loops: l[uv_layer].uv=(0.5,0.99)

# ---------------------------------------------------------------------------
# 4. WHEELS, BRAKES & SUSPENSION (FRONT DUOLEVER + REAR PARALEVER)
# ---------------------------------------------------------------------------
FRONT_AXLE = Vector((0.793, 0.0, 0.304))
REAR_AXLE  = Vector((-0.792, 0.0, 0.318))

def build_sport_wheel_rim(bm, center, rim_r, width, hollow_hub=False):
    cx, cy, cz = center
    bm_torus(bm, (cx, cy - width*0.44, cz), rim_r, 0.015, maj_seg=44, min_seg=10, axis='Y')
    bm_torus(bm, (cx, cy + width*0.44, cz), rim_r, 0.015, maj_seg=44, min_seg=10, axis='Y')
    segs = 44
    r_in = rim_r - 0.012
    rl = [bm.verts.new((cx + r_in*math.cos(2*math.pi*i/segs), cy + width*0.44, cz + r_in*math.sin(2*math.pi*i/segs))) for i in range(segs)]
    rr = [bm.verts.new((cx + r_in*math.cos(2*math.pi*i/segs), cy - width*0.44, cz + r_in*math.sin(2*math.pi*i/segs))) for i in range(segs)]
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((rl[i], rl[inext], rr[inext], rr[i]))
    if hollow_hub:
        bm_torus(bm, (cx, cy, cz), 0.056, 0.018, maj_seg=32, min_seg=12, axis='Y', profile_aspect=2.6)
        for k in range(5):
            a = k * 2 * math.pi / 5
            bx, bz = cx + 0.056*math.cos(a), cz + 0.056*math.sin(a)
            bm_cyl(bm, (bx, cy - 0.045, bz), (bx, cy + 0.01, bz), 0.008, 0.008, segs=10)
    else:
        bm_cyl(bm, (cx, cy - 0.062, cz), (cx, cy + 0.062, cz), 0.044, 0.044, segs=24)
    hub_r = 0.062 if hollow_hub else 0.044
    for i in range(5):
        base_a = i * 2.0 * math.pi / 5.0
        for pair_idx, offset_a in enumerate((-0.14, +0.16)):
            pts = []
            for t_i in range(6):
                frac = t_i / 5.0
                r = hub_r + frac * (rim_r - 0.012 - hub_r)
                ang = base_a + offset_a + 0.34 * (frac ** 1.35)
                y_off = (0.014 if pair_idx == 0 else -0.014) * (1.0 - 0.5 * frac)
                pts.append((cx + r * math.cos(ang), cy + y_off, cz + r * math.sin(ang)))
            bm_tube(bm, pts, [0.013, 0.011, 0.010, 0.009, 0.0085, 0.009], segs=8, cap=True)

bm = bmesh.new()
bm_torus(bm, FRONT_AXLE, 0.244, 0.060, maj_seg=52, min_seg=20, axis='Y', profile_aspect=1.02)
finalize_mesh("FRONT_Tire", bm, "tire_rubber", "front", "前輪胎 Pirelli Diablo 120/70 ZR17", "OEM 36 31",
              "17 吋運動跑胎，搭配閃電排水胎紋與深霧面橡膠 PBR 材質。", (0.55, 0.0, -0.06))

bm = bmesh.new()
build_sport_wheel_rim(bm, FRONT_AXLE, 0.216, 0.105, hollow_hub=False)
finalize_mesh("FRONT_Rim", bm, "wheel_dark", "front", "前輪圈 BMW Sport 10輻旋風鋁圈", "OEM 36 31",
              "深灰金屬烤漆 5 組雙爪彎曲葉片式運動輪圈。", (0.42, 0.0, -0.04))

bm = bmesh.new()
bm_textured_disc(bm, (FRONT_AXLE.x, -0.068, FRONT_AXLE.z), 0.160, 0.006, '-Y', segs=44)
bm_textured_disc(bm, (FRONT_AXLE.x, +0.068, FRONT_AXLE.z), 0.160, 0.006, '+Y', segs=44)
finalize_mesh("FRONT_BrakeDiscs", bm, "brake_rotor", "front", "前 320mm 浮動式打孔雙碟盤", "OEM 34 11",
              "不鏽鋼放射拉絲雙碟盤、打孔散熱孔與金色浮動扣。", (0.48, 0.0, 0.02))

bm = bmesh.new()
for sy in (-1, 1):
    c_pos = (FRONT_AXLE.x - 0.132, sy * 0.072, FRONT_AXLE.z - 0.055)
    bm_box(bm, c_pos, (0.062, 0.044, 0.098), rot=(0, 0.35, 0))
    bm_cyl(bm, (c_pos[0], sy*0.095, c_pos[2]+0.025), (c_pos[0], sy*0.045, c_pos[2]+0.025), 0.015, 0.015, segs=12)
    bm_cyl(bm, (c_pos[0], sy*0.095, c_pos[2]-0.025), (c_pos[0], sy*0.045, c_pos[2]-0.025), 0.015, 0.015, segs=12)
finalize_mesh("FRONT_Calipers", bm, "caliper_dark", "front", "前 BMW 輻射對向四活塞卡鉗", "OEM 34 11",
              "左右對稱高剛性輻射式煞車卡鉗。", (0.36, 0.0, -0.14), bevel_w=0.004)

bm = bmesh.new()
for sy in (-1, 1):
    pts = [
        (FRONT_AXLE.x, sy * 0.098, FRONT_AXLE.z),
        (FRONT_AXLE.x - 0.075, sy * 0.106, FRONT_AXLE.z + 0.165),
        (FRONT_AXLE.x - 0.165, sy * 0.102, FRONT_AXLE.z + 0.335),
        (FRONT_AXLE.x - 0.245, sy * 0.078, FRONT_AXLE.z + 0.435),
    ]
    bm_tube(bm, pts, [0.022, 0.032, 0.036, 0.028], segs=16)
bm_tube(bm, [
    (FRONT_AXLE.x - 0.235, -0.082, FRONT_AXLE.z + 0.425),
    (FRONT_AXLE.x - 0.255, 0.0,    FRONT_AXLE.z + 0.455),
    (FRONT_AXLE.x - 0.235, +0.082, FRONT_AXLE.z + 0.425),
], [0.028, 0.034, 0.028], segs=16)
bm_cyl(bm, (FRONT_AXLE.x, -0.112, FRONT_AXLE.z), (FRONT_AXLE.x, +0.112, FRONT_AXLE.z), 0.014, 0.014, segs=16)
finalize_mesh("FRONT_Duolever_Forks", bm, "paint_green", "front", "BMW Duolever 前叉支臂", "OEM 31 42",
              "K1300R 經典 Duolever 雙A臂前懸吊剛性前叉腿（車身同色深灰綠烤漆）。", (0.34, 0.0, 0.10))

bm = bmesh.new()
for sy in (-1, 1):
    bm_box(bm, (FRONT_AXLE.x - 0.095, sy * 0.132, FRONT_AXLE.z + 0.195), (0.018, 0.008, 0.072), rot=(0, -0.42, 0))
finalize_mesh("FRONT_Reflectors", bm, "orange_reflector", "front", "前叉橘色側反光片", "OEM 63 14",
              "實車前叉兩側橘色反光片細節。", (0.44, 0.0, 0.12), bevel_w=0.002)

bm = bmesh.new()
for sy in (-1, 1):
    bm_cyl(bm, (FRONT_AXLE.x - 0.155, sy * 0.088, FRONT_AXLE.z + 0.275), (0.35, sy * 0.075, 0.61), 0.014, 0.014, segs=12)
    bm_cyl(bm, (FRONT_AXLE.x - 0.235, sy * 0.072, FRONT_AXLE.z + 0.425), (0.38, sy * 0.068, 0.77), 0.013, 0.013, segs=12)
bm_cyl(bm, (0.47, 0.0, 0.56), (0.37, 0.0, 0.80), 0.018, 0.018, segs=16)
bm_helix(bm, (0.455, 0.0, 0.60), (0.385, 0.0, 0.76), coil_r=0.031, wire_r=0.0055, turns=7, steps_per_turn=12)
finalize_mesh("FRONT_Duolever_Linkage", bm, "alu_bright", "front", "Duolever 鍛造雙A臂與中央避震器", "OEM 31 42",
              "抗煞車點頭連桿幾何與中央螺旋彈簧避震總成。", (0.24, 0.0, 0.18))

# Smooth Carbon Fiber Front Fender (Subsurf=1)
bm = bmesh.new()
fender_secs = []
for i in range(11):
    ang = math.radians(28 + i * 10.5)
    r_f = 0.316
    cx, cz = FRONT_AXLE.x + r_f * math.cos(ang), FRONT_AXLE.z + r_f * math.sin(ang)
    w = 0.074 * (1.0 - 0.22 * abs(i - 5) / 5.0)
    sec = [(cx - 0.022*((k/6*2-1)**2)*math.cos(ang), (k/6*2-1)*w, cz - 0.022*((k/6*2-1)**2)*math.sin(ang)) for k in range(7)]
    fender_secs.append(sec)
bm_loft(bm, fender_secs, closed_loop=False, cap_ends=False)
bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.004)
finalize_mesh("FRONT_Fender_Carbon", bm, "carbon", "body", "亮面碳纖維前土除", "改裝件 / Carbon",
              "實車改裝 2×2 斜紋亮面碳纖維前泥除。", (0.46, 0.0, 0.26), subsurf_levels=1)

# Rear Wheel + Hollow Rim + Paralever + MonoShock
bm = bmesh.new()
bm_torus(bm, REAR_AXLE, 0.242, 0.076, maj_seg=52, min_seg=22, axis='Y', profile_aspect=1.18)
finalize_mesh("REAR_Tire", bm, "tire_rubber", "rear", "後輪胎 Pirelli Diablo 180/55 ZR17", "OEM 36 31",
              "寬幅 180mm 運動後胎與真實霧面胎紋質感。", (-0.58, 0.0, -0.06))

bm = bmesh.new()
build_sport_wheel_rim(bm, REAR_AXLE, 0.216, 0.155, hollow_hub=True)
finalize_mesh("REAR_Rim", bm, "wheel_dark", "rear", "後輪圈 單搖臂中空 10輻旋風鋁圈", "OEM 36 31",
              "右側完全露出的單搖臂中空軸心＋5組雙爪旋風鋁圈。", (-0.44, 0.0, -0.04))

bm = bmesh.new()
bm_textured_disc(bm, (REAR_AXLE.x, +0.095, REAR_AXLE.z), 0.132, 0.006, '+Y', segs=36)
bm_box(bm, (REAR_AXLE.x + 0.01, +0.105, REAR_AXLE.z - 0.118), (0.078, 0.042, 0.056), rot=(0, 0.15, 0))
finalize_mesh("REAR_Brake", bm, "brake_rotor", "rear", "後 265mm 打孔煞車碟盤與卡鉗", "OEM 34 21",
              "配置於左側單搖臂內側之後煞車總成。", (-0.36, 0.18, -0.10))

bm = bmesh.new()
bm_tube(bm, [(-0.34, +0.115, 0.415), (-0.48, +0.132, 0.378), (-0.64, +0.140, 0.342), (-0.78, +0.138, 0.318)],
        [0.046, 0.042, 0.044, 0.058], segs=18)
bm_cyl(bm, (REAR_AXLE.x, +0.072, REAR_AXLE.z), (REAR_AXLE.x, +0.175, REAR_AXLE.z), 0.072, 0.064, segs=24)
bm_cyl(bm, (-0.36, +0.110, 0.490), (-0.74, +0.136, 0.400), 0.011, 0.011, segs=10)
bm_cyl(bm, (-0.34, -0.10, 0.415), (-0.34, +0.13, 0.415), 0.030, 0.030, segs=16)
finalize_mesh("REAR_Paralever_Swingarm", bm, "frame_silver", "rear", "BMW Paralever 單搖臂與軸傳動", "OEM 33 17",
              "左側專屬單搖臂軸傳動機構與終傳齒輪箱（右側無搖臂，完整露出輪圈）。", (-0.28, 0.24, -0.05))

bm = bmesh.new()
bm_cyl(bm, (-0.36, 0.0, 0.39), (-0.28, 0.0, 0.65), 0.020, 0.020, segs=14)
bm_helix(bm, (-0.35, 0.0, 0.43), (-0.295, 0.0, 0.61), coil_r=0.036, wire_r=0.007, turns=6, steps_per_turn=12)
finalize_mesh("REAR_MonoShock", bm, "spring_white", "rear", "後中置 ESA 電子避震器（白彈簧）", "OEM 33 53",
              "實車白色後避震彈簧與電子阻尼桶身。", (-0.18, 0.0, 0.16))

# ---------------------------------------------------------------------------
# 5. 55-DEGREE INLINE-4 ENGINE (CLEANLY SCULPTED EXPLODABLE INTERNALS!)
# ---------------------------------------------------------------------------
ENG_ORIGIN = Vector((-0.02, 0.0, 0.39))
TILT_RAD = math.radians(55.0)
TILT_DIR = Vector((math.sin(TILT_RAD), 0.0, math.cos(TILT_RAD)))
TILT_PERP = Vector((-math.cos(TILT_RAD), 0.0, math.sin(TILT_RAD)))

# 5.1 Crankcase (Clean non-overlapping solid housing!)
bm = bmesh.new()
bm_box(bm, (-0.10, 0.0, 0.385), (0.31, 0.275, 0.21))
bm_cyl(bm, (-0.02, -0.140, 0.385), (-0.02, +0.140, 0.385), 0.095, 0.095, segs=24)
# Horizontal casting ribs along crankcase
for rz in (0.31, 0.36, 0.41, 0.46):
    bm_box(bm, (-0.10, 0.0, rz), (0.315, 0.282, 0.008))
finalize_mesh("ENG_Crankcase", bm, "engine_black", "engine", "曲軸箱與 6 速變速箱本體", "OEM 11 11",
              "K1300R 水冷直列四缸全黑壓鑄鋁合金主箱體。", (0.0, 0.0, -0.10), (0.0, 0.0, -0.04), bevel_w=0.006)

bm = bmesh.new()
bm_box(bm, (-0.07, 0.0, 0.258), (0.27, 0.23, 0.052))
for fx in (-0.15, -0.10, -0.05, 0.0, 0.05):
    bm_box(bm, (fx, 0.0, 0.226), (0.010, 0.21, 0.012))
bm_cyl(bm, (0.06, -0.05, 0.252), (0.13, -0.05, 0.245), 0.030, 0.030, segs=18)
finalize_mesh("ENG_OilPan", bm, "engine_black", "engine", "乾式油底殼與機油濾芯", "OEM 11 13",
              "散熱鰭片底部油槽與外置機油濾清器。", (0.0, 0.0, -0.32), (0.0, 0.0, -0.24), bevel_w=0.004)

bm = bmesh.new()
bm_cyl(bm, (-0.02, -0.165, 0.385), (-0.02, +0.165, 0.385), 0.020, 0.020, segs=18)
for idx, cy in enumerate((-0.112, -0.037, +0.037, +0.112)):
    for wy in (cy - 0.020, cy + 0.020):
        bm_cyl(bm, (-0.02, wy - 0.007, 0.385), (-0.02, wy + 0.007, 0.385), 0.054, 0.054, segs=16)
    pin_dir = 1.0 if idx in (0, 3) else -1.0
    pin_pos = Vector((-0.02, cy, 0.385)) + TILT_DIR * (0.030 * pin_dir)
    bm_cyl(bm, (pin_pos.x, cy - 0.017, pin_pos.z), (pin_pos.x, cy + 0.017, pin_pos.z), 0.016, 0.016, segs=14)
finalize_mesh("ENG_Crankshaft", bm, "engine_steel", "engine", "高轉精密鍛造曲軸組", "OEM 11 21",
              "1-3-4-2 點火順序四缸鍛造配重曲軸（爆炸圖核心內部機構）。", (0.0, 0.0, -0.22), (0.0, 0.0, -0.15))

bm = bmesh.new()
for idx, cy in enumerate((-0.112, -0.037, +0.037, +0.112)):
    stroke_off = 0.145 if idx in (0, 3) else 0.098
    p_base = Vector((-0.02, cy, 0.385)) + TILT_DIR * 0.030
    p_top  = Vector((-0.02, cy, 0.385)) + TILT_DIR * stroke_off
    bm_cyl(bm, p_base, p_top, 0.010, 0.008, segs=10)
    bm_cyl(bm, p_top - TILT_DIR*0.022, p_top + TILT_DIR*0.026, 0.032, 0.032, segs=20)
    for r_off in (0.012, 0.019):
        bm_cyl(bm, p_top + TILT_DIR*(r_off-0.002), p_top + TILT_DIR*(r_off+0.002), 0.0335, 0.0335, segs=20)
finalize_mesh("ENG_Pistons_Conrods", bm, "engine_steel", "engine", "四缸鍛造活塞與連桿組 (80mm 缸徑)", "OEM 11 25",
              "前傾 55° 直列四缸高壓縮比輕量化活塞與鍛造連桿。", (0.14, 0.0, 0.04), (0.14, 0.0, 0.10))

bm = bmesh.new()
blk_c = ENG_ORIGIN + TILT_DIR * 0.145
m_blk = Matrix.Translation(blk_c) @ Euler((0, TILT_RAD, 0), 'XYZ').to_matrix().to_4x4()
bmesh.ops.create_cube(bm, size=1.0, matrix=m_blk @ Matrix.Diagonal((0.12, 0.30, 0.13, 1.0)))
for cy in (-0.112, -0.037, +0.037, +0.112):
    p1 = ENG_ORIGIN + Vector((0, cy, 0)) + TILT_DIR * 0.075
    p2 = ENG_ORIGIN + Vector((0, cy, 0)) + TILT_DIR * 0.205
    bm_cyl(bm, p1, p2, 0.041, 0.041, segs=18)
finalize_mesh("ENG_CylinderBlock", bm, "engine_black", "engine", "前傾 55° 直列四缸汽缸體 (1,293cc)", "OEM 11 11",
              "BMW K1300 系列標誌性前傾 55 度低重心水冷四缸汽缸組。", (0.18, 0.0, 0.06), (0.22, 0.0, 0.16), bevel_w=0.004)

bm = bmesh.new()
hd_c = ENG_ORIGIN + TILT_DIR * 0.255
m_hd = Matrix.Translation(hd_c) @ Euler((0, TILT_RAD, 0), 'XYZ').to_matrix().to_4x4()
bmesh.ops.create_cube(bm, size=1.0, matrix=m_hd @ Matrix.Diagonal((0.142, 0.32, 0.084, 1.0)))
for cy in (-0.112, -0.037, +0.037, +0.112):
    p_in = hd_c + Vector((0, cy, 0)) + TILT_PERP * 0.052
    bm_cyl(bm, p_in, p_in + Vector((-0.02, 0, 0.062)), 0.021, 0.023, segs=14)
finalize_mesh("ENG_CylinderHead", bm, "engine_black", "engine", "16 汽門 DOHC 汽缸頭總成", "OEM 11 12",
              "高流量指形搖臂 16 汽門汽缸頭，輸出 175 hp 最大馬力。", (0.24, 0.0, 0.14), (0.33, 0.0, 0.24), bevel_w=0.005)

bm = bmesh.new()
cam_base = ENG_ORIGIN + TILT_DIR * 0.305
for off in (-0.036, +0.036):
    c_pos = cam_base + TILT_PERP * off
    bm_cyl(bm, (c_pos.x, -0.168, c_pos.z), (c_pos.x, +0.168, c_pos.z), 0.011, 0.011, segs=14)
    bm_cyl(bm, (c_pos.x, -0.176, c_pos.z), (c_pos.x, -0.162, c_pos.z), 0.025, 0.025, segs=18)
    for ly in (-0.125, -0.095, -0.050, -0.022, +0.022, +0.050, +0.095, +0.125):
        bm_sphere(bm, (c_pos.x, ly, c_pos.z), (0.018, 0.007, 0.014), segs=12, rings=8)
finalize_mesh("ENG_Camshafts", bm, "engine_bronze", "engine", "DOHC 雙凸輪軸與正時齒盤", "OEM 11 31",
              "雙頂置凸輪軸與 16 組高揚程凸輪桃子（引擎爆炸可視化）。", (0.28, 0.0, 0.22), (0.42, 0.0, 0.32))

bm = bmesh.new()
vc_c = ENG_ORIGIN + TILT_DIR * 0.335
m_vc = Matrix.Translation(vc_c) @ Euler((0, TILT_RAD, 0), 'XYZ').to_matrix().to_4x4()
bmesh.ops.create_cube(bm, size=1.0, matrix=m_vc @ Matrix.Diagonal((0.148, 0.33, 0.040, 1.0)))
finalize_mesh("ENG_ValveCover", bm, "engine_black", "engine", "鎂合金汽缸蓋（鳥仔蓋）", "OEM 11 12",
              "輕量化壓鑄汽缸蓋，緊貼於主車架與空濾箱下方。", (0.34, 0.0, 0.28), (0.50, 0.0, 0.39), bevel_w=0.008)

bm = bmesh.new()
bm_box(bm, (0.14, 0.0, 0.72), (0.27, 0.23, 0.13), rot=(0, 0.22, 0))
finalize_mesh("ENG_Airbox", bm, "matte_dark_grey", "engine", "進氣集氣空濾箱", "OEM 13 71",
              "位於油箱前端下方的強制進氣集氣箱。", (0.10, 0.0, 0.42), (0.08, 0.0, 0.42), bevel_w=0.016)

bm = bmesh.new()
bm_cyl(bm, (-0.12, -0.140, 0.385), (-0.12, -0.192, 0.385), 0.115, 0.100, segs=32)
bm_cyl(bm, (-0.12, -0.192, 0.385), (-0.12, -0.202, 0.385), 0.052, 0.046, segs=20)
bm_cyl(bm, (0.04, -0.140, 0.325), (0.04, -0.184, 0.325), 0.066, 0.058, segs=24)
for k in range(10):
    a = k * 2 * math.pi / 10
    bm_cyl(bm, (-0.12 + 0.101*math.cos(a), -0.188, 0.385 + 0.101*math.sin(a)),
               (-0.12 + 0.101*math.cos(a), -0.203, 0.385 + 0.101*math.sin(a)), 0.005, 0.005, segs=8)
finalize_mesh("ENG_ClutchCover", bm, "engine_black", "engine", "右側多片濕式離合器外蓋", "OEM 11 14",
              "實車全黑烤漆離合器蓋搭配不鏽鋼外露螺栓。", (-0.06, -0.34, -0.04), (-0.06, -0.28, 0.0))

bm = bmesh.new()
bm_cyl(bm, (-0.11, +0.140, 0.385), (-0.11, +0.188, 0.385), 0.102, 0.090, segs=28)
bm_cyl(bm, (0.04, +0.140, 0.335), (0.04, +0.182, 0.335), 0.062, 0.055, segs=22)
finalize_mesh("ENG_AlternatorCover", bm, "engine_black", "engine", "左側發電機與啟動馬達外蓋", "OEM 11 14",
              "左側全黑壓鑄鋁外蓋總成。", (-0.06, +0.34, -0.04), (-0.06, +0.28, 0.0))

bm = bmesh.new()
bm_box(bm, (0.43, 0.0, 0.44), (0.046, 0.30, 0.28), rot=(0, -0.38, 0))
bm_box(bm, (0.56, 0.0, 0.72), (0.038, 0.18, 0.082), rot=(0, -0.20, 0))
finalize_mesh("ENG_Radiator", bm, "rad_core", "engine", "曲面主水箱與前置油冷排", "OEM 17 11",
              "高效率弧形水冷散熱器與頭燈下方獨立油冷排。", (0.36, 0.0, -0.04), (0.44, 0.0, 0.02))

bm = bmesh.new()
bm_planar_panel(bm,
                (0.594, -0.105, 0.675), (0.594, +0.105, 0.675),
                (0.578, +0.105, 0.762), (0.578, -0.105, 0.762), thickness=0.005)
finalize_mesh("ENG_OilCoolerGuard", bm, "oil_guard", "body", "銀色鏤空鋁合金油冷排護網", "改裝件 / Guard",
              "實車頭燈下方專屬 V 型斜紋雷切銀色油冷排護網。", (0.52, 0.0, 0.08), (0.54, 0.0, 0.10))

bm = bmesh.new()
for sy in (-1, 1):
    bm_cyl(bm, (0.14, sy*0.16, 0.48), (0.14, sy*0.232, 0.48), 0.024, 0.026, segs=22)
    bm_textured_disc(bm, (0.14, sy*0.235, 0.48), 0.026, 0.005, '+Y' if sy > 0 else '-Y', segs=22)
finalize_mesh("ENG_Wunderlich_Sliders", bm, "wunderlich", "engine", "Wunderlich 引擎防倒球組", "改裝件 / Wunderlich",
              "德國 Wunderlich 黑色陽極防倒球，帶白環字標。", (0.10, 0.0, -0.14), (0.12, 0.0, -0.06))

# ---------------------------------------------------------------------------
# 6. FRAME & RACK
# ---------------------------------------------------------------------------
bm = bmesh.new()
for sy in (-1, 1):
    pts = [
        (0.42, sy * 0.085, 0.79), (0.24, sy * 0.155, 0.65),
        (0.02, sy * 0.175, 0.61), (-0.22, sy * 0.168, 0.59),
        (-0.34, sy * 0.152, 0.49), (-0.34, sy * 0.142, 0.36),
    ]
    bm_tube(bm, pts, [0.028, 0.038, 0.044, 0.046, 0.042, 0.032], segs=14)
    bm_cyl(bm, (0.19, sy*0.160, 0.62), (0.14, sy*0.162, 0.48), 0.022, 0.020, segs=10)
    bm_cyl(bm, (0.01, sy*0.172, 0.60), (0.14, sy*0.162, 0.48), 0.022, 0.020, segs=10)
bm_cyl(bm, (0.44, 0.0, 0.68), (0.39, 0.0, 0.87), 0.036, 0.034, segs=18)
finalize_mesh("FRAME_MainBridge", bm, "frame_silver", "frame", "銀灰壓鑄鋁合金橋式主車架", "OEM 46 51",
              "K1300R 寬幅雙翼樑鋁合金鑄造主車架與引擎吊耳三角補強結構。", (0.0, 0.0, 0.08))

bm = bmesh.new()
for sy in (-1, 1):
    bm_cyl(bm, (-0.31, sy*0.135, 0.58), (-0.95, sy*0.105, 0.81), 0.016, 0.014, segs=10)
    bm_cyl(bm, (-0.34, sy*0.135, 0.43), (-0.72, sy*0.125, 0.69), 0.015, 0.013, segs=10)
    bm_cyl(bm, (-0.52, sy*0.132, 0.64), (-0.58, sy*0.165, 0.50), 0.012, 0.010, segs=8)
    bm_cyl(bm, (-0.64, sy*0.128, 0.70), (-0.58, sy*0.165, 0.50), 0.012, 0.010, segs=8)
    bm_cyl(bm, (-0.36, sy*0.145, 0.34), (-0.36, sy*0.235, 0.34), 0.012, 0.011, segs=10)
    bm_cyl(bm, (-0.58, sy*0.165, 0.50), (-0.58, sy*0.225, 0.50), 0.010, 0.009, segs=10)
finalize_mesh("FRAME_RearSubframe", bm, "engine_black", "frame", "黑色副車架與腳踏總成", "OEM 46 51",
              "鏤空強化後副車架、騎士腳踏與後座腳踏支架。", (-0.18, 0.0, 0.16))

bm = bmesh.new()
for sy in (-1, 1):
    bm_box(bm, (-0.39, sy*0.165, 0.415), (0.065, 0.010, 0.11), rot=(0, -0.35, 0))
finalize_mesh("FRAME_HeelGuards", bm, "alu_bright", "frame", "鋁合金騎士防燙護踵板", "OEM 46 71",
              "腳踏上方銀色鍛造鋁護踵飾板。", (-0.12, 0.0, -0.06), bevel_w=0.003)

bm = bmesh.new()
bm_box(bm, (-0.98, 0.0, 0.875), (0.26, 0.21, 0.015))
for sy in (-1, 1):
    bm_tube(bm, [(-0.74, sy*0.12, 0.80), (-0.86, sy*0.115, 0.86), (-1.04, sy*0.095, 0.87)], 0.011, segs=10)
    bm_tube(bm, [(-0.56, sy*0.145, 0.65), (-0.62, sy*0.165, 0.61), (-0.88, sy*0.165, 0.68), (-0.92, sy*0.125, 0.79)], 0.009, segs=10)
finalize_mesh("FRAME_PannierRails_Rack", bm, "engine_black", "frame", "原廠後貨架與側箱快拆支架", "OEM 71 60",
              "拆下側箱後保留之黑色鋁合金後貨架與 BMW Sport 側箱掛載鐵架。", (-0.30, 0.0, 0.28), bevel_w=0.003)

# ---------------------------------------------------------------------------
# 7. EXHAUST (HEADERS + HEAT SHIELD + TWO BROTHERS RACING + RECESSED CARBON TIP)
# ---------------------------------------------------------------------------
bm = bmesh.new()
for idx, cy in enumerate((-0.11, -0.036, +0.036, +0.11)):
    bm_tube(bm, [(0.24, cy, 0.44), (0.28, cy*0.85, 0.28), (0.14, cy*0.55, 0.19), (-0.22, -0.06, 0.20)], 0.020, segs=12)
bm_tube(bm, [(-0.22, -0.06, 0.20), (-0.42, -0.155, 0.255), (-0.62, -0.195, 0.345)], [0.032, 0.030, 0.032], segs=16)
finalize_mesh("EXHAUST_Headers_Midpipe", bm, "exhaust_pipe", "exhaust", "4合1 不鏽鋼前段與中段排氣管", "OEM 18 11",
              "高溫回火金屬質感四出頭段與匯流管路。", (-0.08, -0.22, -0.20))

bm = bmesh.new()
bm_tube(bm, [(-0.43, -0.172, 0.265), (-0.58, -0.205, 0.330)], [0.044, 0.040], segs=14)
finalize_mesh("EXHAUST_HeatShield", bm, "alu_bright", "exhaust", "原廠開孔銀色中段防燙蓋", "OEM 18 12",
              "中段集氣管與兄弟管銜接處的銀色金屬開孔防燙護蓋。", (-0.16, -0.34, -0.10))

bm = bmesh.new()
muf_p1 = Vector((-0.61, -0.208, 0.345))
muf_p2 = Vector((-1.03, -0.238, 0.575))
t_dir = (muf_p2 - muf_p1).normalized()
# Make v=0.5 point strictly outward (-Y) so the Two Brothers Racing logo faces straight out!
out_dir = Vector((0, -1, 0))
out_dir = (out_dir - t_dir * out_dir.dot(t_dir)).normalized()
up_muf = t_dir.cross(out_dir).normalized()
uv_layer = bm.loops.layers.uv.verify()
segs = 32
r_muf = 0.064
r_start, r_end = [], []
for i in range(segs):
    # At i = segs//2 (v=0.5), angle=0 -> radial = out_dir (-Y outward!)
    a = 2 * math.pi * (i / segs - 0.5)
    radial = (out_dir * math.cos(a) + up_muf * math.sin(a)) * r_muf
    r_start.append(bm.verts.new(muf_p1 + radial))
    r_end.append(bm.verts.new(muf_p2 + radial))
for i in range(segs):
    inext = (i + 1) % segs
    v0, v1 = i / segs, (i + 1) / segs
    f = bm.faces.new((r_start[i], r_end[i], r_end[inext], r_start[inext]))
    f.loops[0][uv_layer].uv = (0.0, v0); f.loops[1][uv_layer].uv = (1.0, v0)
    f.loops[2][uv_layer].uv = (1.0, v1); f.loops[3][uv_layer].uv = (0.0, v1)
bm.faces.new(list(reversed(r_start)))
bm.faces.new(r_end)
mid_muf = (muf_p1 + muf_p2) * 0.5
bm_cyl(bm, mid_muf - t_dir*0.020, mid_muf + t_dir*0.020, r_muf + 0.005, r_muf + 0.005, segs=32)
bm_cyl(bm, mid_muf + Vector((0, 0.01, 0.055)), (-0.58, -0.168, 0.51), 0.009, 0.009, segs=8)
finalize_mesh("EXHAUST_TwoBrothers", bm, "exhaust_tbr", "exhaust", "Two Brothers Racing 兄弟管（拉絲金屬筒）", "改裝件 / TBR",
              "實車專屬美製 Two Brothers Racing 圓筒排氣管、開孔鋁束環與經典黃黑廠徽。", (-0.30, -0.44, -0.02))

# Carbon fiber exhaust end-cap (hollow open cone + dark recessed exhaust bore!)
bm = bmesh.new()
bm_cyl(bm, muf_p2, muf_p2 + t_dir*0.068, r_muf, r_muf*0.64, segs=28, cap=True)
finalize_mesh("EXHAUST_CarbonTip", bm, "carbon", "exhaust", "排氣管碳纖維尾蓋", "改裝件 / TBR",
              "Two Brothers Racing 圓錐斜紋碳纖維出口尾蓋。", (-0.42, -0.50, 0.04))

bm = bmesh.new()
bm_cyl(bm, muf_p2 + t_dir*0.055, muf_p2 + t_dir*0.072, r_muf*0.44, r_muf*0.44, segs=22)
finalize_mesh("EXHAUST_OutletBore", bm, "exhaust_bore", "exhaust", "排氣管消音出口內口", "改裝件 / TBR",
              "尾段黑化排氣出口內孔。", (-0.44, -0.51, 0.05))

# ---------------------------------------------------------------------------
# 8. BODYWORK (CLASS-A SUBSURF CURVES, FLUSH KNEE PADS, CLEAN PLATE)
# ---------------------------------------------------------------------------
# 8.1 Muscular Smooth Fuel Tank (Subsurf=2!)
bm = bmesh.new()
tank_slices = [
    (-0.23, 0.72, 0.79, 0.105, 0.075),
    (-0.10, 0.70, 0.90, 0.160, 0.118),
    (+0.06, 0.69, 0.985, 0.212, 0.162),
    (+0.22, 0.70, 0.960, 0.192, 0.152),
    (+0.38, 0.74, 0.885, 0.138, 0.108),
]
tank_secs = []
for (x, zb, zt, wb, wt) in tank_slices:
    zm = (zb + zt) * 0.5
    tank_secs.append([
        (x, 0.0, zb), (x, wb*0.75, zb+0.02), (x, wb, zm), (x, wt, zt-0.025),
        (x, wt*0.45, zt), (x, 0.0, zt+0.012), (x, -wt*0.45, zt),
        (x, -wt, zt-0.025), (x, -wb, zm), (x, -wb*0.75, zb+0.02),
    ])
bm_loft(bm, tank_secs, closed_loop=True, cap_ends=True)
for sy in (-1, 1):
    cowl_secs = [
        [(0.28, sy*0.13, 0.77), (0.28, sy*0.21, 0.80), (0.28, sy*0.18, 0.87), (0.28, sy*0.10, 0.85)],
        [(0.48, sy*0.12, 0.76), (0.48, sy*0.195, 0.79), (0.48, sy*0.16, 0.86), (0.48, sy*0.09, 0.84)],
        [(0.61, sy*0.09, 0.77), (0.61, sy*0.155, 0.79), (0.61, sy*0.125, 0.84), (0.61, sy*0.08, 0.82)],
    ]
    bm_loft(bm, cowl_secs, closed_loop=True, cap_ends=True)
finalize_mesh("BODY_FuelTank", bm, "paint_green", "body", "深灰綠金屬烤漆油箱與車頭整流罩", "OEM 16 11",
              "實車專屬深墨灰綠金屬烤漆（Clearcoat 雙層金油反光）與肌肉感折線油箱。", (0.04, 0.0, 0.36), subsurf_levels=2)

bm = bmesh.new()
bm_cyl(bm, (0.11, 0.0, 0.975), (0.11, 0.0, 0.996), 0.054, 0.050, segs=24)
finalize_mesh("BODY_FuelCap", bm, "alu_bright", "body", "航空快拆鋁合金油箱蓋", "OEM 16 11",
              "油箱頂部銀色金屬油箱蓋。", (0.04, 0.0, 0.50))

# Flush sculpted Tank Knee Pads hugging rear lower tank slope cleanly!
bm = bmesh.new()
for sy in (-1, 1):
    pad_secs = [
        [(-0.18, sy*0.122, 0.73), (-0.18, sy*0.132, 0.79), (-0.18, sy*0.112, 0.84)],
        [(-0.08, sy*0.162, 0.73), (-0.08, sy*0.172, 0.81), (-0.08, sy*0.145, 0.88)],
        [(+0.01, sy*0.190, 0.75), (+0.01, sy*0.198, 0.82), (+0.01, sy*0.172, 0.89)],
    ]
    bm_loft(bm, pad_secs, closed_loop=False, cap_ends=False)
bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.006)
finalize_mesh("BODY_TankKneePads", bm, "rubber_grip", "body", "黑色止滑油箱貼（Knee Grip）", "改裝件 / Pad",
              "緊貼油箱兩側弧面的霧面防滑止滑貼。", (0.0, 0.0, 0.42), subsurf_levels=1)

# Sculpted Tapered Side Fairings with BMW Roundel + K1300R
bm = bmesh.new()
bm_planar_panel(bm, (0.00, -0.195, 0.65), (0.45, -0.184, 0.62), (0.41, -0.168, 0.79), (0.07, -0.188, 0.80), thickness=0.014)
bm_planar_panel(bm, (0.45, +0.184, 0.62), (0.00, +0.195, 0.65), (0.07, +0.188, 0.80), (0.41, +0.168, 0.79), thickness=0.014)
finalize_mesh("BODY_SideFairings_K1300R", bm, "side_fairing", "body", "K1300R 消光灰側飾板與 BMW 廠徽", "OEM 46 63",
              "油箱下側消光深灰導風板，印有白色 K1300R 字標與藍白 BMW 圓標。", (0.14, 0.0, 0.24))

# Smooth Glossy 2x2 Twill Carbon Fiber Belly Pan (Subsurf=2!)
bm = bmesh.new()
belly_slices = [
    (-0.26, 0.165, 0.215, 0.112, 0.142),
    (-0.02, 0.155, 0.245, 0.132, 0.170),
    (+0.22, 0.165, 0.500, 0.138, 0.198),
    (+0.38, 0.185, 0.555, 0.112, 0.178),
    (+0.49, 0.235, 0.435, 0.072, 0.120),
]
b_secs = [[(x,-wt,zt),(x,-wb,zb+0.03),(x,-wb*0.55,zb),(x,0,zb-0.008),(x,wb*0.55,zb),(x,wb,zb+0.03),(x,wt,zt)]
          for (x,zb,zt,wb,wt) in belly_slices]
bm_loft(bm, b_secs, closed_loop=False, cap_ends=False)
bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.006)
finalize_mesh("BODY_BellyPan_Carbon", bm, "carbon", "body", "大片亮面碳纖維引擎下導流（Belly Pan）", "改裝件 / Carbon",
              "實車最具辨識度之大型 2×2 斜紋亮面碳纖維下巴與水箱側包覆套件。", (0.16, 0.0, -0.28), subsurf_levels=2)

# Smooth Two-Level Black Leather Saddle (Subsurf=2!)
bm = bmesh.new()
seat_slices = [
    (-0.24, 0.72, 0.79, 0.105), (-0.42, 0.71, 0.79, 0.145),
    (-0.56, 0.74, 0.85, 0.140), (-0.74, 0.78, 0.88, 0.126), (-0.92, 0.81, 0.88, 0.092),
]
s_secs = [[(x,0,zb),(x,w*0.85,zb+0.015),(x,w,(zb+zt)*0.5),(x,w*0.65,zt),(x,0,zt+0.012),(x,-w*0.65,zt),(x,-w,(zb+zt)*0.5),(x,-w*0.85,zb+0.015)]
          for (x,zb,zt,w) in seat_slices]
bm_loft(bm, s_secs, closed_loop=True, cap_ends=True)
finalize_mesh("BODY_Seat", bm, "seat_leather", "body", "一體式雙階防滑皮革坐墊", "OEM 52 53",
              "低座高人體工學止滑皮質坐墊，後座具微翹腰靠造型。", (-0.14, 0.0, 0.38), subsurf_levels=2)

# Smooth Carbon Tail Panels (Subsurf=1!)
bm = bmesh.new()
for sy in (-1, 1):
    t_secs = [
        [(-0.62, sy*0.10, 0.73), (-0.62, sy*0.142, 0.76), (-0.62, sy*0.128, 0.81), (-0.62, sy*0.08, 0.79)],
        [(-0.84, sy*0.09, 0.76), (-0.84, sy*0.132, 0.80), (-0.84, sy*0.110, 0.84), (-0.84, sy*0.07, 0.82)],
        [(-1.02, sy*0.04, 0.79), (-1.02, sy*0.082, 0.81), (-1.02, sy*0.058, 0.84), (-1.02, sy*0.02, 0.83)],
    ]
    bm_loft(bm, t_secs, closed_loop=True, cap_ends=True)
finalize_mesh("BODY_TailCarbon", bm, "carbon", "body", "碳纖維尾殼側護蓋", "改裝件 / Carbon",
              "實車後座兩側亮面斜紋碳纖維尾殼組件。", (-0.34, 0.0, 0.22), subsurf_levels=1)

# Headlight Housing, Asymmetric Lenses + Twin Fog Lights, Smoked Windscreen
bm = bmesh.new()
bm_box(bm, (0.61, 0.0, 0.845), (0.11, 0.235, 0.110))
for sy in (-1, 1):
    bm_box(bm, (0.57, sy*0.132, 0.855), (0.092, 0.026, 0.072), rot=(0, -0.25, 0))
finalize_mesh("BODY_HeadlightHousing", bm, "engine_black", "body", "K1300R 不對稱雙眼大燈總成外殼", "OEM 63 12",
              "K1300R 最具侵略性的不對稱面罩大燈本體。", (0.48, 0.0, 0.24), bevel_w=0.008)

bm = bmesh.new()
bm_sphere(bm, (0.665, -0.042, 0.845), (0.022, 0.056, 0.042), segs=22, rings=12)
bm_sphere(bm, (0.665, +0.056, 0.848), (0.020, 0.034, 0.034), segs=20, rings=12)
for sy in (-1, 1):
    bm_cyl(bm, (0.62, sy*0.165, 0.850), (0.662, sy*0.165, 0.850), 0.019, 0.018, segs=16)
finalize_mesh("BODY_HeadlightLenses", bm, "headlight_on", "body", "不對稱大燈燈具與雙側 LED 霧燈", "OEM 63 12",
              "支援一鍵開關亮燈模式，含左右加裝外掛 LED 輔助霧燈。", (0.58, 0.0, 0.26))

bm = bmesh.new()
ws_secs = []
for i in range(7):
    frac = i / 6.0
    x, z = 0.65 - frac*0.16, 0.89 + frac*0.21
    w = 0.145 * (1.0 - 0.35 * (frac ** 1.6))
    ws_secs.append([(x - 0.045*((k/6*2-1)**2), (k/6*2-1)*w, z - 0.015*((k/6*2-1)**2)) for k in range(7)])
bm_loft(bm, ws_secs, closed_loop=False, cap_ends=False)
bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.005)
finalize_mesh("BODY_Windscreen_Smoked", bm, "windscreen", "body", "燻黑運動小風鏡", "OEM 46 63",
              "高透亮深燻黑運動型風鏡。", (0.48, 0.0, 0.42), subsurf_levels=1)

bm = bmesh.new()
bm_box(bm, (0.40, 0.0, 0.90), (0.095, 0.23, 0.026), rot=(0, -0.18, 0))
for sy in (-1, 1):
    bm_cyl(bm, (0.39, sy*0.09, 0.915), (0.33, sy*0.33, 0.945), 0.014, 0.012, segs=14)
    bm_cyl(bm, (0.37, sy*0.21, 0.945), (0.36, sy*0.32, 1.135), 0.006, 0.006, segs=10)
    bm_sphere(bm, (0.365, sy*0.355, 1.145), (0.022, 0.062, 0.042), segs=18, rings=10, rot=(0, 0, sy*0.22))
finalize_mesh("BODY_Handlebars_Mirrors", bm, "alu_bright", "body", "銀色三角台、手把與銀殼後視鏡", "OEM 32 71",
              "CNC 銀灰上三角台、寬把與實車銀色水滴型後視鏡。", (0.28, 0.0, 0.46), bevel_w=0.003)

bm = bmesh.new()
for sy in (-1, 1):
    bm_cyl(bm, (0.35, sy*0.24, 0.935), (0.315, sy*0.375, 0.952), 0.018, 0.017, segs=14)
    bm_cyl(bm, (0.38, sy*0.24, 0.935), (0.36, sy*0.365, 0.942), 0.006, 0.005, segs=8)
bm_box(bm, (0.50, 0.0, 0.96), (0.075, 0.165, 0.068), rot=(0, 0.55, 0))
bm_cyl(bm, (0.39, -0.175, 0.955), (0.39, -0.175, 0.995), 0.019, 0.020, segs=14)
finalize_mesh("BODY_Cockpit_Grips", bm, "rubber_grip", "body", "雙環數位儀表與手把握把開關", "OEM 62 11",
              "K1300R 儀表總成、握把、拉桿與右煞車油杯。", (0.34, 0.0, 0.50), bevel_w=0.003)

# Sleek Wedge Rear LED Tail Light (flush inside tail!)
bm = bmesh.new()
bm_box(bm, (-1.025, 0.0, 0.812), (0.045, 0.088, 0.052), rot=(0, -0.35, 0))
finalize_mesh("BODY_TailLight", bm, "taillight_red", "body", "LED 高亮度尾燈", "OEM 63 21",
              "車尾高亮紅光 LED 尾燈組。", (-0.42, 0.0, 0.24), bevel_w=0.010)

# Clean Rear Fender behind plate (zero overlap with red plate!)
bm = bmesh.new()
bm_box(bm, (-1.035, 0.0, 0.72), (0.026, 0.11, 0.12), rot=(0, 0.36, 0))
finalize_mesh("BODY_RearFender", bm, "engine_black", "body", "後牌照架與方向燈座", "OEM 46 62",
              "車尾後土除與紅牌固定支架。", (-0.46, 0.0, 0.16))

# Crisp Unobstructed Taiwan Red License Plate 'K1300R'!
bm = bmesh.new()
bm_planar_panel(bm,
                (-1.125, +0.125, 0.578), (-1.125, -0.125, 0.578),
                (-1.072, -0.125, 0.718), (-1.072, +0.125, 0.718), thickness=0.005)
finalize_mesh("BODY_LicensePlate_K1300R", bm, "plate_k1300r", "body", "台灣重機紅牌（客製 K1300R）", "Custom Plate",
              "客製台灣紅底白字大型重機金屬車牌：K1300R。", (-0.58, 0.0, 0.14))

# ---------------------------------------------------------------------------
# 9. REMOVABLE BMW MOTORRAD SPORT EXPANDABLE PANNIERS (CURVED BUMPER!)
# ---------------------------------------------------------------------------
def build_sport_pannier(side_sign, name_prefix, label_zh):
    cx, cy, cz = -0.77, side_sign * 0.272, 0.722
    bm_shell = bmesh.new()
    bm_sphere(bm_shell, (cx, cy + side_sign*0.015, cz), (0.215, 0.108, 0.142), segs=28, rings=16, rot=(0, -0.22, 0))
    finalize_mesh(f"{name_prefix}_Shell", bm_shell, "pannier_shell", "pannier",
                  f"{label_zh}（銀灰伸縮箱體）", "OEM 71 60",
                  "BMW Motorrad 原廠 Sport 可擴充側箱銀灰外殼（可一鍵拆除／安裝）。",
                  (-0.18, side_sign * 0.52, 0.18))

    bm_rib = bmesh.new()
    bm_sphere(bm_rib, (cx, cy - side_sign*0.032, cz), (0.205, 0.068, 0.138), segs=22, rings=14, rot=(0, -0.22, 0))
    for x_off in (-0.064, +0.064):
        bm_torus(bm_rib, (cx + x_off, cy + side_sign*0.012, cz + x_off*0.22), 0.126, 0.017, maj_seg=28, min_seg=10, axis='X')
    # Smooth curved horizontal wrap-around bumper bar hugging the outer shell!
    bump_pts = []
    for k in range(9):
        t = (k / 8.0) * 2.0 - 1.0  # -1..1
        bx = cx + t * 0.188
        bz = cz - 0.010 + t * 0.040
        by = cy + side_sign * (0.015 + 0.110 * math.sqrt(max(0.08, 1.0 - 0.82*t*t)))
        bump_pts.append((bx, by, bz))
    bm_tube(bm_rib, bump_pts, 0.022, segs=12, cap=True)
    # Top carry handle latch
    bm_box(bm_rib, (cx + 0.01, cy - side_sign*0.005, cz + 0.146), (0.16, 0.044, 0.026), rot=(0, -0.22, 0))
    finalize_mesh(f"{name_prefix}_Straps", bm_rib, "pannier_black", "pannier",
                  f"{label_zh}（黑色防撞條與扣帶）", "OEM 71 60",
                  "BMW Sport 側箱黑色雙直條護帶、弧形防撞樑與提把。",
                  (-0.18, side_sign * 0.58, 0.20), bevel_w=0.003)

build_sport_pannier(-1, "PANNIER_Right", "右側 BMW Sport 側箱")
build_sport_pannier(+1, "PANNIER_Left",  "左側 BMW Sport 側箱")

# ---------------------------------------------------------------------------
# 10. EXPORT BLEND + GLB + WEB BUNDLE
# ---------------------------------------------------------------------------
blend_path = os.path.join(OUT_DIR, "bmw_k1300r_exploded.blend")
glb_path   = os.path.join(OUT_DIR, "bmw_k1300r_exploded.glb")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
bpy.ops.export_scene.gltf(
    filepath=glb_path,
    export_format='GLB',
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT',
    export_apply=True,
    export_image_format='AUTO',
    export_yup=True,
)
print(f"[EXPORT] Saved {blend_path} & {glb_path} ({os.path.getsize(glb_path)/1024/1024:.2f} MB)")

# ---------------------------------------------------------------------------
# 11. DRAMATIC DARK AUTOMOTIVE STUDIO CYCLES RENDERS (FAST & HIGH CONTRAST!)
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
scene.view_settings.exposure = -0.35

# Dark dramatic showroom ambient
world = bpy.data.worlds.new("ShowroomWorld")
scene.world = world
world.use_nodes = True
wt = world.node_tree
wt.nodes.clear()
w_out = wt.nodes.new("ShaderNodeOutputWorld")
w_bg = wt.nodes.new("ShaderNodeBackground")
w_bg.inputs["Color"].default_value = (0.04, 0.048, 0.06, 1.0)
w_bg.inputs["Strength"].default_value = 0.55
wt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

bm_fl = bmesh.new()
bmesh.ops.create_grid(bm_fl, x_segments=1, y_segments=1, size=8.0, matrix=Matrix.Translation((0, 0, -0.002)))
fl_mesh = bpy.data.meshes.new("StudioFloor")
bm_fl.to_mesh(fl_mesh); bm_fl.free()
fl_obj = bpy.data.objects.new("StudioFloor", fl_mesh)
root_col.objects.link(fl_obj)
fl_obj.data.materials.append(make_pbr_mat("Mat_StudioFloor", (0.022, 0.025, 0.030, 1), metallic=0.05, roughness=0.22, coat=0.5))

def add_area_light(name, loc, target, energy, sx, sy, color=(1,1,1)):
    ld = bpy.data.lights.new(name, type='AREA')
    ld.energy, ld.shape, ld.size, ld.size_y, ld.color = energy, 'RECTANGLE', sx, sy, color
    lo = bpy.data.objects.new(name, ld)
    root_col.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

add_area_light("OverheadSoftbox", (0.2, -0.6, 2.7), (0.0, 0.0, 0.55), 320, 3.2, 0.9, (1.0, 0.98, 0.95))
add_area_light("RimCool",         (-2.1, 1.9, 1.6), (0.0, 0.0, 0.55), 240, 2.2, 0.9, (0.78, 0.88, 1.0))
add_area_light("FrontKey",        (2.3, -1.6, 1.1), (0.2, 0.0, 0.52), 180, 1.5, 0.8, (1.0, 0.96, 0.92))
add_area_light("LeftFill",        (-0.8, 2.3, 1.1), (0.0, 0.0, 0.52), 150, 2.0, 0.8, (0.90, 0.94, 1.0))

cam_data = bpy.data.cameras.new("StudioCam")
cam_obj = bpy.data.objects.new("StudioCam", cam_data)
root_col.objects.link(cam_obj)
scene.camera = cam_obj

def aim_cam(loc, target, lens=52):
    cam_data.lens = lens
    cam_obj.location = loc
    cam_obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

def set_state(panniers=False, explode=0.0, engine_only=False):
    for name, meta in PARTS_META.items():
        obj = bpy.data.objects.get(name)
        if not obj: continue
        is_p = (meta["group"] == "pannier")
        is_e = (meta["group"] == "engine")
        vis = is_e if engine_only else ((not is_p) or panniers)
        vec = meta["engine_explode"] if engine_only else meta["explode"]
        obj.hide_render = not vis
        obj.hide_viewport = not vis
        obj.location = Vector(vec) * explode
    fl_obj.hide_render = engine_only

# 1. Naked 3/4 front-right
set_state(panniers=False, explode=0.0)
aim_cam((2.25, -2.15, 1.04), (0.02, 0.0, 0.54), lens=54)
scene.render.filepath = os.path.join(RND_DIR, "render_01_naked_34.png")
bpy.ops.render.render(write_still=True)

# 2. Touring rear-right with BMW Sport Panniers ON
set_state(panniers=True, explode=0.0)
aim_cam((-2.15, -2.05, 1.06), (-0.12, 0.0, 0.58), lens=50)
scene.render.filepath = os.path.join(RND_DIR, "render_02_touring_panniers.png")
bpy.ops.render.render(write_still=True)

# 3. Left-rear 3/4 showing Paralever + Crisp K1300R Red Plate
set_state(panniers=False, explode=0.0)
aim_cam((-2.25, +1.85, 1.00), (-0.18, 0.0, 0.56), lens=52)
scene.render.filepath = os.path.join(RND_DIR, "render_03_left_rear_plate.png")
bpy.ops.render.render(write_still=True)

# 4. Full Bike Exploded View
set_state(panniers=True, explode=0.82)
aim_cam((2.75, -2.95, 1.48), (0.0, 0.0, 0.58), lens=44)
scene.render.filepath = os.path.join(RND_DIR, "render_04_exploded_full.png")
bpy.ops.render.render(write_still=True)

# 5. Isolated 55° Inline-4 Engine Exploded View (full framing!)
set_state(panniers=False, explode=0.88, engine_only=True)
aim_cam((1.65, -1.75, 1.05), (0.18, 0.0, 0.50), lens=44)
scene.render.filepath = os.path.join(RND_DIR, "render_05_exploded_engine.png")
bpy.ops.render.render(write_still=True)

print("POLISHED EXPORT & 5 RENDERS COMPLETE!")
