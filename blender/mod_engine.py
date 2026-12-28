"""
BMW K1300R V2 — 20-Part Museum-Grade 55-Degree Forward-Tilted 1,293cc Inline-4 Engine Module (Blender)

All 20 ENG_* parts share EO = (-0.02, 0.0, 0.39) and TILT_RAD = 55 deg so every internal
assembly nests cleanly inside the crankcase, cylinder block, and bridge frame at explode = 0,
and separates into a non-colliding radial multi-layer cutaway in both Full-Bike Exploded View
(`explode_vec`) and Isolated Engine Exploded View (`engine_explode_vec`).
"""

import math
import bmesh
from mathutils import Vector


def build_engine(H):
    """Build all 20 museum-grade explodable BMW K1300R Inline-4 engine parts (group_id='engine')."""

    finalize = H["finalize"]
    box = H["box"]
    cyl = H["cyl"]
    sphere = H["sphere"]
    torus = H["torus"]
    loft = H["loft"]
    tube = H["tube"]
    helix = H["helix"]
    disc = H["disc"]

    EO = Vector((-0.02, 0.0, 0.39))
    TILT_RAD = math.radians(55.0)
    TILT_DIR = Vector((math.sin(TILT_RAD), 0.0, math.cos(TILT_RAD)))     # (+0.81915, 0, +0.57358)
    TILT_PERP = Vector((-math.cos(TILT_RAD), 0.0, math.sin(TILT_RAD)))   # (-0.57358, 0, +0.81915)
    CYL_YS = (-0.112, -0.037, +0.037, +0.112)

    def eng_pt(s, p=0.0, y=0.0):
        """Point in 55-deg cylinder local coordinates: s along TILT_DIR, p along TILT_PERP, y lateral."""
        v = EO + TILT_DIR * s + TILT_PERP * p
        return (v.x, y, v.z)

    def add_gear_y(bm, center, pitch_r, teeth, thick, hub_r=0.0, segs=None):
        """Build a Y-axis toothed spur/helical gear using only cyl + radial tooth boxes."""
        cx, cy, cz = center
        tooth_h = max(0.0040, min(0.0072, pitch_r * 0.21))
        body_r = max(0.006, pitch_r - tooth_h * 0.45)
        h = thick * 0.5
        gsegs = segs if segs else max(14, min(28, teeth))
        cyl(bm, (cx, cy - h, cz), (cx, cy + h, cz), body_r, body_r, segs=gsegs)
        if hub_r > 0.0:
            cyl(bm, (cx, cy - h * 1.32, cz), (cx, cy + h * 1.32, cz), hub_r, hub_r, segs=max(10, gsegs // 2))
        circ = 2.0 * math.pi * pitch_r
        tooth_w = max(0.0020, (circ / teeth) * 0.43)
        for k in range(teeth):
            a = 2.0 * math.pi * k / teeth
            tx = cx + (body_r + tooth_h * 0.34) * math.cos(a)
            tz = cz + (body_r + tooth_h * 0.34) * math.sin(a)
            box(bm, (tx, cy, tz), (tooth_h, thick * 0.94, tooth_w), rot=(0.0, -a, 0.0))

    # =========================================================================
    # 1. ENG_Airbox — 進氣集氣空濾箱（雙前導進氣口 + 頂部濾芯蓋板）
    # =========================================================================
    bm = bmesh.new()
    # Lofted sculpted plenum chamber tapering cleanly under the fuel tank & inside frame spars
    ab_slices = [
        (-0.01, 0.662, 0.742, 0.088, 0.072),
        (+0.06, 0.658, 0.768, 0.114, 0.098),
        (+0.15, 0.660, 0.776, 0.116, 0.102),
        (+0.23, 0.672, 0.762, 0.104, 0.088),
        (+0.28, 0.688, 0.742, 0.082, 0.066),
    ]
    ab_secs = []
    for (x, zb, zt, wb, wt) in ab_slices:
        zm = (zb + zt) * 0.5
        ab_secs.append([
            (x, 0.0, zb), (x, wb * 0.80, zb + 0.008), (x, wb, zm), (x, wt, zt - 0.010),
            (x, wt * 0.5, zt), (x, 0.0, zt + 0.005), (x, -wt * 0.5, zt),
            (x, -wt, zt - 0.010), (x, -wb, zm), (x, -wb * 0.80, zb + 0.008),
        ])
    loft(bm, ab_secs, closed_loop=True, cap_ends=True)
    # Top recessed air-filter access lid + perimeter flange + 6 fasteners
    box(bm, (0.135, 0.0, 0.778), (0.175, 0.158, 0.014), rot=(0.0, 0.05, 0.0))
    box(bm, (0.135, 0.0, 0.786), (0.145, 0.125, 0.008), rot=(0.0, 0.05, 0.0))
    for lx in (0.062, 0.135, 0.208):
        for sy in (-1, 1):
            cyl(bm, (lx, sy * 0.070, 0.778), (lx, sy * 0.070, 0.794), 0.0045, 0.0045, segs=8)
    # Dual front ram-air intake snorkels sweeping forward toward cowl scoops
    for sy in (-1, 1):
        tube(bm, [
            (0.24, sy * 0.068, 0.715),
            (0.30, sy * 0.082, 0.722),
            (0.36, sy * 0.095, 0.732),
        ], [0.028, 0.025, 0.029], segs=12, cap=True)
        # Intake horn lip
        box(bm, (0.365, sy * 0.096, 0.733), (0.014, 0.062, 0.044), rot=(0.0, -0.15, sy * 0.18))
    # 4 lower velocity-stack exit collars mating with throttle bodies
    for cy in CYL_YS:
        cyl(bm, (0.125, cy, 0.648), (0.120, cy, 0.668), 0.026, 0.029, segs=14)
    finalize("ENG_Airbox", bm, "matte_dark_grey", "engine",
             "進氣集氣空濾箱與雙前導進氣口", "OEM 13 71",
             "位於油箱前方下側的高容量強制進氣集氣箱，具雙前導進氣管與頂部快拆空濾蓋板。",
             (0.06, 0.0, 0.46), (-0.04, 0.0, 0.50), bevel_w=0.004)

    # =========================================================================
    # 2. ENG_ThrottleBodies — 46mm 四連電子節氣門本體、四支噴油嘴與金屬燃油導軌
    # =========================================================================
    bm = bmesh.new()
    # Bridge smoothly from cylinder head intake ports (0.135, cy, 0.590) to airbox base (0.122, cy, 0.658)
    tb_bot_x, tb_bot_z = 0.136, 0.586
    tb_top_x, tb_top_z = 0.122, 0.654
    for cy in CYL_YS:
        # 46mm main machined throttle barrel
        cyl(bm, (tb_bot_x, cy, tb_bot_z), (tb_top_x, cy, tb_top_z), 0.023, 0.023, segs=18)
        # Flared top velocity stack bellmouth
        cyl(bm, (tb_top_x + 0.002, cy, tb_top_z - 0.006), (tb_top_x - 0.002, cy, tb_top_z + 0.014), 0.022, 0.030, segs=18)
        # Lower rubber-boot clamp collar
        cyl(bm, (tb_bot_x + 0.002, cy, tb_bot_z - 0.006), (tb_bot_x - 0.001, cy, tb_bot_z + 0.008), 0.0255, 0.0255, segs=16)
        # Internal brass/aluminum butterfly throttle disc (slightly cracked open for realism!)
        box(bm, (0.129, cy, 0.620), (0.036, 0.036, 0.003), rot=(0.0, 0.32, 0.0))
        # Individual angled fuel injector + top electrical connector cap
        inj_p1 = (0.106, cy, 0.602)
        inj_p2 = (0.082, cy, 0.638)
        cyl(bm, inj_p1, inj_p2, 0.0072, 0.0085, segs=10)
        box(bm, (0.078, cy, 0.642), (0.014, 0.012, 0.015), rot=(0.0, -0.45, 0.0))
        # Injector mounting boss on throttle body
        cyl(bm, (0.124, cy, 0.598), inj_p1, 0.009, 0.008, segs=10)
    # Shared throttle butterfly actuation shaft across all 4 barrels
    cyl(bm, (0.129, -0.155, 0.620), (0.129, +0.155, 0.620), 0.005, 0.005, segs=10)
    # Left-side TPS (Throttle Position Sensor) & Right-side idle stepper motor housing
    cyl(bm, (0.129, +0.148, 0.620), (0.129, +0.168, 0.620), 0.016, 0.014, segs=14)
    box(bm, (0.129, -0.156, 0.624), (0.034, 0.022, 0.034), rot=(0.0, -0.2, 0.0))
    # Rear stiffening tie-bar linking the 4 throttle bodies
    box(bm, (0.152, 0.0, 0.618), (0.010, 0.270, 0.016), rot=(0.0, -0.20, 0.0))
    # CNC billet aluminum fuel rail feeding all 4 injectors + pressure regulator dome + supply banjo
    cyl(bm, (0.080, -0.142, 0.640), (0.080, +0.142, 0.640), 0.010, 0.010, segs=14)
    box(bm, (0.080, 0.0, 0.640), (0.016, 0.268, 0.016))
    cyl(bm, (0.080, -0.142, 0.640), (0.080, -0.162, 0.640), 0.015, 0.012, segs=14)  # FPR dome
    cyl(bm, (0.080, +0.142, 0.640), (0.062, +0.155, 0.630), 0.006, 0.006, segs=10)  # Supply line fitting
    finalize("ENG_ThrottleBodies", bm, "alu_bright", "engine",
             "46mm 四連電子節氣門、噴油嘴與燃油導軌", "OEM 13 54",
             "大口徑 46mm 四連節氣門本體、內置蝴蝶閥、四支霧化噴油嘴與 CNC 金屬燃油導軌。",
             (0.08, 0.0, 0.28), (0.04, 0.0, 0.32))

    # =========================================================================
    # 3. ENG_IgnitionCoils — 4 支直立式火星塞點火考耳（Stick Coils）＋白陶瓷火星塞
    # =========================================================================
    bm = bmesh.new()
    for cy in CYL_YS:
        # Aligned strictly along 55-deg cylinder centerline (s = 0.262 .. 0.392)
        p_elec = eng_pt(0.256, 0.0, cy)
        p_thrd = eng_pt(0.278, 0.0, cy)
        p_hex  = eng_pt(0.292, 0.0, cy)
        p_ins1 = eng_pt(0.318, 0.0, cy)
        p_boot = eng_pt(0.368, 0.0, cy)
        p_cap  = eng_pt(0.388, 0.0, cy)
        # Spark plug ground electrode tip + center electrode
        cyl(bm, p_elec, p_thrd, 0.0055, 0.0062, segs=10)
        box(bm, eng_pt(0.254, 0.003, cy), (0.006, 0.0025, 0.004), rot=(0.0, TILT_RAD, 0.0))
        # Spark plug hex shell (6-sided wrench flat)
        cyl(bm, p_thrd, p_hex, 0.0090, 0.0090, segs=6)
        # Ribbed ceramic insulator section
        cyl(bm, p_hex, p_ins1, 0.0064, 0.0064, segs=12)
        for rs in (0.298, 0.305, 0.312):
            cyl(bm, eng_pt(rs - 0.002, 0.0, cy), eng_pt(rs + 0.002, 0.0, cy), 0.0076, 0.0076, segs=12)
        # Stick ignition coil slender barrel + sealing grommet flange
        cyl(bm, p_ins1, p_boot, 0.0095, 0.0110, segs=14)
        cyl(bm, eng_pt(0.352, 0.0, cy), eng_pt(0.362, 0.0, cy), 0.0165, 0.0155, segs=16)
        # Top ignition coil cap & angled harness plug socket
        cyl(bm, p_boot, p_cap, 0.0135, 0.0125, segs=14)
        box(bm, eng_pt(0.382, +0.018, cy), (0.024, 0.016, 0.014), rot=(0.0, TILT_RAD, 0.0))
    finalize("ENG_IgnitionCoils", bm, "ignition_red", "engine",
             "4 支直立式點火考耳（Stick Coils）與火星塞", "OEM 12 13",
             "直接插置於汽缸蓋中央套筒孔的 4 支獨立筆型高壓點火考耳與高熱值火星塞。",
             (0.52, 0.0, 0.38), (0.86, 0.0, 0.64))

    # =========================================================================
    # 4. ENG_ValveCover — 鎂合金汽缸蓋（鳥仔蓋，含 4 火星塞套筒孔與螺栓凸台）
    # =========================================================================
    bm = bmesh.new()
    # Sculpted twin-hump DOHC magnesium valve cover profile lofted along Y (-0.168 .. +0.168)
    vc_ys = (-0.168, -0.152, -0.080, 0.0, +0.080, +0.152, +0.168)
    vc_secs = []
    for yi, vy in enumerate(vc_ys):
        taper = 0.86 if yi in (0, 6) else 1.0
        # Cross-section in (p, s) plane showing two cam domes + recessed center spark plug valley
        prof = [
            (-0.074 * taper, 0.312),
            (-0.072 * taper, 0.338),
            (-0.044 * taper, 0.352),
            (-0.018 * taper, 0.346),
            (0.0,            0.336),  # Recessed central spark-plug valley
            (+0.018 * taper, 0.346),
            (+0.044 * taper, 0.352),
            (+0.072 * taper, 0.338),
            (+0.074 * taper, 0.312),
        ]
        vc_secs.append([eng_pt(s, p, vy) for (p, s) in prof])
    loft(bm, vc_secs, closed_loop=True, cap_ends=True)
    # 4 raised spark-plug tube wells along center valley
    for cy in CYL_YS:
        cyl(bm, eng_pt(0.326, 0.0, cy), eng_pt(0.355, 0.0, cy), 0.0185, 0.0170, segs=16)
    # 10 perimeter cast bolt bosses + flange bolt heads
    for by in (-0.155, -0.078, 0.0, +0.078, +0.155):
        for bp in (-0.068, +0.068):
            cyl(bm, eng_pt(0.314, bp, by), eng_pt(0.346, bp, by), 0.0075, 0.0065, segs=10)
            cyl(bm, eng_pt(0.346, bp, by), eng_pt(0.353, bp, by), 0.0048, 0.0048, segs=6)
    # Crankcase breather / cam-sensor boss on left side (+Y)
    cyl(bm, eng_pt(0.334, +0.035, +0.155), eng_pt(0.334, +0.035, +0.184), 0.012, 0.011, segs=12)
    cyl(bm, eng_pt(0.345, +0.040, +0.125), eng_pt(0.362, +0.040, +0.125), 0.013, 0.011, segs=12)
    finalize("ENG_ValveCover", bm, "engine_black", "engine",
             "鎂合金 DOHC 汽缸蓋（鳥仔蓋）", "OEM 11 12",
             "雙凸峰輕量化鎂合金壓鑄汽缸蓋，含 4 組火星塞套筒孔與 10 處強化螺栓凸台。",
             (0.42, 0.0, 0.29), (0.70, 0.0, 0.51))

    # =========================================================================
    # 5. ENG_Camshafts — DOHC 雙頂置凸輪軸（16 青銅凸輪桃子 + 雙正時鏈輪 + 鏈條導板）
    # =========================================================================
    bm = bmesh.new()
    # Intake (+0.037 * TILT_PERP) & Exhaust (-0.037 * TILT_PERP) camshafts at s = 0.298
    cam_phases = (0.0, math.pi * 0.5, math.pi * 1.5, math.pi)  # 1-3-4-2 firing phase spread
    sprocket_centers = []
    for shaft_idx, p_off in enumerate((-0.037, +0.037)):
        c_l = eng_pt(0.298, p_off, +0.162)
        c_r = eng_pt(0.298, p_off, -0.168)
        cyl(bm, c_r, c_l, 0.0105, 0.0105, segs=14)
        # 5 machined bearing journal collars
        for jy in (-0.148, -0.075, 0.0, +0.075, +0.148):
            cyl(bm, eng_pt(0.298, p_off, jy - 0.007), eng_pt(0.298, p_off, jy + 0.007), 0.0138, 0.0138, segs=14)
        # 8 cam lobes per shaft (16 lobes total!) with eccentric egg nose oriented per firing order
        for cyl_i, cy in enumerate(CYL_YS):
            ang = cam_phases[cyl_i] + (0.65 if shaft_idx == 1 else -0.65)
            nx = math.cos(ang)
            nz = math.sin(ang)
            for dy in (-0.014, +0.014):
                ly = cy + dy
                base_c = eng_pt(0.298, p_off, ly)
                # Base circle + eccentric lobe nose
                cyl(bm, (base_c[0], ly - 0.0045, base_c[2]), (base_c[0], ly + 0.0045, base_c[2]), 0.0145, 0.0145, segs=14)
                nose_c = (base_c[0] + nx * 0.0095, ly, base_c[2] + nz * 0.0095)
                cyl(bm, (nose_c[0], ly - 0.0042, nose_c[2]), (nose_c[0], ly + 0.0042, nose_c[2]), 0.0095, 0.0095, segs=12)
                box(bm, (base_c[0] + nx * 0.005, ly, base_c[2] + nz * 0.005), (0.014, 0.0082, 0.016), rot=(0.0, -ang, 0.0))
        # Toothed timing sprocket on right end (y = -0.160)
        sp_c = eng_pt(0.298, p_off, -0.160)
        sprocket_centers.append(sp_c)
        add_gear_y(bm, sp_c, pitch_r=0.0255, teeth=16, thick=0.009, hub_r=0.013, segs=16)
    # Upper timing chain loop wrapping both cam sprockets + compact curved guide/tensioner blades (s = 0.238..0.325)
    sp_ex, sp_in = sprocket_centers[0], sprocket_centers[1]
    # Top timing chain bridge between exhaust and intake cam sprockets
    tube(bm, [
        eng_pt(0.322, -0.042, -0.160),
        eng_pt(0.324,  0.000, -0.160),
        eng_pt(0.322, +0.042, -0.160),
    ], 0.0042, segs=8, cap=True)
    # Front (exhaust-side) & rear (intake-side) chain wraps + bottom loop return
    tube(bm, [
        eng_pt(0.320, -0.045, -0.160),
        eng_pt(0.296, -0.062, -0.160),
        eng_pt(0.244, -0.042, -0.160),
    ], 0.0042, segs=8, cap=True)
    tube(bm, [
        eng_pt(0.320, +0.045, -0.160),
        eng_pt(0.296, +0.062, -0.160),
        eng_pt(0.244, +0.042, -0.160),
    ], 0.0042, segs=8, cap=True)
    # Compact upper chain guide & hydraulic tensioner blades flanking the cam tunnel
    box(bm, eng_pt(0.270, -0.066, -0.160), (0.009, 0.013, 0.056), rot=(0.0, TILT_RAD, 0.0))
    box(bm, eng_pt(0.270, +0.066, -0.160), (0.009, 0.013, 0.056), rot=(0.0, TILT_RAD, 0.0))
    box(bm, eng_pt(0.330,  0.000, -0.160), (0.068, 0.013, 0.008), rot=(0.0, TILT_RAD, 0.0))
    finalize("ENG_Camshafts", bm, "engine_bronze", "engine",
             "DOHC 雙頂置凸輪軸、16 凸輪桃子與正時鏈條組", "OEM 11 31",
             "高轉速進／排氣雙頂置凸輪軸、16 顆青銅凸輪桃子、雙正時鏈輪與正時鏈條導板。",
             (0.35, 0.0, 0.23), (0.58, 0.0, 0.42))

    # =========================================================================
    # 6. ENG_CylinderHead — 16 汽門 DOHC 汽缸頭本體（4 進氣口 + 4 排氣口 + 散熱肋）
    # =========================================================================
    bm = bmesh.new()
    # Main 55-deg cast aluminum cylinder head body (s = 0.200 .. 0.282)
    box(bm, eng_pt(0.241, 0.0, 0.0), (0.146, 0.318, 0.082), rot=(0.0, TILT_RAD, 0.0))
    # Upper cam-gallery side walls (perimeter rim around valve deck)
    for p_wall in (-0.068, +0.068):
        box(bm, eng_pt(0.292, p_wall, 0.0), (0.014, 0.320, 0.024), rot=(0.0, TILT_RAD, 0.0))
    for y_wall in (-0.154, +0.154):
        box(bm, eng_pt(0.292, 0.0, y_wall), (0.146, 0.014, 0.024), rot=(0.0, TILT_RAD, 0.0))
    # 5 transverse cam bearing bridges
    for jy in (-0.148, -0.075, 0.0, +0.075, +0.148):
        box(bm, eng_pt(0.285, 0.0, jy), (0.132, 0.012, 0.018), rot=(0.0, TILT_RAD, 0.0))
    # Right-side cam-chain tunnel extension
    box(bm, eng_pt(0.244, 0.0, -0.160), (0.115, 0.026, 0.088), rot=(0.0, TILT_RAD, 0.0))
    # 4 Intake ports (+TILT_PERP), 4 Exhaust port stubs & flanges (-TILT_PERP), and 16 Valve Retainers!
    for cy in CYL_YS:
        # Intake runner port rising rear-up toward throttle body
        p_in0 = eng_pt(0.242, +0.064, cy)
        p_in1 = (0.136, cy, 0.586)
        cyl(bm, p_in0, p_in1, 0.022, 0.023, segs=14)
        # Exhaust port stub exiting front-down to mate with 4-into-1 headers at (0.24, cy, 0.435)
        p_ex0 = eng_pt(0.238, -0.064, cy)
        p_ex1 = eng_pt(0.238, -0.102, cy)
        cyl(bm, p_ex0, p_ex1, 0.020, 0.021, segs=14)
        # Exhaust mounting flange oval & twin studs
        box(bm, eng_pt(0.238, -0.095, cy), (0.009, 0.056, 0.036), rot=(0.0, TILT_RAD, 0.0))
        # 4 Valves per cylinder (2 intake + 2 exhaust = 16 valves!) visible on top deck
        for vp in (-0.034, +0.034):
            for vdy in (-0.014, +0.014):
                cyl(bm, eng_pt(0.272, vp, cy + vdy), eng_pt(0.289, vp, cy + vdy), 0.011, 0.0095, segs=10)
                cyl(bm, eng_pt(0.289, vp, cy + vdy), eng_pt(0.295, vp, cy + vdy), 0.005, 0.005, segs=8)
    # Exterior side cooling ribs (left + right)
    for rs in (0.215, 0.235, 0.255, 0.274):
        box(bm, eng_pt(rs, 0.0, 0.0), (0.152, 0.328, 0.0055), rot=(0.0, TILT_RAD, 0.0))
    finalize("ENG_CylinderHead", bm, "engine_black", "engine",
             "16 汽門 DOHC 汽缸頭本體", "OEM 11 12",
             "高流量指形搖臂 16 汽門汽缸頭，具備四進四排獨立氣道、16 組汽門彈簧座與散熱加強肋。",
             (0.29, 0.0, 0.17), (0.46, 0.0, 0.33))

    # =========================================================================
    # 7. ENG_Pistons_Conrods — 4 顆 80mm 鍛造鋁活塞（含環槽與活塞銷）＋ 4 支工字鍛造連桿
    #    1-4 上死點（TDC）、2-3 下死點（BDC）!
    # =========================================================================
    bm = bmesh.new()
    for idx, cy in enumerate(CYL_YS):
        is_tdc = idx in (0, 3)
        s_pin_crank = +0.029 if is_tdc else -0.029
        s_wrist = 0.147 if is_tdc else 0.089
        p_crank = eng_pt(s_pin_crank, 0.0, cy)
        p_wrist = eng_pt(s_wrist, 0.0, cy)

        # --- Forged I-Beam Connecting Rod ---
        # Big-end split bearing housing + 2 rod cap bolts
        cyl(bm, (p_crank[0], cy - 0.011, p_crank[2]), (p_crank[0], cy + 0.011, p_crank[2]), 0.023, 0.023, segs=16)
        for bp in (-0.021, +0.021):
            cyl(bm, eng_pt(s_pin_crank - 0.016, bp, cy), eng_pt(s_pin_crank + 0.014, bp, cy), 0.0042, 0.0042, segs=8)
        # Genuine I-beam forged shank: central thin web + twin thick front/rear flanges
        s_mid = (s_pin_crank + s_wrist) * 0.5
        rod_len = (s_wrist - s_pin_crank) - 0.024
        box(bm, eng_pt(s_mid, 0.0, cy), (0.016, 0.0055, rod_len), rot=(0.0, TILT_RAD, 0.0))
        box(bm, eng_pt(s_mid, -0.007, cy), (0.0055, 0.013, rod_len), rot=(0.0, TILT_RAD, 0.0))
        box(bm, eng_pt(s_mid, +0.007, cy), (0.0055, 0.013, rod_len), rot=(0.0, TILT_RAD, 0.0))
        # Small-end eye
        cyl(bm, (p_wrist[0], cy - 0.010, p_wrist[2]), (p_wrist[0], cy + 0.010, p_wrist[2]), 0.012, 0.012, segs=12)

        # --- 80mm-Proportion Forged Aluminum Slipper Piston ---
        # Wrist pin (gudgeon pin) spanning piston bosses
        cyl(bm, (p_wrist[0], cy - 0.026, p_wrist[2]), (p_wrist[0], cy + 0.026, p_wrist[2]), 0.0075, 0.0075, segs=12)
        # Slipper skirt lower body (s_wrist - 0.020 .. s_wrist + 0.006)
        cyl(bm, eng_pt(s_wrist - 0.019, 0.0, cy), eng_pt(s_wrist + 0.005, 0.0, cy), 0.0305, 0.0315, segs=18)
        # Crown core with 3 recessed piston ring grooves (2 compression + 1 oil control ring)
        cyl(bm, eng_pt(s_wrist + 0.005, 0.0, cy), eng_pt(s_wrist + 0.025, 0.0, cy), 0.0298, 0.0298, segs=18)
        for rs in (0.0085, 0.0145, 0.0205):
            cyl(bm, eng_pt(s_wrist + rs - 0.0014, 0.0, cy), eng_pt(s_wrist + rs + 0.0014, 0.0, cy), 0.0326, 0.0326, segs=20)
        # Slight domed high-compression crown cap (13.0:1 CR!)
        cyl(bm, eng_pt(s_wrist + 0.024, 0.0, cy), eng_pt(s_wrist + 0.0275, 0.0, cy), 0.0315, 0.025, segs=18)
    finalize("ENG_Pistons_Conrods", bm, "engine_steel", "engine",
             "四缸 80mm 鍛造鋁活塞與工字連桿組（1-4上死點 / 2-3下死點）", "OEM 11 25",
             "輕量化短裙鍛造活塞（含兩道壓縮環、一道刮油環與中空活塞銷）搭配工字斷面鍛造連桿。",
             (0.13, 0.0, 0.06), (0.14, 0.0, 0.10))

    # =========================================================================
    # 8. ENG_CylinderBlock — 前傾 55° 水冷直列四缸汽缸體（四連圓筒缸體＋水套散熱筋）
    # =========================================================================
    bm = bmesh.new()
    # Main water-jacket outer casting (s = 0.070 .. 0.198)
    box(bm, eng_pt(0.134, 0.0, 0.0), (0.118, 0.304, 0.126), rot=(0.0, TILT_RAD, 0.0))
    # 4 Siamese water-cooled cylinder barrels protruding subtly for sculpted bore definition
    for cy in CYL_YS:
        cyl(bm, eng_pt(0.068, 0.0, cy), eng_pt(0.200, 0.0, cy), 0.0395, 0.0395, segs=20)
    # 6 crisp exterior horizontal casting cooling/stiffening ribs (visible in ref photos!)
    for rs in (0.084, 0.103, 0.122, 0.141, 0.160, 0.179):
        box(bm, eng_pt(rs, 0.0, 0.0), (0.126, 0.312, 0.0055), rot=(0.0, TILT_RAD, 0.0))
    # Right-side cam chain tunnel housing
    box(bm, eng_pt(0.134, 0.0, -0.158), (0.104, 0.024, 0.128), rot=(0.0, TILT_RAD, 0.0))
    # Top head-gasket deck flange + 10 perimeter stud bosses
    box(bm, eng_pt(0.196, 0.0, 0.0), (0.130, 0.316, 0.010), rot=(0.0, TILT_RAD, 0.0))
    for sy_b in (-0.148, -0.074, 0.0, +0.074, +0.148):
        for bp in (-0.058, +0.058):
            cyl(bm, eng_pt(0.074, bp, sy_b), eng_pt(0.200, bp, sy_b), 0.0065, 0.0065, segs=8)
    # Left-side coolant gallery inlet spigot
    cyl(bm, eng_pt(0.125, -0.020, +0.148), eng_pt(0.125, -0.020, +0.176), 0.015, 0.014, segs=12)
    finalize("ENG_CylinderBlock", bm, "engine_black", "engine",
             "前傾 55° 水冷直列四缸汽缸體 (1,293cc)", "OEM 11 11",
             "BMW K1300R 標誌性前傾 55 度低重心四連缸體、整體水套散熱筋與右側正時鏈條室。",
             (0.21, 0.0, 0.10), (0.31, 0.0, 0.22))

    # =========================================================================
    # 9. ENG_Crankshaft — 1-3-4-2 點火順序鍛造配重曲軸（主軸頸、8配重塊、4連桿軸頸+初級大齒輪）
    # =========================================================================
    bm = bmesh.new()
    # Main shaft centerline along Y at EO = (-0.02, y, 0.39)
    cyl(bm, (EO.x, -0.172, EO.z), (EO.x, +0.165, EO.z), 0.018, 0.018, segs=18)
    # 5 hardened main bearing journals
    for jy in (-0.142, -0.075, 0.0, +0.075, +0.142):
        cyl(bm, (EO.x, jy - 0.008, EO.z), (EO.x, jy + 0.008, EO.z), 0.0225, 0.0225, segs=16)
    # 4 crankpins (1-4 at +TILT_DIR, 2-3 at -TILT_DIR) + 8 sculpted forged counterweights!
    for idx, cy in enumerate(CYL_YS):
        throw_sign = 1.0 if idx in (0, 3) else -1.0
        pin_c = eng_pt(0.029 * throw_sign, 0.0, cy)
        # Crankpin journal
        cyl(bm, (pin_c[0], cy - 0.015, pin_c[2]), (pin_c[0], cy + 0.015, pin_c[2]), 0.0155, 0.0155, segs=14)
        # Pair of asymmetrical counterweight webs flanking each crankpin
        for wy in (cy - 0.020, cy + 0.020):
            # Crank web cheek connecting main journal to crankpin
            web_mid = eng_pt(0.014 * throw_sign, 0.0, wy)
            box(bm, web_mid, (0.032, 0.011, 0.044), rot=(0.0, TILT_RAD, 0.0))
            # Heavy counter-balancing lobe opposite the crankpin throw
            cw_c = eng_pt(-0.022 * throw_sign, 0.0, wy)
            cyl(bm, (cw_c[0], wy - 0.006, cw_c[2]), (cw_c[0], wy + 0.006, cw_c[2]), 0.036, 0.036, segs=16)
            box(bm, eng_pt(-0.016 * throw_sign, 0.0, wy), (0.056, 0.0115, 0.032), rot=(0.0, TILT_RAD, 0.0))
    # Right-side primary drive helical/spur gear (drives clutch basket!)
    add_gear_y(bm, (EO.x, -0.148, EO.z), pitch_r=0.040, teeth=18, thick=0.014, hub_r=0.022, segs=18)
    # Far-right timing chain drive sprocket (y = -0.162)
    add_gear_y(bm, (EO.x, -0.163, EO.z), pitch_r=0.018, teeth=10, thick=0.008, hub_r=0.012, segs=12)
    # Left-side tapered alternator rotor snout
    cyl(bm, (EO.x, +0.155, EO.z), (EO.x, +0.176, EO.z), 0.017, 0.011, segs=14)
    finalize("ENG_Crankshaft", bm, "engine_steel", "engine",
             "1-3-4-2 點火順序鍛造配重曲軸組", "OEM 11 21",
             "全鍛造高剛性 180° 平曲軸，具備 5 主軸頸、8 片非對稱配重塊、4 連桿軸頸與右側初級傳動齒輪。",
             (0.0, 0.0, -0.22), (0.04, 0.0, -0.20))

    # =========================================================================
    # 10. ENG_Gearbox_Cassette — BMW K1300 經典 6 速卡匣式變速箱雙軸齒輪組
    #     （輸入軸 + 輸出軸共 12 片獨立齒輪 + 撥叉軸與撥叉，向後上方優雅抽出！）
    # =========================================================================
    bm = bmesh.new()
    in_x, in_z = -0.125, 0.435
    out_x, out_z = -0.195, 0.380
    drum_x, drum_z = -0.158, 0.328

    # Right-side cassette carrier flange plate (removable cassette end-plate!)
    box(bm, (-0.160, -0.124, 0.398), (0.142, 0.012, 0.132), rot=(0.0, 0.18, 0.0))
    cyl(bm, (in_x, -0.134, in_z), (in_x, -0.116, in_z), 0.024, 0.024, segs=16)
    cyl(bm, (out_x, -0.134, out_z), (out_x, -0.116, out_z), 0.026, 0.026, segs=16)
    # Input shaft & Output shaft
    cyl(bm, (in_x, -0.145, in_z), (in_x, +0.115, in_z), 0.0115, 0.0115, segs=14)
    cyl(bm, (out_x, -0.128, out_z), (out_x, +0.138, out_z), 0.0125, 0.0125, segs=14)

    # 6 stepped meshing gear pairs (12 individual toothed gears!) across y = -0.095 .. +0.088
    gear_ys = (-0.094, -0.058, -0.022, +0.014, +0.050, +0.086)
    in_radii  = (0.021, 0.025, 0.028, 0.031, 0.034, 0.037)
    out_radii = (0.044, 0.040, 0.037, 0.034, 0.031, 0.028)
    in_teeth  = (10, 11, 12, 13, 14, 15)
    out_teeth = (17, 16, 15, 14, 13, 12)
    for k in range(6):
        gy = gear_ys[k]
        add_gear_y(bm, (in_x, gy, in_z), pitch_r=in_radii[k], teeth=in_teeth[k], thick=0.015, hub_r=0.014, segs=14)
        add_gear_y(bm, (out_x, gy, out_z), pitch_r=out_radii[k], teeth=out_teeth[k], thick=0.015, hub_r=0.015, segs=14)

    # Left-side bevel final-drive output gear feeding the Paralever shaft drive
    cyl(bm, (out_x, +0.115, out_z), (out_x, +0.142, out_z), 0.026, 0.018, segs=16)

    # Shift drum, selector rail & 3 shift forks engaging sliding dog collars
    cyl(bm, (drum_x, -0.115, drum_z), (drum_x, +0.105, drum_z), 0.015, 0.015, segs=14)
    cyl(bm, (drum_x - 0.022, -0.115, drum_z + 0.028), (drum_x - 0.022, +0.105, drum_z + 0.028), 0.0055, 0.0055, segs=10)
    for fy in (-0.076, -0.004, +0.068):
        # Selector fork arm bridging from shift drum up to gear shafts
        box(bm, (drum_x - 0.010, fy, drum_z + 0.034), (0.048, 0.007, 0.056), rot=(0.0, 0.35, 0.0))
        cyl(bm, (drum_x, fy - 0.006, drum_z), (drum_x, fy + 0.006, drum_z), 0.019, 0.019, segs=12)
    finalize("ENG_Gearbox_Cassette", bm, "engine_steel", "engine",
             "6 速卡匣式變速箱雙軸齒輪組（12 齒輪＋撥叉軸）", "OEM 23 00",
             "BMW K1300 賽車級可抽換 6 速卡匣式變速箱，含輸入／輸出雙軸 12 片密齒比齒輪、變速鼓與 3 支撥叉。",
             (-0.28, 0.0, 0.14), (-0.34, 0.0, 0.20))

    # =========================================================================
    # 11. ENG_ClutchBasket_Plates — 多片濕式離合器碗公、壓板、6 根彈簧與多片摩擦片/鋼片
    # =========================================================================
    bm = bmesh.new()
    cl_x, cl_z = -0.120, 0.385
    # Primary-driven outer ring gear on back of clutch basket (meshes with crank primary gear)
    add_gear_y(bm, (cl_x, -0.146, cl_z), pitch_r=0.086, teeth=26, thick=0.011, hub_r=0.032, segs=24)
    # Slotted aluminum clutch basket backplate + 12 circumferential basket fingers
    cyl(bm, (cl_x, -0.152, cl_z), (cl_x, -0.158, cl_z), 0.082, 0.082, segs=24)
    for k in range(12):
        a = 2.0 * math.pi * k / 12
        fx = cl_x + 0.079 * math.cos(a)
        fz = cl_z + 0.079 * math.sin(a)
        box(bm, (fx, -0.172, fz), (0.008, 0.032, 0.019), rot=(0.0, -a, 0.0))
    # Inner splined clutch hub + central pushrod bore
    cyl(bm, (cl_x, -0.154, cl_z), (cl_x, -0.184, cl_z), 0.032, 0.030, segs=18)
    cyl(bm, (cl_x, -0.184, cl_z), (cl_x, -0.194, cl_z), 0.012, 0.012, segs=14)
    # Multi-plate wet clutch pack (5 staggered friction + steel separator plates!)
    for idx, py in enumerate((-0.158, -0.163, -0.168, -0.173, -0.178)):
        pr = 0.074 if idx % 2 == 0 else 0.068
        cyl(bm, (cl_x, py - 0.0018, cl_z), (cl_x, py + 0.0018, cl_z), pr, pr, segs=22)
    # Outer pressure plate with 6 raised spring towers + 6 helical clutch springs!
    cyl(bm, (cl_x, -0.183, cl_z), (cl_x, -0.189, cl_z), 0.073, 0.068, segs=24)
    for k in range(6):
        a = 2.0 * math.pi * k / 6 + 0.25
        sx = cl_x + 0.044 * math.cos(a)
        sz = cl_z + 0.044 * math.sin(a)
        # Spring guide boss + coil spring + retainer bolt cap
        cyl(bm, (sx, -0.178, sz), (sx, -0.198, sz), 0.0055, 0.0055, segs=8)
        helix(bm, (sx, -0.184, sz), (sx, -0.200, sz), coil_r=0.0095, wire_r=0.0020, turns=4, steps_per_turn=8)
        cyl(bm, (sx, -0.199, sz), (sx, -0.204, sz), 0.0105, 0.0095, segs=10)
    finalize("ENG_ClutchBasket_Plates", bm, "clutch_friction", "engine",
             "多片濕式離合器碗公、壓板、6 彈簧與摩擦片組", "OEM 21 21",
             "高扭力多片濕式離合器總成，含 12 爪開槽碗公、26 齒初級被動齒盤、5 層交錯摩擦/鋼片與 6 根螺旋壓簧。",
             (-0.04, -0.24, -0.02), (-0.02, -0.24, 0.0))

    # =========================================================================
    # 12. ENG_ClutchCover — 右側全黑圓形離合器外蓋（10 顆外露螺栓＋中央油壓釋放蓋）
    # =========================================================================
    bm = bmesh.new()
    # Main circular clutch cover shell (matches detail_frame_engine.jpg!)
    cyl(bm, (-0.120, -0.140, 0.385), (-0.120, -0.194, 0.385), 0.114, 0.100, segs=32)
    # Raised outer flange lip
    torus(bm, (-0.120, -0.146, 0.385), 0.108, 0.009, maj_seg=32, min_seg=10, axis='Y')
    # Central hydraulic clutch release dome + diagonal braided hydraulic fitting boss
    cyl(bm, (-0.120, -0.192, 0.385), (-0.120, -0.208, 0.385), 0.048, 0.042, segs=22)
    cyl(bm, (-0.120, -0.206, 0.385), (-0.120, -0.214, 0.385), 0.018, 0.016, segs=14)
    cyl(bm, (-0.105, -0.202, 0.398), (-0.045, -0.195, 0.435), 0.006, 0.006, segs=10)
    # Forward-lower balancer/idler circular cover lobe
    cyl(bm, (0.040, -0.140, 0.325), (0.040, -0.184, 0.325), 0.064, 0.056, segs=24)
    cyl(bm, (0.040, -0.182, 0.325), (0.040, -0.190, 0.325), 0.022, 0.020, segs=14)
    # 10 exposed perimeter stainless-style bolts around clutch cover + 4 on forward lobe
    for k in range(10):
        a = 2.0 * math.pi * k / 10
        bx = -0.120 + 0.103 * math.cos(a)
        bz = 0.385 + 0.103 * math.sin(a)
        cyl(bm, (bx, -0.182, bz), (bx, -0.204, bz), 0.0052, 0.0052, segs=8)
    for k in range(4):
        a = 2.0 * math.pi * k / 4 + 0.4
        bx = 0.040 + 0.056 * math.cos(a)
        bz = 0.325 + 0.056 * math.sin(a)
        cyl(bm, (bx, -0.176, bz), (bx, -0.191, bz), 0.0045, 0.0045, segs=8)
    # 3 subtle radial stiffening ribs on outer dome
    for a in (0.4, 2.5, 4.6):
        rx = -0.120 + 0.068 * math.cos(a)
        rz = 0.385 + 0.068 * math.sin(a)
        box(bm, (rx, -0.195, rz), (0.048, 0.008, 0.008), rot=(0.0, -a, 0.0))
    finalize("ENG_ClutchCover", bm, "engine_black", "engine",
             "右側全黑圓形離合器外蓋（含 10 螺栓與油壓釋放蓋）", "OEM 11 14",
             "實車全黑壓鑄鋁離合器外蓋，配備 10 顆外露法蘭螺栓、中央油壓釋放蓋與前下平衡軸護蓋。",
             (-0.06, -0.42, -0.04), (-0.02, -0.46, 0.0))

    # =========================================================================
    # 13. ENG_WaterPump — 左側冷卻水幫浦殼體、多葉片金屬葉輪與冷卻水管接頭
    # =========================================================================
    bm = bmesh.new()
    wp_x, wp_y, wp_z = 0.055, +0.162, 0.338
    # Volute pump housing + outer bolt flange + 5 perimeter bolts
    cyl(bm, (wp_x, wp_y - 0.008, wp_z), (wp_x, wp_y + 0.022, wp_z), 0.050, 0.044, segs=22)
    torus(bm, (wp_x, wp_y + 0.005, wp_z), 0.047, 0.008, maj_seg=22, min_seg=8, axis='Y')
    for k in range(5):
        a = 2.0 * math.pi * k / 5
        bx = wp_x + 0.048 * math.cos(a)
        bz = wp_z + 0.048 * math.sin(a)
        cyl(bm, (bx, wp_y, bz), (bx, wp_y + 0.025, bz), 0.0042, 0.0042, segs=8)
    # 6-blade metal centrifugal impeller exposed on inner (-Y) face (visible when exploded!)
    cyl(bm, (wp_x, wp_y - 0.028, wp_z), (wp_x, wp_y - 0.005, wp_z), 0.011, 0.011, segs=12)  # Drive shaft
    cyl(bm, (wp_x, wp_y - 0.016, wp_z), (wp_x, wp_y - 0.010, wp_z), 0.036, 0.036, segs=18)  # Impeller backing disc
    for k in range(6):
        a = 2.0 * math.pi * k / 6
        ix = wp_x + 0.021 * math.cos(a)
        iz = wp_z + 0.021 * math.sin(a)
        box(bm, (ix, wp_y - 0.022, iz), (0.026, 0.012, 0.0045), rot=(0.0, -(a + 0.32), 0.0))
    # Thermostat neck + upper curved coolant manifold pipe (clears Wunderlich slider at z=0.48!)
    cyl(bm, (wp_x + 0.010, wp_y + 0.005, wp_z + 0.040), (wp_x + 0.020, wp_y + 0.008, wp_z + 0.068), 0.019, 0.016, segs=14)
    tube(bm, [
        (wp_x + 0.020, wp_y + 0.006, wp_z + 0.048),
        (0.155, +0.168, 0.392),
        (0.265, +0.160, 0.422),
        (0.355, +0.148, 0.452),
    ], [0.014, 0.015, 0.015, 0.016], segs=12, cap=True)
    # Lower radiator return coolant spigot pipe
    tube(bm, [
        (wp_x + 0.032, wp_y + 0.004, wp_z - 0.016),
        (0.185, +0.156, 0.326),
        (0.345, +0.146, 0.348),
    ], [0.013, 0.014, 0.015], segs=12, cap=True)
    finalize("ENG_WaterPump", bm, "alu_bright", "engine",
             "左側冷卻水幫浦、多葉片金屬葉輪與冷卻水管", "OEM 11 51",
             "左側高流量離心式水冷幫浦殼體、內建 6 葉片金屬葉輪、節溫器座與上下冷卻水導管。",
             (0.14, +0.30, -0.06), (0.22, +0.34, -0.06))

    # =========================================================================
    # 14. ENG_AlternatorRotor — 左側磁電機銅線繞組定子線圈與鋼製轉子飛輪
    # =========================================================================
    bm = bmesh.new()
    alt_x, alt_y, alt_z = -0.110, +0.156, 0.385
    # Inner steel stator mounting ring
    torus(bm, (alt_x, alt_y, alt_z), 0.046, 0.009, maj_seg=24, min_seg=10, axis='Y')
    # 18 radial copper-wound stator coils!
    for k in range(18):
        a = 2.0 * math.pi * k / 18
        rx = alt_x + 0.060 * math.cos(a)
        rz = alt_z + 0.060 * math.sin(a)
        box(bm, (rx, alt_y, rz), (0.022, 0.018, 0.012), rot=(0.0, -a, 0.0))
        # Winding outer shoe
        sx = alt_x + 0.072 * math.cos(a)
        sz = alt_z + 0.072 * math.sin(a)
        box(bm, (sx, alt_y, sz), (0.004, 0.019, 0.016), rot=(0.0, -a, 0.0))
    # Outer flywheel rotor cup nestled around stator (slightly outboard at +Y)
    torus(bm, (alt_x, alt_y + 0.012, alt_z), 0.081, 0.0085, maj_seg=28, min_seg=10, axis='Y', profile_aspect=1.8)
    cyl(bm, (alt_x, alt_y + 0.018, alt_z), (alt_x, alt_y + 0.025, alt_z), 0.082, 0.078, segs=26)
    # Central rotor hub nut & 6 balancing/cooling boss rings
    cyl(bm, (alt_x, alt_y - 0.010, alt_z), (alt_x, alt_y + 0.032, alt_z), 0.018, 0.016, segs=14)
    for k in range(6):
        a = 2.0 * math.pi * k / 6
        hx = alt_x + 0.044 * math.cos(a)
        hz = alt_z + 0.044 * math.sin(a)
        cyl(bm, (hx, alt_y + 0.021, hz), (hx, alt_y + 0.028, hz), 0.0085, 0.0085, segs=10)
    # Crank-position pickup trigger teeth on rotor rim
    for k in range(12):
        a = 2.0 * math.pi * k / 12
        tx = alt_x + 0.087 * math.cos(a)
        tz = alt_z + 0.087 * math.sin(a)
        box(bm, (tx, alt_y + 0.012, tz), (0.005, 0.009, 0.007), rot=(0.0, -a, 0.0))
    finalize("ENG_AlternatorRotor", bm, "engine_copper", "engine",
             "左側 18 極磁電機銅線定子線圈與轉子飛輪", "OEM 12 31",
             "18 極密集紅銅繞組定子線圈與外轉子磁鋼飛輪總成，具備曲軸相位感測觸發齒。",
             (-0.04, +0.24, -0.02), (-0.02, +0.24, 0.0))

    # =========================================================================
    # 15. ENG_AlternatorCover — 左側全黑發電機與啟動馬達外蓋
    # =========================================================================
    bm = bmesh.new()
    # Main circular alternator cover dome (matches left_frame_lift.jpg!)
    cyl(bm, (-0.110, +0.140, 0.385), (-0.110, +0.192, 0.385), 0.104, 0.090, segs=28)
    torus(bm, (-0.110, +0.148, 0.385), 0.098, 0.008, maj_seg=28, min_seg=8, axis='Y')
    # Central timing inspection cap
    cyl(bm, (-0.110, +0.190, 0.385), (-0.110, +0.200, 0.385), 0.028, 0.025, segs=16)
    # Upper-rear cylindrical starter motor housing bulge
    cyl(bm, (-0.175, +0.132, 0.465), (-0.175, +0.180, 0.465), 0.042, 0.038, segs=20)
    box(bm, (-0.148, +0.158, 0.432), (0.075, 0.038, 0.068), rot=(0.0, 0.55, 0.0))
    # 8 perimeter cover fasteners
    for k in range(8):
        a = 2.0 * math.pi * k / 8
        bx = -0.110 + 0.094 * math.cos(a)
        bz = 0.385 + 0.094 * math.sin(a)
        cyl(bm, (bx, +0.178, bz), (bx, +0.197, bz), 0.0048, 0.0048, segs=8)
    # Stator cable grommet exit boss at top-front of cover
    cyl(bm, (-0.052, +0.165, 0.458), (-0.032, +0.172, 0.476), 0.011, 0.009, segs=10)
    finalize("ENG_AlternatorCover", bm, "engine_black", "engine",
             "左側全黑發電機與啟動馬達外蓋", "OEM 11 14",
             "左側全黑壓鑄鋁發電機外蓋、正時檢視蓋與後上方啟動馬達減速齒輪護蓋。",
             (-0.06, +0.42, -0.04), (-0.02, +0.46, 0.0))

    # =========================================================================
    # 16. ENG_Crankcase — 上下對合式壓鑄鋁曲軸箱與變速箱主箱體（帶側邊加強筋）
    # =========================================================================
    bm = bmesh.new()
    # Upper crankcase & transmission main block (z = 0.385 .. 0.488)
    box(bm, (-0.105, 0.0, 0.436), (0.300, 0.272, 0.102))
    # Lower crankcase half (z = 0.286 .. 0.385)
    box(bm, (-0.100, 0.0, 0.335), (0.295, 0.264, 0.098))
    # Split-line mating flange lip around horizontal seam (z = 0.385)
    box(bm, (-0.102, 0.0, 0.385), (0.312, 0.282, 0.012))
    # Front cylindrical crankshaft main barrel nose around EO
    cyl(bm, (EO.x, -0.138, EO.z), (EO.x, +0.138, EO.z), 0.094, 0.094, segs=24)
    # Tilted 55-deg upper deck mating pad where cylinder block bolts on
    box(bm, eng_pt(0.062, 0.0, 0.0), (0.128, 0.296, 0.026), rot=(0.0, TILT_RAD, 0.0))
    # External horizontal casting ribs along both crankcase flanks
    for rz in (0.312, 0.348, 0.422, 0.458):
        box(bm, (-0.105, 0.0, rz), (0.308, 0.280, 0.008))
    # Vertical structural reinforcement webs on sides
    for rx in (-0.20, -0.12, -0.04):
        box(bm, (rx, 0.0, 0.390), (0.010, 0.280, 0.175))
    # Rear upper & lower chassis / swingarm mounting bosses (x = -0.25)
    cyl(bm, (-0.255, -0.145, 0.455), (-0.255, +0.145, 0.455), 0.022, 0.022, segs=14)
    cyl(bm, (-0.255, -0.140, 0.330), (-0.255, +0.140, 0.330), 0.020, 0.020, segs=14)
    finalize("ENG_Crankcase", bm, "engine_black", "engine",
             "上下對合式壓鑄鋁曲軸箱與變速箱主箱體", "OEM 11 11",
             "高剛性上下對合壓鑄鋁曲軸箱，整合變速箱室、側邊網格加強筋與車架鎖點吊耳。",
             (0.0, 0.0, -0.08), (0.0, 0.0, 0.0), bevel_w=0.004)

    # =========================================================================
    # 17. ENG_OilPan — 乾式油底殼散熱鰭片槽＋外置旋裝式機油濾芯
    # =========================================================================
    bm = bmesh.new()
    # Dry-sump lower pan body (stays cleanly above exhaust headers at z = 0.195!)
    box(bm, (-0.080, 0.0, 0.258), (0.275, 0.228, 0.052))
    # Upper mounting flange + 10 perimeter bolts
    box(bm, (-0.080, 0.0, 0.284), (0.290, 0.244, 0.010))
    for bx in (-0.205, -0.142, -0.080, -0.018, +0.045):
        for sy in (-1, 1):
            cyl(bm, (bx, sy * 0.116, 0.276), (bx, sy * 0.116, 0.290), 0.0045, 0.0045, segs=8)
    # 7 deep bottom cooling fins (z = 0.223 .. 0.233)
    for fx in (-0.185, -0.148, -0.111, -0.074, -0.037, 0.0, +0.037):
        box(bm, (fx, 0.0, 0.227), (0.008, 0.214, 0.012))
    # Sump drain plug hex boss
    cyl(bm, (-0.155, 0.0, 0.224), (-0.155, 0.0, 0.216), 0.011, 0.010, segs=6)
    # Front-right external spin-on oil filter canister + oil cooler takeoff block
    box(bm, (0.055, -0.052, 0.256), (0.035, 0.062, 0.048))
    cyl(bm, (0.068, -0.052, 0.254), (0.140, -0.052, 0.246), 0.031, 0.031, segs=20)
    cyl(bm, (0.138, -0.052, 0.246), (0.146, -0.052, 0.245), 0.028, 0.026, segs=12)  # Fluted wrench end
    finalize("ENG_OilPan", bm, "engine_black", "engine",
             "乾式油底殼散熱鰭片槽與外置機油濾芯", "OEM 11 13",
             "低重心乾式潤滑底部集油槽，配置 7 道散熱鰭片、放油螺絲與前置旋裝式機油濾清器。",
             (0.0, 0.0, -0.36), (-0.02, 0.0, -0.34), bevel_w=0.003)

    # =========================================================================
    # 18. ENG_Radiator — 曲面水冷主水箱（上下水室、護框與後方冷卻風扇圓框）
    # =========================================================================
    bm = bmesh.new()
    rad_c = Vector((0.432, 0.0, 0.440))
    rad_tilt = -0.38
    ct, st = math.cos(rad_tilt), math.sin(rad_tilt)
    # Curved radiator core built from 5 angled vertical slabs forming a smooth front-wheel arc!
    for seg_i in range(-2, 3):
        yy = seg_i * 0.056
        yaw = -seg_i * 0.11
        arc_x = -0.0085 * (seg_i * seg_i)
        box(bm, (rad_c.x + arc_x, yy, rad_c.z), (0.032, 0.058, 0.268), rot=(0.0, rad_tilt, yaw))
    # Left & Right vertical aluminum collector end-tanks
    for sy in (-1, 1):
        arc_end = -0.0085 * 6.2
        box(bm, (rad_c.x + arc_end, sy * 0.156, rad_c.z), (0.044, 0.028, 0.284), rot=(0.0, rad_tilt, -sy * 0.22))
        # Upper & lower hose spigots on left tank (+Y)
        if sy > 0:
            cyl(bm, (rad_c.x - 0.045, +0.152, rad_c.z + 0.088), (rad_c.x - 0.095, +0.152, rad_c.z + 0.075), 0.015, 0.014, segs=12)
            cyl(bm, (rad_c.x - 0.025, +0.152, rad_c.z - 0.090), (rad_c.x - 0.082, +0.150, rad_c.z - 0.095), 0.015, 0.014, segs=12)
        else:
            # Right tank pressure filler neck & radiator cap
            cyl(bm, (rad_c.x - 0.078, -0.155, rad_c.z + 0.125), (rad_c.x - 0.088, -0.155, rad_c.z + 0.160), 0.015, 0.015, segs=14)
            cyl(bm, (rad_c.x - 0.088, -0.155, rad_c.z + 0.158), (rad_c.x - 0.090, -0.155, rad_c.z + 0.169), 0.022, 0.022, segs=16)
    # Top & bottom protective shroud bars + 9 horizontal fin louvres across core face
    for dz_loc in (-0.138, +0.138):
        fx = rad_c.x - 0.012 + dz_loc * st
        fz = rad_c.z + dz_loc * ct
        box(bm, (fx, 0.0, fz), (0.048, 0.308, 0.012), rot=(0.0, rad_tilt, 0.0))
    for k in range(-4, 5):
        dz_loc = k * 0.027
        fx = rad_c.x + 0.014 + dz_loc * st
        fz = rad_c.z + dz_loc * ct
        box(bm, (fx, 0.0, fz), (0.006, 0.282, 0.005), rot=(0.0, rad_tilt, 0.0))
    # Rear electric cooling fan shroud ring, motor hub & 6 angled fan blades
    fan_c = (rad_c.x - 0.036, 0.0, rad_c.z - 0.010)
    # Shroud ring tilted along radiator normal
    fan_n = Vector((ct, 0.0, -st))
    fan_u = Vector((st, 0.0, ct))
    fan_v = Vector((0.0, 1.0, 0.0))
    shroud_r = 0.092
    for k in range(18):
        a0 = 2.0 * math.pi * k / 18
        a1 = 2.0 * math.pi * (k + 1) / 18
        p0 = Vector(fan_c) + (fan_u * math.cos(a0) + fan_v * math.sin(a0)) * shroud_r
        p1 = Vector(fan_c) + (fan_u * math.cos(a1) + fan_v * math.sin(a1)) * shroud_r
        cyl(bm, p0, p1, 0.009, 0.009, segs=8)
    # Fan motor hub + 6 fan blades
    cyl(bm, Vector(fan_c) - fan_n * 0.016, Vector(fan_c) + fan_n * 0.014, 0.026, 0.024, segs=16)
    for k in range(6):
        a = 2.0 * math.pi * k / 6
        b_dir = fan_u * math.cos(a) + fan_v * math.sin(a)
        b_p0 = Vector(fan_c) + b_dir * 0.024
        b_p1 = Vector(fan_c) + b_dir * 0.084
        cyl(bm, b_p0, b_p1, 0.009, 0.013, segs=6)
    finalize("ENG_Radiator", bm, "rad_core", "engine",
             "曲面水冷主水箱與電動冷卻風扇總成", "OEM 17 11",
             "大型弧形高效率水冷主散熱器，含左右水室、壓力水箱蓋、護框與後置 6 葉片電動風扇。",
             (0.38, 0.0, -0.08), (0.56, 0.0, -0.14))

    # =========================================================================
    # 19. ENG_OilCooler — 頭燈下方前置獨立機油冷卻器本體（本體與雙油管接頭）
    # =========================================================================
    bm = bmesh.new()
    oc_c = Vector((0.548, 0.0, 0.718))
    oc_tilt = -0.20
    # Main oil cooler finned core body (sits directly behind exterior module's silver guard at x=0.586)
    box(bm, oc_c, (0.036, 0.184, 0.082), rot=(0.0, oc_tilt, 0.0))
    # Left & right vertical oil collector end-tanks
    for sy in (-1, 1):
        box(bm, (oc_c.x - 0.002, sy * 0.098, oc_c.z), (0.042, 0.020, 0.088), rot=(0.0, oc_tilt, 0.0))
        # Upper mounting bracket ears
        box(bm, (oc_c.x - 0.016, sy * 0.088, oc_c.z + 0.052), (0.018, 0.014, 0.020), rot=(0.0, oc_tilt, 0.0))
    # 6 horizontal stacked oil cooler core plates
    for k in range(-2, 4):
        dz = (k - 0.5) * 0.013
        box(bm, (oc_c.x + 0.018 + dz * math.sin(oc_tilt), 0.0, oc_c.z + dz * math.cos(oc_tilt)),
            (0.006, 0.180, 0.005), rot=(0.0, oc_tilt, 0.0))
    # Twin oil supply/return banjo fittings & braided-style lines sweeping down-back toward engine
    for sy in (-1, 1):
        cyl(bm, (oc_c.x - 0.010, sy * 0.092, oc_c.z - 0.044), (oc_c.x - 0.010, sy * 0.092, oc_c.z - 0.062), 0.009, 0.009, segs=10)
        tube(bm, [
            (oc_c.x - 0.010, sy * 0.092, oc_c.z - 0.055),
            (0.495, sy * 0.096, 0.625),
            (0.415, sy * 0.105, 0.575),
        ], 0.0075, segs=10, cap=True)
    finalize("ENG_OilCooler", bm, "rad_core", "engine",
             "前置獨立機油冷卻器本體與油管接頭", "OEM 17 21",
             "配置於頭燈下方、銀色護網後方之獨立高效率機油冷卻器本體、雙側集油室與油管接頭。",
             (0.44, 0.0, 0.06), (0.58, 0.0, 0.14))

    # =========================================================================
    # 20. ENG_Wunderlich_Sliders — 德國 Wunderlich 左右黑色陽極引擎防倒球組
    # =========================================================================
    bm = bmesh.new()
    for sy in (-1, 1):
        # Inner CNC aluminum stand-off collar bolted to bridge frame hanger (0.14, ±0.162, 0.48)
        cyl(bm, (0.140, sy * 0.156, 0.480), (0.140, sy * 0.186, 0.480), 0.018, 0.020, segs=18)
        # Main stepped black anodized & Delrin crash bobbin
        cyl(bm, (0.140, sy * 0.186, 0.480), (0.140, sy * 0.212, 0.480), 0.026, 0.027, segs=22)
        cyl(bm, (0.140, sy * 0.212, 0.480), (0.140, sy * 0.220, 0.480), 0.0235, 0.0235, segs=22)  # Machined relief groove
        cyl(bm, (0.140, sy * 0.220, 0.480), (0.140, sy * 0.234, 0.480), 0.027, 0.0255, segs=22)
        # Outward textured Wunderlich logo end-cap disc
        disc(bm, (0.140, sy * 0.236, 0.480), 0.0255, 0.005, '+Y' if sy > 0 else '-Y', segs=24)
    finalize("ENG_Wunderlich_Sliders", bm, "wunderlich", "engine",
             "德國 Wunderlich 左右黑色陽極引擎防倒球組", "改裝件 / Wunderlich",
             "直鎖主車架引擎吊耳之德國 Wunderlich 黑色陽極防倒球，帶白色環狀廠標端蓋。",
             (0.12, 0.0, -0.14), (0.28, 0.0, -0.22))
