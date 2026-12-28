import bmesh
import math
from mathutils import Vector, Matrix, Euler


def _v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _v_scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _v_norm(a):
    l = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-8 else (0.0, 0.0, 1.0)


def _ensure_outward_loft(sections):
    """Ensure closed-loop loft sections wind outward for both Blender and WebGL."""
    if len(sections) < 2 or len(sections[0]) < 3:
        return sections
    mid_i = len(sections) // 2
    if mid_i >= len(sections) - 1:
        mid_i = len(sections) - 2
    r0 = sections[mid_i]
    r1 = sections[mid_i + 1]
    n = len(r0)
    cx = sum(p[0] for p in r0) / n
    cy = sum(p[1] for p in r0) / n
    cz = sum(p[2] for p in r0) / n
    score = 0.0
    for j in range(n):
        jn = (j + 1) % n
        e1 = _v_sub(r1[j], r0[j])
        e2 = _v_sub(r0[jn], r0[j])
        fn = _v_cross(e1, e2)
        radial = (r0[j][0] - cx, r0[j][1] - cy, r0[j][2] - cz)
        score += _v_dot(fn, radial)
    if score < 0.0:
        return [list(reversed(sec)) for sec in sections]
    return sections


def _add_quad_uv(bm, uv_layer, p0, p1, p2, p3, uv0, uv1, uv2, uv3):
    v0 = bm.verts.new(p0)
    v1 = bm.verts.new(p1)
    v2 = bm.verts.new(p2)
    v3 = bm.verts.new(p3)
    try:
        f = bm.faces.new((v0, v1, v2, v3))
        f.loops[0][uv_layer].uv = uv0
        f.loops[1][uv_layer].uv = uv1
        f.loops[2][uv_layer].uv = uv2
        f.loops[3][uv_layer].uv = uv3
    except ValueError:
        pass


def _add_thick_grid(bm, outer_grid, inner_grid, uv_outer=True, edge_uv=(0.02, 0.02),
                    u_range=(0.0, 1.0), v_range=(0.0, 1.0)):
    """Build a watertight double-walled sculpted grid with exact 0..1 outer UVs."""
    uv_layer = bm.loops.layers.uv.verify()
    nu = len(outer_grid)
    nv = len(outer_grid[0])

    # Determine outward winding from center cell
    ci = min(nu - 2, nu // 2)
    cj = min(nv - 2, nv // 2)
    eu = _v_sub(outer_grid[ci + 1][cj], outer_grid[ci][cj])
    ev = _v_sub(outer_grid[ci][cj + 1], outer_grid[ci][cj])
    thick_vec = _v_sub(outer_grid[ci][cj], inner_grid[ci][cj])
    flip = _v_dot(_v_cross(eu, ev), thick_vec) < 0.0

    # Create shared vertices for outer and inner shells so smooth shading works cleanly
    ov = [[bm.verts.new(outer_grid[i][j]) for j in range(nv)] for i in range(nu)]
    iv = [[bm.verts.new(inner_grid[i][j]) for j in range(nv)] for i in range(nu)]

    def make_face(verts, uvs):
        try:
            f = bm.faces.new(verts)
            for k, uv in enumerate(uvs):
                f.loops[k][uv_layer].uv = uv
        except ValueError:
            pass

    u_min, u_max = u_range
    v_min, v_max = v_range
    for i in range(nu - 1):
        u0 = u_min + (u_max - u_min) * (i / (nu - 1))
        u1 = u_min + (u_max - u_min) * ((i + 1) / (nu - 1))
        for j in range(nv - 1):
            v0 = v_min + (v_max - v_min) * (j / (nv - 1))
            v1 = v_min + (v_max - v_min) * ((j + 1) / (nv - 1))
            o00, o10, o11, o01 = ov[i][j], ov[i + 1][j], ov[i + 1][j + 1], ov[i][j + 1]
            i00, i10, i11, i01 = iv[i][j], iv[i + 1][j], iv[i + 1][j + 1], iv[i][j + 1]
            if uv_outer:
                uvs_o = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            else:
                uvs_o = [edge_uv, edge_uv, edge_uv, edge_uv]
            uvs_e = [edge_uv, edge_uv, edge_uv, edge_uv]
            if not flip:
                make_face((o00, o10, o11, o01), uvs_o)
                make_face((i00, i01, i11, i10), uvs_e)
            else:
                make_face((o00, o01, o11, o10), [uvs_o[0], uvs_o[3], uvs_o[2], uvs_o[1]])
                make_face((i00, i10, i11, i01), uvs_e)

    # Perimeter side walls
    uvs_e = [edge_uv, edge_uv, edge_uv, edge_uv]
    for i in range(nu - 1):
        # j = 0 edge
        q_bot = (ov[i][0], iv[i][0], iv[i + 1][0], ov[i + 1][0])
        q_top = (ov[i][nv - 1], ov[i + 1][nv - 1], iv[i + 1][nv - 1], iv[i][nv - 1])
        if flip:
            q_bot = tuple(reversed(q_bot))
            q_top = tuple(reversed(q_top))
        make_face(q_bot, uvs_e)
        make_face(q_top, uvs_e)
    for j in range(nv - 1):
        # i = 0 and i = nu - 1 edges
        q_l = (ov[0][j], ov[0][j + 1], iv[0][j + 1], iv[0][j])
        q_r = (ov[nu - 1][j], iv[nu - 1][j], iv[nu - 1][j + 1], ov[nu - 1][j + 1])
        if flip:
            q_l = tuple(reversed(q_l))
            q_r = tuple(reversed(q_r))
        make_face(q_l, uvs_e)
        make_face(q_r, uvs_e)


def _offset_grid_normals(grid, thickness, outward_hint):
    """Compute smoothly offset inner grid along vertex normals."""
    nu = len(grid)
    nv = len(grid[0])
    inner = [[None] * nv for _ in range(nu)]
    for i in range(nu):
        i0, i1 = max(0, i - 1), min(nu - 1, i + 1)
        for j in range(nv):
            j0, j1 = max(0, j - 1), min(nv - 1, j + 1)
            du = _v_sub(grid[i1][j], grid[i0][j])
            dv = _v_sub(grid[i][j1], grid[i][j0])
            n = _v_norm(_v_cross(du, dv))
            if _v_dot(n, outward_hint) < 0.0:
                n = _v_scale(n, -1.0)
            inner[i][j] = _v_sub(grid[i][j], _v_scale(n, thickness))
    return inner


def _eval_tank_station(x):
    """Parametric 12-station K1300R fuel tank cross-section parameters.
    Returns dict with bottom z, top z, widths, spine recess, knee-pocket cutout.
    """
    # Normalize u from rear (-0.24) to front (+0.41)
    u = max(0.0, min(1.0, (x - (-0.24)) / 0.65))

    # Bottom tunnel z contour (sits cleanly over bridge frame & airbox)
    if u < 0.25:
        zb = 0.715 - 0.025 * math.sin(u / 0.25 * math.pi * 0.5)
    elif u < 0.75:
        zb = 0.690 + 0.015 * ((u - 0.25) / 0.50) ** 1.5
    else:
        zb = 0.705 + 0.065 * ((u - 0.75) / 0.25) ** 1.3

    # Top spine profile: aggressive rise from seat, broad muscular dome peaking near x=+0.08, swooping nose
    if u < 0.48:
        t = u / 0.48
        zt = 0.788 + 0.202 * (math.sin(t * math.pi * 0.5) ** 1.15)
    else:
        t = (u - 0.48) / 0.52
        zt = 0.990 - 0.135 * (t ** 1.55)

    # Half-widths: lower base, mid-shoulder chine, upper crown
    arch = math.sin(math.pow(u, 0.85) * math.pi)
    w_base = 0.095 + 0.092 * arch
    w_mid = 0.105 + 0.114 * (math.sin(math.pow(u, 0.88) * math.pi) ** 0.9)
    w_top = 0.072 + 0.098 * (math.sin(math.pow(u, 0.82) * math.pi) ** 0.95)

    # Deep rider knee-pocket cutout along rear-lower flank (x in [-0.21, +0.04])
    if -0.21 <= x <= 0.045:
        kt = (x - (-0.21)) / 0.255
        knee_cut = 0.032 * (math.sin(kt * math.pi) ** 1.15)
    else:
        knee_cut = 0.0

    # Central spine subtle plateau/recess channel along upper ridge
    spine_dip = 0.007 * math.sin(u * math.pi)

    return zb, zt, w_base, w_mid, w_top, knee_cut, spine_dip


def _tank_flank_point(x, s, side_sign):
    """Evaluate a point on the tank outer flank for s in [0..1] (0=bottom edge, 1=top center spine).
    Used by BOTH BODY_FuelTank AND BODY_TankKneePads so pads sit 100% flush with zero gap!
    """
    zb, zt, wb, wm, wt, knee_cut, spine_dip = _eval_tank_station(x)
    h = zt - zb
    # Control profile points (y_mag, z) from bottom tunnel -> knee pocket -> sharp shoulder chine -> upper flank -> top spine
    # 9 points per half-side (indices 0..8)
    pts = [
        (0.0, zb),
        (wb * 0.68, zb + h * 0.06),
        (max(0.055, wb * 0.96 - knee_cut * 0.72), zb + h * 0.22),
        (max(0.060, wm * 0.94 - knee_cut * 1.00), zb + h * 0.42),
        (max(0.068, wm * 1.00 - knee_cut * 0.55), zb + h * 0.60),  # Muscular shoulder chine!
        (wt * 0.96, zb + h * 0.79),                                # Upper sculpted haunch
        (wt * 0.62, zb + h * 0.935),                               # Longitudinal crease ridge
        (wt * 0.26, zt - spine_dip * 0.4),                         # Recessed groove beside center spine
        (0.0, zt + 0.006),                                         # Center spine crown
    ]
    n_seg = len(pts) - 1
    f = max(0.0, min(1.0, s)) * n_seg
    idx = min(n_seg - 1, int(f))
    frac = f - idx
    y0, z0 = pts[idx]
    y1, z1 = pts[idx + 1]
    ym = y0 + (y1 - y0) * frac
    zm = z0 + (z1 - z0) * frac
    return (x, side_sign * ym, zm)


def _pannier_point(cx, cy, cz, side_sign, tilt, u, ang):
    """Evaluate a point on the faceted-ergonomic BMW Sport pannier clamshell.
    u in [-1, 1] along tilted length (rear=-1, front=+1);
    ang in [0, 2*pi) around the cross-section (0=outward, pi/2=top, pi=inward, 3pi/2=bottom).
    """
    L = 0.218
    # Asymmetric silhouette: fuller rear, sleeker swept front nose
    end_taper = math.sqrt(max(0.03, 1.0 - 0.94 * u * u))
    front_taper = 1.0 - 0.14 * max(0.0, u)
    h_rad = 0.136 * end_taper * front_taper
    w_out = 0.116 * (math.sqrt(max(0.04, 1.0 - 0.88 * u * u))) * (1.0 - 0.10 * max(0.0, u))
    w_in = 0.056 * end_taper

    ca = math.cos(ang)
    sa = math.sin(ang)

    # Faceted-ergonomic superellipse (n=2.6 gives crisp automotive shoulders instead of a round egg!)
    def sgn_pow(val, p):
        return (1.0 if val >= 0 else -1.0) * (abs(val) ** p)

    # Outward silver dome vs flatter inward side
    if ca >= 0:
        ly = side_sign * (0.012 + w_out * sgn_pow(ca, 0.78))
    else:
        ly = side_sign * (0.012 + w_in * sgn_pow(ca, 0.88))

    # Crisp vertical shoulder facet + slight crown arch
    lz = h_rad * sgn_pow(sa, 0.76) + 0.010 * (1.0 - u * u)

    # Local X along tilted axis
    lx = u * L

    # Rotate around Y by tilt
    ct, st = math.cos(tilt), math.sin(tilt)
    rx = lx * ct + lz * st
    rz = -lx * st + lz * ct
    return (cx + rx, cy + ly, cz + rz)


def _build_sport_wheel_rim(H, bm, center, rim_r, width, hollow_hub=False):
    """Sculpted 10-spoke curved tornado BMW Sport wheel with drop-center barrel & valve stem."""
    cx, cy, cz = center
    # 1. Lofted multi-step drop-center rim barrel (36 circumferential rings)
    hw = width * 0.48
    # Profile (radius, y_offset) around closed rim barrel cross-section
    prof = [
        (rim_r + 0.008, -hw),
        (rim_r + 0.008, -hw + 0.010),
        (rim_r - 0.006, -hw + 0.014),
        (rim_r - 0.016, -hw * 0.45),
        (rim_r - 0.016, +hw * 0.45),
        (rim_r - 0.006, +hw - 0.014),
        (rim_r + 0.008, +hw - 0.010),
        (rim_r + 0.008, +hw),
        (rim_r - 0.012, +hw),
        (rim_r - 0.024, +hw * 0.42),
        (rim_r - 0.024, -hw * 0.42),
        (rim_r - 0.012, -hw),
    ]
    segs = 36
    # Build torus-like loft of barrel rings
    uv_layer = bm.loops.layers.uv.verify()
    rings = []
    for i in range(segs):
        th = 2.0 * math.pi * i / segs
        ct, st = math.cos(th), math.sin(th)
        ring = [bm.verts.new((cx + r * ct, cy + yo, cz + r * st)) for (r, yo) in prof]
        rings.append(ring)
    np_p = len(prof)
    for i in range(segs):
        r0 = rings[i]
        r1 = rings[(i + 1) % segs]
        u0, u1 = i / segs, (i + 1) / segs
        for j in range(np_p):
            jn = (j + 1) % np_p
            v0, v1 = j / np_p, (j + 1) / np_p
            try:
                f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                f.loops[0][uv_layer].uv = (u0, v0)
                f.loops[1][uv_layer].uv = (u0, v1)
                f.loops[2][uv_layer].uv = (u1, v1)
                f.loops[3][uv_layer].uv = (u1, v0)
            except ValueError:
                pass

    # 2. Hub: Hollow single-sided 5-lug hub (rear) vs twin-flange machined hub (front)
    if hollow_hub:
        # Hollow center barrel ring (through-bore clearly open!)
        H["torus"](bm, (cx, cy - 0.006, cz), 0.052, 0.016, maj_seg=28, min_seg=10, axis='Y', profile_aspect=2.6)
        # Outer machined bolt flange ring on right side
        H["torus"](bm, (cx, cy - 0.036, cz), 0.056, 0.009, maj_seg=28, min_seg=8, axis='Y', profile_aspect=1.1)
        # 5 recessed wheel lug bolts
        for k in range(5):
            a = k * 2.0 * math.pi / 5.0 + 0.18
            bx = cx + 0.052 * math.cos(a)
            bz = cz + 0.052 * math.sin(a)
            H["cyl"](bm, (bx, cy - 0.048, bz), (bx, cy + 0.015, bz), 0.0075, 0.0075, segs=8)
    else:
        H["cyl"](bm, (cx, cy - 0.062, cz), (cx, cy + 0.062, cz), 0.042, 0.042, segs=22)
        for sy in (-1, 1):
            H["cyl"](bm, (cx, cy + sy * 0.048, cz), (cx, cy + sy * 0.062, cz), 0.056, 0.054, segs=22)

    # 3. 10 Swept Curved Tornado Twin-Spokes (5 pairs, sweeping tangentially!)
    hub_r = 0.062 if hollow_hub else 0.045
    for i in range(5):
        base_a = i * 2.0 * math.pi / 5.0
        for pair_idx, offset_a in enumerate((-0.11, +0.21)):
            pts = []
            radii = []
            for t_i in range(7):
                frac = t_i / 6.0
                r = hub_r + frac * (rim_r - 0.018 - hub_r)
                # Swept S-tornado curve matching detail_exhaust_wheel.jpg!
                sweep = 0.46 * (frac ** 1.32) if pair_idx == 0 else 0.36 * (frac ** 1.25)
                ang = base_a + offset_a + sweep
                if hollow_hub:
                    # Slight dish from recessed hub to rim barrel center
                    y_off = (-0.018 if pair_idx == 0 else -0.004) * (1.0 - frac) + (0.010 if pair_idx == 0 else -0.010) * frac
                else:
                    y_off = (0.018 if pair_idx == 0 else -0.018) * (1.0 - 0.55 * frac)
                pts.append((cx + r * math.cos(ang), cy + y_off, cz + r * math.sin(ang)))
                radii.append(0.0135 - 0.0048 * math.sin(frac * math.pi * 0.85))
            H["tube"](bm, pts, radii, segs=7, cap=True)

    # 4. Valve stem in rim drop-center well (bottom)
    va = -math.pi * 0.5 + 0.14
    vx0, vz0 = cx + (rim_r - 0.022) * math.cos(va), cz + (rim_r - 0.022) * math.sin(va)
    vx1, vz1 = cx + (rim_r - 0.046) * math.cos(va), cz + (rim_r - 0.046) * math.sin(va)
    H["cyl"](bm, (vx0, cy - 0.010, vz0), (vx1, cy - 0.010, vz1), 0.0045, 0.0038, segs=8)


def build_exterior(H):
    """Build all finely sculpted BMW K1300R V2 exterior bodywork, wheels, suspension & panniers."""
    FRONT_AXLE = Vector((0.793, 0.0, 0.304))
    REAR_AXLE = Vector((-0.792, 0.0, 0.318))

    # =========================================================================
    # 1. FRONT WHEEL, BRAKES & DUOLEVER SUSPENSION
    # =========================================================================
    bm = bmesh.new()
    H["torus"](bm, FRONT_AXLE, 0.244, 0.060, maj_seg=48, min_seg=18, axis='Y', profile_aspect=1.02)
    H["finalize"]("FRONT_Tire", bm, "tire_rubber", "front",
                  "前輪胎 Pirelli Diablo 120/70 ZR17", "OEM 36 31",
                  "17 吋運動跑胎，搭配閃電排水胎紋與深霧面橡膠 PBR 材質。", (0.55, 0.0, -0.06))

    bm = bmesh.new()
    _build_sport_wheel_rim(H, bm, FRONT_AXLE, 0.216, 0.105, hollow_hub=False)
    H["finalize"]("FRONT_Rim", bm, "wheel_dark", "front",
                  "前輪圈 BMW Sport 10輻旋風鋁圈", "OEM 36 31",
                  "深灰金屬烤漆 5 組雙爪彎曲葉片式運動輪圈、內凹輪框槽與氣嘴。", (0.42, 0.0, -0.04))

    bm = bmesh.new()
    H["disc"](bm, (FRONT_AXLE.x, -0.068, FRONT_AXLE.z), 0.160, 0.006, '-Y', segs=44)
    H["disc"](bm, (FRONT_AXLE.x, +0.068, FRONT_AXLE.z), 0.160, 0.006, '+Y', segs=44)
    # ABS tone sensor ring on right hub
    H["torus"](bm, (FRONT_AXLE.x, -0.058, FRONT_AXLE.z), 0.066, 0.0045, maj_seg=28, min_seg=6, axis='Y', profile_aspect=0.6)
    H["finalize"]("FRONT_BrakeDiscs", bm, "brake_rotor", "front",
                  "前 320mm 浮動式打孔雙碟盤與 ABS 感應盤", "OEM 34 11",
                  "不鏽鋼放射拉絲雙碟盤、打孔散熱孔、浮動扣與 ABS 讀取齒盤。", (0.48, 0.0, 0.02))

    bm = bmesh.new()
    for sy in (-1, 1):
        c_pos = (FRONT_AXLE.x - 0.128, sy * 0.072, FRONT_AXLE.z - 0.052)
        # Main stepped monoblock radial caliper body (tangent to rear-lower rotor)
        H["box"](bm, c_pos, (0.060, 0.044, 0.098), rot=(0, -0.38, 0))
        H["box"](bm, (c_pos[0] - 0.012, sy * 0.074, c_pos[2] + 0.004), (0.036, 0.050, 0.072), rot=(0, -0.38, 0))
        # Twin opposed piston domes & radial mounting ears
        for dz in (-0.026, +0.026):
            H["cyl"](bm, (c_pos[0], sy * 0.098, c_pos[2] + dz), (c_pos[0], sy * 0.046, c_pos[2] + dz), 0.0155, 0.0155, segs=12)
        # Upper banjo bolt & bleed nipple
        H["cyl"](bm, (c_pos[0] - 0.018, sy * 0.072, c_pos[2] + 0.048), (c_pos[0] - 0.032, sy * 0.072, c_pos[2] + 0.064), 0.006, 0.005, segs=8)
    H["finalize"]("FRONT_Calipers", bm, "caliper_dark", "front",
                  "前 BMW 輻射對向四活塞卡鉗", "OEM 34 11",
                  "左右對稱高剛性輻射式煞車卡鉗，附雙活塞凸蓋與油管接頭。", (0.36, 0.0, -0.14), bevel_w=0.003)

    # Sculpted blade-profile Duolever rigid fork legs + arched crown bridge
    bm = bmesh.new()
    fork_stations = [
        (FRONT_AXLE.x + 0.000, 0.098, FRONT_AXLE.z + 0.000, 0.024, 0.016),
        (FRONT_AXLE.x - 0.042, 0.104, FRONT_AXLE.z + 0.095, 0.032, 0.019),
        (FRONT_AXLE.x - 0.092, 0.107, FRONT_AXLE.z + 0.195, 0.040, 0.021),
        (FRONT_AXLE.x - 0.148, 0.106, FRONT_AXLE.z + 0.295, 0.045, 0.022),
        (FRONT_AXLE.x - 0.198, 0.098, FRONT_AXLE.z + 0.375, 0.042, 0.021),
        (FRONT_AXLE.x - 0.238, 0.080, FRONT_AXLE.z + 0.432, 0.034, 0.020),
    ]
    for sy in (-1, 1):
        f_secs = []
        for (fx, fy_mag, fz, rx, ry) in fork_stations:
            cy_f = sy * fy_mag
            # Sculpted aerodynamic blade cross-section (sharper leading edge, chamfered sides)
            sec = []
            for k in range(10):
                a = 2.0 * math.pi * k / 10.0
                ca, sa = math.cos(a), math.sin(a)
                # Tilt cross-section along fork rake (~24 deg)
                dx_loc = rx * (ca * (1.12 if ca > 0 else 0.92))
                dy_loc = ry * sa
                sec.append((fx + dx_loc * 0.91, cy_f + dy_loc, fz - dx_loc * 0.41))
            f_secs.append(sec)
        H["loft"](bm, _ensure_outward_loft(f_secs), closed_loop=True, cap_ends=True)
        # Radial caliper mounting bracket lug extending rear-down from axle
        H["box"](bm, (FRONT_AXLE.x - 0.068, sy * 0.094, FRONT_AXLE.z - 0.026), (0.088, 0.018, 0.034), rot=(0, -0.34, 0))
        # Lower axle boss cap
        H["cyl"](bm, (FRONT_AXLE.x, sy * 0.082, FRONT_AXLE.z), (FRONT_AXLE.x, sy * 0.118, FRONT_AXLE.z), 0.024, 0.021, segs=16)

    # Arched crown bridge connecting left & right Duolever legs
    H["tube"](bm, [
        (FRONT_AXLE.x - 0.235, -0.084, FRONT_AXLE.z + 0.425),
        (FRONT_AXLE.x - 0.248, -0.044, FRONT_AXLE.z + 0.452),
        (FRONT_AXLE.x - 0.254,  0.000, FRONT_AXLE.z + 0.462),
        (FRONT_AXLE.x - 0.248, +0.044, FRONT_AXLE.z + 0.452),
        (FRONT_AXLE.x - 0.235, +0.084, FRONT_AXLE.z + 0.425),
    ], [0.028, 0.033, 0.036, 0.033, 0.028], segs=14, cap=True)
    # Front axle shaft
    H["cyl"](bm, (FRONT_AXLE.x, -0.114, FRONT_AXLE.z), (FRONT_AXLE.x, +0.114, FRONT_AXLE.z), 0.014, 0.014, segs=16)
    H["finalize"]("FRONT_Duolever_Forks", bm, "paint_green", "front",
                  "BMW Duolever 前叉支臂", "OEM 31 42",
                  "K1300R 經典 Duolever 刀刃切面高剛性前叉腿（車身同色深灰綠金屬烤漆）。", (0.34, 0.0, 0.10))

    bm = bmesh.new()
    for sy in (-1, 1):
        H["box"](bm, (FRONT_AXLE.x - 0.092, sy * 0.129, FRONT_AXLE.z + 0.195), (0.019, 0.007, 0.072), rot=(0, -0.44, 0))
    H["finalize"]("FRONT_Reflectors", bm, "orange_reflector", "front",
                  "前叉橘色側反光片", "OEM 63 14",
                  "實車前叉刀刃外緣服貼式橘色反光片。", (0.44, 0.0, 0.12), bevel_w=0.002)

    bm = bmesh.new()
    for sy in (-1, 1):
        # Lower forged A-arm wishbone legs + pivot bosses
        H["cyl"](bm, (FRONT_AXLE.x - 0.155, sy * 0.088, FRONT_AXLE.z + 0.275), (0.352, sy * 0.078, 0.608), 0.0145, 0.0155, segs=12)
        H["cyl"](bm, (FRONT_AXLE.x - 0.155, sy * 0.088, FRONT_AXLE.z + 0.275), (0.352, sy * 0.042, 0.608), 0.011, 0.012, segs=10)
        # Upper forged A-arm wishbone legs
        H["cyl"](bm, (FRONT_AXLE.x - 0.236, sy * 0.074, FRONT_AXLE.z + 0.428), (0.382, sy * 0.068, 0.770), 0.0135, 0.014, segs=12)
        # Pivot knuckle bosses
        H["cyl"](bm, (0.352, sy * 0.092, 0.608), (0.352, sy * 0.055, 0.608), 0.020, 0.020, segs=12)
    # Cross braces on lower & upper A-arms
    H["cyl"](bm, (0.50, -0.078, 0.592), (0.50, +0.078, 0.592), 0.014, 0.014, segs=12)
    H["cyl"](bm, (0.47, -0.068, 0.750), (0.47, +0.068, 0.750), 0.012, 0.012, segs=12)
    # Scissor steering link between upper triple clamp and fork crown
    H["cyl"](bm, (0.415, 0.0, 0.875), (0.495, 0.0, 0.825), 0.011, 0.011, segs=10)
    H["cyl"](bm, (0.495, 0.0, 0.825), (0.542, 0.0, 0.756), 0.011, 0.011, segs=10)
    # Central Duolever front damper + spring perches + 7-turn coil spring
    H["cyl"](bm, (0.472, 0.0, 0.558), (0.372, 0.0, 0.802), 0.018, 0.018, segs=16)
    H["cyl"](bm, (0.456, 0.0, 0.596), (0.448, 0.0, 0.614), 0.034, 0.034, segs=16)
    H["cyl"](bm, (0.392, 0.0, 0.754), (0.384, 0.0, 0.772), 0.034, 0.034, segs=16)
    H["helix"](bm, (0.452, 0.0, 0.604), (0.388, 0.0, 0.760), coil_r=0.031, wire_r=0.0055, turns=7, steps_per_turn=11)
    H["finalize"]("FRONT_Duolever_Linkage", bm, "alu_bright", "front",
                  "Duolever 鍛造雙A臂與中央避震器", "OEM 31 42",
                  "抗煞車點頭鍛造雙A臂、剪刀式轉向連桿與中央螺旋彈簧避震總成。", (0.24, 0.0, 0.18))

    # Double-walled sculpted 2x2 Carbon Fiber Front Fender hugging tire & fork blades
    bm = bmesh.new()
    f_outer = []
    for i in range(12):
        frac = i / 11.0
        ang = math.radians(20.0 + frac * 116.0)
        r_f = 0.315 + 0.003 * math.sin(frac * math.pi)
        cx_f = FRONT_AXLE.x + r_f * math.cos(ang)
        cz_f = FRONT_AXLE.z + r_f * math.sin(ang)
        # Flared side cheeks where fender bolts to Duolever fork legs (frac around 0.45..0.72)
        cheek = math.exp(-((frac - 0.56) / 0.18) ** 2)
        w = 0.072 * (0.76 + 0.24 * math.sin(frac * math.pi)) + 0.016 * cheek
        drop = 0.022 + 0.036 * cheek
        row = []
        for k in range(9):
            s = (k / 8.0) * 2.0 - 1.0  # -1..+1
            rad_drop = drop * (s * s)
            px = cx_f - rad_drop * math.cos(ang)
            py = s * w
            pz = cz_f - rad_drop * math.sin(ang)
            row.append((px, py, pz))
        f_outer.append(row)
    f_inner = []
    for i in range(12):
        ang = math.radians(20.0 + (i / 11.0) * 116.0)
        in_dir = (math.cos(ang), 0.0, math.sin(ang))
        row_in = []
        for k in range(9):
            p = f_outer[i][k]
            s = (k / 8.0) * 2.0 - 1.0
            n_loc = _v_norm((in_dir[0] * (1.0 - 0.45 * abs(s)), s * 0.55, in_dir[2] * (1.0 - 0.45 * abs(s))))
            row_in.append(_v_sub(p, _v_scale(n_loc, 0.0045)))
        f_inner.append(row_in)
    _add_thick_grid(bm, f_outer, f_inner, uv_outer=True, u_range=(0.0, 2.0), v_range=(0.0, 1.0))
    H["finalize"]("FRONT_Fender_Carbon", bm, "carbon", "body",
                  "亮面碳纖維前土除", "改裝件 / Carbon",
                  "實車改裝 2×2 斜紋亮面碳纖維前泥除，含雙側前叉貼合翼板。", (0.46, 0.0, 0.26), subsurf_levels=1)

    # =========================================================================
    # 2. REAR WHEEL, BRAKE & PARALEVER SINGLE-SIDED SWINGARM
    # =========================================================================
    bm = bmesh.new()
    H["torus"](bm, REAR_AXLE, 0.242, 0.076, maj_seg=48, min_seg=20, axis='Y', profile_aspect=1.18)
    H["finalize"]("REAR_Tire", bm, "tire_rubber", "rear",
                  "後輪胎 Pirelli Diablo 180/55 ZR17", "OEM 36 31",
                  "寬幅 180mm 運動後胎與真實霧面閃電胎紋質感。", (-0.58, 0.0, -0.06))

    bm = bmesh.new()
    _build_sport_wheel_rim(H, bm, REAR_AXLE, 0.216, 0.155, hollow_hub=True)
    H["finalize"]("REAR_Rim", bm, "wheel_dark", "rear",
                  "後輪圈 單搖臂中空 10輻旋風鋁圈", "OEM 36 31",
                  "右側完全露出的單搖臂中空軸心、5顆防盜輪圈螺絲＋5組雙爪旋風鋁圈。", (-0.44, 0.0, -0.04))

    bm = bmesh.new()
    H["disc"](bm, (REAR_AXLE.x, +0.095, REAR_AXLE.z), 0.1325, 0.006, '+Y', segs=36)
    # Sculpted rear 2-piston caliper & carrier tucked at lower-left
    H["box"](bm, (REAR_AXLE.x + 0.012, +0.104, REAR_AXLE.z - 0.116), (0.080, 0.042, 0.056), rot=(0, 0.14, 0))
    H["cyl"](bm, (REAR_AXLE.x + 0.012, +0.080, REAR_AXLE.z - 0.116), (REAR_AXLE.x + 0.012, +0.128, REAR_AXLE.z - 0.116), 0.018, 0.018, segs=12)
    H["finalize"]("REAR_Brake", bm, "brake_rotor", "rear",
                  "後 265mm 打孔煞車碟盤與卡鉗", "OEM 34 21",
                  "配置於左側單搖臂內側之 265mm 打孔後碟盤與雙活塞卡鉗總成。", (-0.36, 0.18, -0.10))

    # Sculpted Cast-Aluminum Paralever Single-Sided Swingarm (+Y left side only!)
    bm = bmesh.new()
    para_stations = [
        (-0.34, +0.112, 0.415, 0.046, 0.036),
        (-0.42, +0.124, 0.396, 0.044, 0.034),
        (-0.52, +0.134, 0.372, 0.042, 0.032),
        (-0.62, +0.140, 0.350, 0.044, 0.033),
        (-0.67, +0.142, 0.340, 0.038, 0.036),  # Paralever rear pivot knuckle neck
        (-0.75, +0.138, 0.324, 0.054, 0.040),
        (-0.80, +0.132, 0.318, 0.058, 0.042),
    ]
    p_secs = []
    for (px, py, pz, rz, ry) in para_stations:
        # Chamfered octagonal cast aluminum drive-shaft beam profile
        sec = []
        for k in range(10):
            a = 2.0 * math.pi * k / 10.0
            ca, sa = math.cos(a), math.sin(a)
            def sp(v): return (1.0 if v >= 0 else -1.0) * (abs(v) ** 0.78)
            sec.append((px, py + ry * sp(ca), pz + rz * sp(sa)))
        p_secs.append(sec)
    H["loft"](bm, _ensure_outward_loft(p_secs), closed_loop=True, cap_ends=True)
    # Rear bevel-gear final drive drum housing + outer machined hub ring
    H["cyl"](bm, (REAR_AXLE.x, +0.072, REAR_AXLE.z), (REAR_AXLE.x, +0.172, REAR_AXLE.z), 0.074, 0.064, segs=24)
    H["torus"](bm, (REAR_AXLE.x, +0.172, REAR_AXLE.z), 0.048, 0.010, maj_seg=24, min_seg=8, axis='Y', profile_aspect=1.1)
    # Paralever rear pivot bolt boss
    H["cyl"](bm, (-0.67, +0.095, 0.340), (-0.67, +0.180, 0.340), 0.018, 0.018, segs=12)
    # Upper Paralever torque-reaction rod with clevis ends
    H["cyl"](bm, (-0.36, +0.112, 0.492), (-0.74, +0.138, 0.402), 0.011, 0.011, segs=10)
    H["cyl"](bm, (-0.36, +0.098, 0.492), (-0.36, +0.126, 0.492), 0.016, 0.016, segs=10)
    H["cyl"](bm, (-0.74, +0.122, 0.402), (-0.74, +0.154, 0.402), 0.016, 0.016, segs=10)
    # Swingarm front cross-pivot tube
    H["cyl"](bm, (-0.34, -0.105, 0.415), (-0.34, +0.135, 0.415), 0.030, 0.030, segs=16)
    H["finalize"]("REAR_Paralever_Swingarm", bm, "frame_silver", "rear",
                  "BMW Paralever 單搖臂與軸傳動", "OEM 33 17",
                  "左側專屬壓鑄鋁單搖臂軸傳動機構、防扭力拉桿與終傳齒輪箱（右側無搖臂，完整露出輪圈）。", (-0.28, 0.24, -0.05))

    bm = bmesh.new()
    # Damper rod + top ESA preload unit + spring perches + white 7-turn spring
    H["cyl"](bm, (-0.365, 0.0, 0.388), (-0.276, 0.0, 0.654), 0.019, 0.019, segs=14)
    H["cyl"](bm, (-0.290, 0.0, 0.614), (-0.278, 0.0, 0.650), 0.038, 0.034, segs=16)
    H["cyl"](bm, (-0.354, 0.0, 0.420), (-0.348, 0.0, 0.436), 0.038, 0.038, segs=16)
    H["helix"](bm, (-0.350, 0.0, 0.430), (-0.292, 0.0, 0.610), coil_r=0.036, wire_r=0.0072, turns=7, steps_per_turn=11)
    H["finalize"]("REAR_MonoShock", bm, "spring_white", "rear",
                  "後中置 ESA 電子避震器（白彈簧）", "OEM 33 53",
                  "實車白色後避震彈簧與電子預載阻尼總成。", (-0.18, 0.0, 0.16))

    # =========================================================================
    # 3. SCULPTED MUSCULAR FUEL TANK, RAM-AIR COWLS, FUEL CAP & FLUSH KNEE PADS
    # =========================================================================
    bm = bmesh.new()
    # 12-station multi-crease loft from rear seat junction (-0.24) to steering neck (+0.41)
    tank_xs = [-0.24, -0.19, -0.13, -0.06, 0.00, 0.06, 0.12, 0.18, 0.24, 0.30, 0.36, 0.41]
    tank_secs = []
    for x in tank_xs:
        ring = []
        # Bottom center -> right (-Y) flank up to top center -> left (+Y) flank down to bottom
        # 16 unique perimeter points around closed loop
        # s = 0 (bottom center), then right flank s=1/8..7/8, top center s=1, left flank s=7/8..1/8
        ring.append(_tank_flank_point(x, 0.0, 1.0))
        for k in range(1, 8):
            ring.append(_tank_flank_point(x, k / 8.0, -1.0))
        ring.append(_tank_flank_point(x, 1.0, 1.0))
        for k in range(7, 0, -1):
            ring.append(_tank_flank_point(x, k / 8.0, +1.0))
        tank_secs.append(ring)
    H["loft"](bm, _ensure_outward_loft(tank_secs), closed_loop=True, cap_ends=True)

    # Aggressive Swept Ram-Air Forward Cowls hugging headlight sides cleanly!
    cowl_stations = [
        # (x, y_in, y_out, z_bot, z_mid, z_top)
        (0.20, 0.105, 0.202, 0.785, 0.822, 0.895),
        (0.28, 0.112, 0.212, 0.778, 0.818, 0.885),
        (0.36, 0.115, 0.208, 0.772, 0.812, 0.875),
        (0.44, 0.112, 0.198, 0.768, 0.806, 0.865),
        (0.52, 0.104, 0.184, 0.768, 0.804, 0.855),
        (0.58, 0.098, 0.166, 0.772, 0.804, 0.844),
        (0.625, 0.102, 0.148, 0.778, 0.802, 0.832),  # Sharp ram-air intake snout!
    ]
    for sy in (-1, 1):
        c_secs = []
        for (cx_c, yin, yout, zb, zm, zt) in cowl_stations:
            ym = 0.5 * (yin + yout)
            sec = [
                (cx_c, sy * yin, zb + 0.008),
                (cx_c, sy * ym, zb),
                (cx_c, sy * (yout - 0.006), zb + 0.015),
                (cx_c, sy * yout, zm),                     # Sharp outer aerodynamic crease!
                (cx_c, sy * (yout - 0.018), zt - 0.012),
                (cx_c, sy * ym, zt),                       # Upper brow ridge
                (cx_c, sy * yin, zt - 0.014),
                (cx_c, sy * (yin - 0.008), zm),
            ]
            c_secs.append(sec)
        H["loft"](bm, _ensure_outward_loft(c_secs), closed_loop=True, cap_ends=True)

    H["finalize"]("BODY_FuelTank", bm, "paint_green", "body",
                  "深灰綠金屬烤漆油箱與強制進氣車頭整流罩", "OEM 16 11",
                  "實車專屬深墨灰綠金屬烤漆（Clearcoat 雙層金油反光），12 斷面立體折線油箱、中央脊線、膝部內凹槽與前伸 Ram-Air 進氣整流罩。",
                  (0.04, 0.0, 0.36), subsurf_levels=1)

    # Detailed Aviation CNC Fuel Cap with 6 perimeter Torx bolts & hinge
    bm = bmesh.new()
    cap_c = Vector((0.105, 0.0, 0.988))
    # Tilt slightly forward (~5 deg) to match tank crown
    n_cap = Vector((0.085, 0.0, 0.996)).normalized()
    H["cyl"](bm, cap_c - n_cap * 0.012, cap_c + n_cap * 0.008, 0.056, 0.053, segs=24)
    H["cyl"](bm, cap_c + n_cap * 0.006, cap_c + n_cap * 0.012, 0.039, 0.037, segs=22)
    # Key flap & front hinge tab
    H["box"](bm, (0.132, 0.0, 0.996), (0.022, 0.016, 0.008), rot=(0, 0.085, 0))
    # 6 stainless perimeter socket bolts
    for k in range(6):
        a = k * math.pi / 3.0 + math.pi / 6.0
        bx = cap_c.x + 0.046 * math.cos(a)
        by = cap_c.y + 0.046 * math.sin(a)
        bz = cap_c.z - 0.046 * math.cos(a) * 0.085
        p0 = (bx, by, bz + 0.004)
        p1 = (bx, by, bz + 0.011)
        H["cyl"](bm, p0, p1, 0.0038, 0.0038, segs=8)
    H["finalize"]("BODY_FuelCap", bm, "alu_bright", "body",
                  "航空快拆鋁合金油箱蓋", "OEM 16 11",
                  "油箱頂部 CNC 銀色航空油箱蓋，含六點外圍不鏽鋼螺絲與鎖蓋。", (0.04, 0.0, 0.50))

    # 100% Flush Sculpted Tank Knee Pads generated directly from _tank_flank_point!
    bm = bmesh.new()
    pad_xs = [-0.195, -0.160, -0.125, -0.090, -0.055, -0.020, +0.012]
    pad_ss = [0.16, 0.24, 0.33, 0.42, 0.51, 0.59]
    for sy in (-1, 1):
        base_grid = []
        for i, x in enumerate(pad_xs):
            fu = i / (len(pad_xs) - 1)
            # Natural ergonomic contour matching top_tank.jpg knee pad outline
            s_lo = 0.16 + 0.05 * (fu ** 1.4)
            s_hi = 0.56 + 0.04 * math.sin(fu * math.pi)
            row = []
            for j in range(len(pad_ss)):
                fv = j / (len(pad_ss) - 1)
                s_val = s_lo + (s_hi - s_lo) * fv
                row.append(_tank_flank_point(x, s_val, sy))
            base_grid.append(row)

        # Compute local outward normals and build flush inner (+0.0012m) & outer (+0.0062m chamfered at rim)
        nu_p, nv_p = len(base_grid), len(base_grid[0])
        p_outer = [[None] * nv_p for _ in range(nu_p)]
        p_inner = [[None] * nv_p for _ in range(nu_p)]
        hint = (0.0, sy * 1.0, 0.15)
        for i in range(nu_p):
            i0, i1 = max(0, i - 1), min(nu_p - 1, i + 1)
            for j in range(nv_p):
                j0, j1 = max(0, j - 1), min(nv_p - 1, j + 1)
                du = _v_sub(base_grid[i1][j], base_grid[i0][j])
                dv = _v_sub(base_grid[i][j1], base_grid[i][j0])
                n = _v_norm(_v_cross(du, dv))
                if _v_dot(n, hint) < 0.0:
                    n = _v_scale(n, -1.0)
                is_edge = (i == 0 or i == nu_p - 1 or j == 0 or j == nv_p - 1)
                th_out = 0.0032 if is_edge else 0.0062
                p_inner[i][j] = _v_sub(base_grid[i][j], _v_scale(n, 0.0015))
                p_outer[i][j] = _v_add(base_grid[i][j], _v_scale(n, th_out))
        _add_thick_grid(bm, p_outer, p_inner, uv_outer=False)
    H["finalize"]("BODY_TankKneePads", bm, "rubber_grip", "body",
                  "黑色止滑油箱貼（Knee Grip）", "改裝件 / Pad",
                  "精準服貼於油箱兩側膝部凹槽曲面之霧面防滑止滑貼（零縫隙零突兀）。", (0.0, 0.0, 0.42))

    # =========================================================================
    # 4. SCULPTED CURVED TAPERED K1300R SIDE FAIRINGS (CRISP 0..1 OUTER UV!)
    # =========================================================================
    bm = bmesh.new()
    # 9 longitudinal stations following the silver bridge frame line & tank shoulder!
    # (u_frac, x_bot, z_bot, x_top, z_top, y_bot, y_mid_bulge, y_top)
    fairing_prof = [
        (0.000, -0.055, 0.652, -0.015, 0.735, 0.190, 0.200, 0.184),
        (0.125,  0.005, 0.658,  0.042, 0.778, 0.196, 0.210, 0.192),
        (0.250,  0.070, 0.662,  0.105, 0.812, 0.198, 0.218, 0.196),  # Dimples zone
        (0.375,  0.138, 0.660,  0.168, 0.828, 0.198, 0.220, 0.196),
        (0.500,  0.206, 0.650,  0.228, 0.826, 0.196, 0.218, 0.192),
        (0.625,  0.274, 0.638,  0.288, 0.812, 0.192, 0.214, 0.186),  # BMW roundel + K1300R zone
        (0.750,  0.340, 0.624,  0.348, 0.794, 0.186, 0.206, 0.180),
        (0.875,  0.402, 0.612,  0.404, 0.774, 0.178, 0.194, 0.172),
        (1.000,  0.460, 0.606,  0.452, 0.754, 0.168, 0.178, 0.162),  # Swept front nose
    ]
    nv_f = 6
    for sy in (-1, 1):
        # Right side (-Y): u=0 at rear (-X) -> u=1 at front (+X) (K1300R at front, reads L->R!)
        # Left side  (+Y): u=0 at front (+X) -> u=1 at rear (-X) (K1300R reads L->R, never mirrored!)
        ordered = fairing_prof if sy < 0 else list(reversed(fairing_prof))
        outer_g = []
        for (_, xb, zb, xt, zt, yb, ym, yt) in ordered:
            row = []
            for j in range(nv_f):
                fv = j / (nv_f - 1)
                px = xb + (xt - xb) * fv
                pz = zb + (zt - zb) * fv
                # Smooth outward belly arch across vertical profile
                arch_y = (1.0 - fv) * yb + fv * yt + (ym - 0.5 * (yb + yt)) * math.sin(fv * math.pi)
                row.append((px, sy * arch_y, pz))
            outer_g.append(row)
        inner_g = _offset_grid_normals(outer_g, 0.014, (0.0, sy * 1.0, 0.0))
        _add_thick_grid(bm, outer_g, inner_g, uv_outer=True, edge_uv=(0.02, 0.02),
                        u_range=(0.0, 1.0), v_range=(0.0, 1.0))
    H["finalize"]("BODY_SideFairings_K1300R", bm, "side_fairing", "body",
                  "K1300R 消光灰立體弧面側飾板與 BMW 廠徽", "OEM 46 63",
                  "順應鋁合金橋式主車架弧線的立體雙曲面消光深灰導風板，印有白色 K1300R 字標與藍白 BMW 圓標。",
                  (0.14, 0.0, 0.24))

    # =========================================================================
    # 5. SCULPTED CARBON FIBER BELLY PAN / ENGINE SPOILER (BOAT-HULL LOFT)
    # =========================================================================
    bm = bmesh.new()
    # 10-station sculpted aerodynamic engine spoiler wrapping under headers & flaring up radiator cheeks!
    # (x, z_keel, z_top, w_keel, w_cheek, intake_pinch)
    belly_stations = [
        (-0.30, 0.168, 0.212, 0.088, 0.125, 0.000),  # Sleek rear winglet tail
        (-0.20, 0.156, 0.218, 0.112, 0.152, 0.000),
        (-0.08, 0.150, 0.228, 0.126, 0.168, 0.000),  # Low waist clearing black clutch cover
        (+0.04, 0.152, 0.248, 0.132, 0.178, 0.004),  # Clears Wunderlich sliders cleanly
        (+0.14, 0.156, 0.345, 0.134, 0.194, 0.010),  # Begins dramatic upward flare
        (+0.22, 0.160, 0.485, 0.132, 0.204, 0.014),  # Sculpted radiator side cheek
        (+0.30, 0.165, 0.558, 0.122, 0.202, 0.012),  # High carbon radiator shroud
        (+0.38, 0.170, 0.548, 0.106, 0.186, 0.008),  # Swept forward cheek edge
        (+0.44, 0.176, 0.445, 0.082, 0.148, 0.004),  # Narrowing toward prow
        (+0.478, 0.188, 0.310, 0.042, 0.086, 0.000), # Pointed aerodynamic chin prow (clears front tire!)
    ]
    b_outer = []
    for (bx, zk, zt, wk, wc, pinch) in belly_stations:
        h = zt - zk
        # 13 symmetric cross-section points from right top (-Y) -> keel (0) -> left top (+Y)
        half_pts = [
            (0.0, zk - 0.006),
            (wk * 0.48, zk),
            (wk * 0.90, zk + 0.016),
            (wk * 1.05 - pinch * 0.5, zk + h * 0.26),
            (wc * 0.94 - pinch, zk + h * 0.50),       # Sculpted lower-side aerodynamic crease
            (wc * 1.00, zk + h * 0.78),               # Outer radiator cheek flare
            (wc * 0.92, zt),                          # Top chamfered rim
        ]
        row = [(bx, -ym, zm) for (ym, zm) in reversed(half_pts[1:])] + [(bx, ym, zm) for (ym, zm) in half_pts]
        b_outer.append(row)
    b_inner = []
    for i, row in enumerate(b_outer):
        row_in = []
        for k, p in enumerate(row):
            s = (k / (len(row) - 1)) * 2.0 - 1.0  # -1..+1
            n_out = _v_norm((0.0, s * 0.92, -(1.0 - abs(s) * 0.85)))
            row_in.append(_v_sub(p, _v_scale(n_out, 0.006)))
        b_inner.append(row_in)
    _add_thick_grid(bm, b_outer, b_inner, uv_outer=True, u_range=(0.0, 2.5), v_range=(0.0, 2.5))
    H["finalize"]("BODY_BellyPan_Carbon", bm, "carbon", "body",
                  "大片亮面碳纖維引擎下導流（Belly Pan）", "改裝件 / Carbon",
                  "實車最具辨識度之船底式大型 2×2 斜紋亮面碳纖維下導流、水箱雙側包覆翼與前尖下巴。",
                  (0.16, 0.0, -0.28), subsurf_levels=1)

    # =========================================================================
    # 6. ASYMMETRIC PREDATOR HEADLIGHT MASK, LENSES, DOUBLE-BUBBLE WINDSCREEN & GUARD
    # =========================================================================
    bm = bmesh.new()
    # 6a. Sculpted asymmetric Predator headlight shroud (wider/taller on -Y low-beam, sleeker on +Y high-beam)
    hl_stations = [
        (0.545, 0.82),
        (0.568, 0.94),
        (0.598, 1.00),
        (0.630, 0.99),
        (0.652, 0.94),
        (0.664, 0.88),
    ]
    hl_secs = []
    for (hx, sc) in hl_stations:
        ring = []
        for k in range(16):
            a = 2.0 * math.pi * k / 16.0
            ca, sa = math.cos(a), math.sin(a)
            # Asymmetric envelope: -Y side (ca < 0) taller & squarer for rectangular low-beam;
            # +Y side (ca > 0) slightly rounder & trimmer for circular high-beam!
            def sp(v, p): return (1.0 if v >= 0 else -1.0) * (abs(v) ** p)
            if ca < 0:
                ry = 0.128 * sc
                rz = 0.056 * sc
                py = ry * sp(ca, 0.72)
                pz = 0.844 + rz * sp(sa, 0.72)
            else:
                ry = 0.120 * sc
                rz = 0.049 * sc
                py = ry * sp(ca, 0.84)
                pz = 0.844 + rz * sp(sa, 0.86)
            # Subtle angry Predator brow dip at top center
            if sa > 0.5 and abs(ca) < 0.4:
                pz -= 0.008 * (1.0 - abs(ca) / 0.4) * sc
            ring.append((hx, py, pz))
        hl_secs.append(ring)
    H["loft"](bm, _ensure_outward_loft(hl_secs), closed_loop=True, cap_ends=True)

    # Twin recessed dark bezel rings around low-beam (-Y) & high-beam (+Y)
    H["torus"](bm, (0.656, -0.044, 0.844), 0.046, 0.009, maj_seg=22, min_seg=8, axis='X', profile_aspect=1.15)
    H["torus"](bm, (0.656, +0.064, 0.844), 0.038, 0.008, maj_seg=20, min_seg=8, axis='X', profile_aspect=1.0)

    # Sculpted double-slotted side cheek gills (matching naked_right_2.jpg & touring_front_right_45.jpg!)
    for sy in (-1, 1):
        # Upper & lower swept gill rails
        H["box"](bm, (0.592, sy * 0.136, 0.878), (0.095, 0.022, 0.014), rot=(0, +0.20, sy * 0.08))
        H["box"](bm, (0.582, sy * 0.136, 0.822), (0.092, 0.022, 0.014), rot=(0, +0.20, sy * 0.08))
        # Backing recess plate
        H["box"](bm, (0.586, sy * 0.128, 0.850), (0.088, 0.010, 0.058), rot=(0, +0.20, sy * 0.08))
        # 3 angled louver bars creating 2 crisp diagonal side vent slots!
        for gx in (0.556, 0.586, 0.616):
            H["box"](bm, (gx, sy * 0.141, 0.850), (0.014, 0.016, 0.056), rot=(0, 0.32, 0))
        # Outboard LED fog lamp mounting bracket + matte black cylindrical housing pod
        H["box"](bm, (0.606, sy * 0.150, 0.848), (0.020, 0.042, 0.014))
        H["cyl"](bm, (0.596, sy * 0.172, 0.848), (0.638, sy * 0.172, 0.848), 0.022, 0.021, segs=16)
        # Compact lower stalk front LED turn signals (visible in front_masked.jpg!)
        H["cyl"](bm, (0.558, sy * 0.132, 0.766), (0.562, sy * 0.195, 0.768), 0.007, 0.008, segs=8)
        H["box"](bm, (0.566, sy * 0.200, 0.768), (0.018, 0.036, 0.013), rot=(0, 0, sy * -0.15))

    H["finalize"]("BODY_HeadlightHousing", bm, "engine_black", "body",
                  "K1300R 不對稱雙眼大燈面罩與霧燈座", "OEM 63 12",
                  "K1300R 侵略性不對稱掠食者大燈面罩、雙斜開孔側腮散熱格柵與雙側外掛 LED 霧燈筒身。",
                  (0.48, 0.0, 0.24), bevel_w=0.003)

    # Asymmetric Emissive Lenses: Large rounded-rect low-beam (-Y), Circular high-beam (+Y), Parking eyebrow, Twin LED fogs
    bm = bmesh.new()
    # Large rounded-rectangular low-beam dome (-Y)
    lb_secs = []
    for (lx, sc) in [(0.654, 1.00), (0.664, 0.94), (0.672, 0.72), (0.675, 0.25)]:
        ring = []
        for k in range(16):
            a = 2.0 * math.pi * k / 16.0
            ca, sa = math.cos(a), math.sin(a)
            def sp(v): return (1.0 if v >= 0 else -1.0) * (abs(v) ** 0.66)
            ring.append((lx, -0.044 + 0.052 * sc * sp(ca), 0.844 + 0.035 * sc * sp(sa)))
        lb_secs.append(ring)
    H["loft"](bm, _ensure_outward_loft(lb_secs), closed_loop=True, cap_ends=True)

    # Smaller circular high-beam projector dome (+Y)
    H["sphere"](bm, (0.656, +0.064, 0.844), (0.018, 0.034, 0.034), segs=18, rings=10)
    # Lower eyebrow parking light pill (matching front_masked.jpg!)
    H["sphere"](bm, (0.660, +0.014, 0.799), (0.012, 0.022, 0.008), segs=14, rings=8)
    # Twin outboard circular LED fog lamp lenses
    for sy in (-1, 1):
        H["sphere"](bm, (0.636, sy * 0.172, 0.848), (0.010, 0.0175, 0.0175), segs=14, rings=8)
    H["finalize"]("BODY_HeadlightLenses", bm, "headlight_on", "body",
                  "不對稱大燈燈具、小燈與雙側 LED 霧燈", "OEM 63 12",
                  "右側大型圓角矩形近光燈、左側圓形遠光燈、下眉日行小燈與左右 LED 輔助霧燈（支援一鍵亮燈）。",
                  (0.58, 0.0, 0.26))

    # Double-Bubble Dark Smoked Sport Windscreen (10x11 double-walled shell!)
    bm = bmesh.new()
    ws_outer = []
    nu_ws, nv_ws = 10, 11
    for i in range(nu_ws):
        fu = i / (nu_ws - 1)  # 0=bottom at headlight brow, 1=top parabolic apex
        x_base = 0.648 - 0.195 * (fu ** 1.06)
        z_base = 0.892 + 0.242 * (fu ** 0.94)
        # Side wind-deflector wing flare near lower-mid, tapering smoothly to rounded apex
        w = 0.164 * (1.0 - 0.56 * (fu ** 1.85)) + 0.014 * math.sin(fu * math.pi)
        row = []
        for j in range(nv_ws):
            s = (j / (nv_ws - 1)) * 2.0 - 1.0  # -1..+1
            # Wrap-around curvature + raised central double-bubble aerodynamic dome!
            wrap_x = -0.056 * (s * s) * (1.0 - 0.35 * fu)
            bubble = 0.026 * math.exp(-(s / 0.44) ** 2) * math.sin(fu * math.pi)
            z_arch = -0.024 * (s * s) * (0.45 + 0.55 * fu) + 0.014 * math.exp(-(s / 0.44) ** 2) * math.sin(fu * math.pi)
            row.append((x_base + wrap_x + bubble, s * w, z_base + z_arch))
        ws_outer.append(row)
    ws_inner = _offset_grid_normals(ws_outer, 0.0045, (0.78, 0.0, 0.62))
    _add_thick_grid(bm, ws_outer, ws_inner, uv_outer=False)
    H["finalize"]("BODY_Windscreen_Smoked", bm, "windscreen", "body",
                  "雙氣泡燻黑運動風鏡", "OEM 46 63",
                  "高透亮深燻黑雙氣泡運動型風鏡，中央隆起氣流導槽有效降低胸口風壓。",
                  (0.48, 0.0, 0.42), subsurf_levels=1)

    # 4 Bright Silver Windscreen Mounting Bolts seated flush on the windscreen
    bm = bmesh.new()
    for (i_idx, j_idx) in [(1, 2), (1, 8), (4, 2), (4, 8)]:
        p = ws_outer[i_idx][j_idx]
        p_in = ws_inner[i_idx][j_idx]
        n = _v_norm(_v_sub(p, p_in))
        H["cyl"](bm, _v_sub(p_in, _v_scale(n, 0.002)), _v_add(p, _v_scale(n, 0.0045)), 0.0068, 0.0056, segs=12)
    H["finalize"]("BODY_Windscreen_Bolts", bm, "alu_bright", "body",
                  "風鏡不鏽鋼固定螺絲組（4顆）", "OEM 46 63",
                  "燻黑風鏡正面四點亮銀不鏽鋼固定螺栓。", (0.48, 0.0, 0.42))

    # Gently Curved Brushed-Silver Chevron Oil Cooler Guard beneath headlight
    bm = bmesh.new()
    og_outer = []
    nu_og, nv_og = 7, 3
    for i in range(nu_og):
        fu = i / (nu_og - 1)
        s = fu * 2.0 - 1.0  # -1 (-Y right) .. +1 (+Y left)
        y = s * 0.106
        curve_x = -0.013 * (s * s)  # Subtle convex V-curve matching front_masked.jpg!
        row = []
        for j in range(nv_og):
            fv = j / (nv_og - 1)
            px = 0.598 + curve_x - 0.016 * fv
            pz = 0.678 + 0.086 * fv
            row.append((px, y, pz))
        og_outer.append(row)
    og_inner = _offset_grid_normals(og_outer, 0.005, (1.0, 0.0, 0.18))
    _add_thick_grid(bm, og_outer, og_inner, uv_outer=True, edge_uv=(0.04, 0.04),
                    u_range=(0.0, 1.0), v_range=(0.0, 1.0))
    # Upper mounting flange tabs
    for sy in (-1, 1):
        H["box"](bm, (0.576, sy * 0.072, 0.772), (0.020, 0.022, 0.014), rot=(0, -0.18, 0))
    H["finalize"]("ENG_OilCoolerGuard", bm, "oil_guard", "body",
                  "銀色鏤空鋁合金油冷排護網", "改裝件 / Guard",
                  "實車頭燈下方專屬微弧形 V 型斜紋雷切銀色油冷排護網。", (0.52, 0.0, 0.08), (0.54, 0.0, 0.10))

    # =========================================================================
    # 7. SCULPTED SEAT, CARBON TAIL COWLS, WEDGE LED TAILLIGHT, FENDER & PLATE
    # =========================================================================
    bm = bmesh.new()
    # 12-station ergonomic two-tier stepped leather saddle
    # (x, z_bot, z_top, half_width, dish_dip)
    seat_stations = [
        (-0.22, 0.718, 0.790, 0.096, 0.000),  # Tucks cleanly into rear tank base
        (-0.29, 0.704, 0.778, 0.128, 0.006),
        (-0.37, 0.698, 0.774, 0.146, 0.009),  # Rider deep pocket
        (-0.45, 0.706, 0.782, 0.150, 0.007),
        (-0.51, 0.720, 0.802, 0.146, 0.003),  # Lumbar bolster base
        (-0.56, 0.736, 0.842, 0.140, 0.000),  # Crisp upward step!
        (-0.62, 0.754, 0.876, 0.136, -0.004), # Raised pillion bolster crest
        (-0.70, 0.770, 0.884, 0.132, -0.006),
        (-0.78, 0.786, 0.884, 0.124, -0.005),
        (-0.86, 0.802, 0.878, 0.108, -0.003),
        (-0.92, 0.816, 0.868, 0.086, 0.000),
        (-0.96, 0.826, 0.854, 0.056, 0.000),  # Clean tapered rear nose
    ]
    s_secs = []
    for (sx, zb, zt, w, dip) in seat_stations:
        zm = 0.5 * (zb + zt)
        h = zt - zb
        # 14-point ergonomic rounded bolster cross-section
        half_p = [
            (0.0, zb),
            (w * 0.62, zb + h * 0.08),
            (w * 0.94, zb + h * 0.28),
            (w * 1.00, zm + h * 0.06),
            (w * 0.88, zt - h * 0.14),
            (w * 0.56, zt + 0.006),
            (0.0, zt + 0.008 - dip),
        ]
        # Wind right (-Y) -> top -> left (+Y) -> bottom
        ring = [(sx, 0.0, zb)]
        for (ym, zm_p) in half_p[1:-1]:
            ring.append((sx, -ym, zm_p))
        ring.append((sx, 0.0, half_p[-1][1]))
        for (ym, zm_p) in reversed(half_p[1:-1]):
            ring.append((sx, +ym, zm_p))
        s_secs.append(ring)
    H["loft"](bm, _ensure_outward_loft(s_secs), closed_loop=True, cap_ends=True)
    H["finalize"]("BODY_Seat", bm, "seat_leather", "body",
                  "一體式雙階人體工學防滑皮革坐墊", "OEM 52 53",
                  "低座高凹槽騎士座與明顯隆起腰靠雙階皮革坐墊，流暢銜接油箱與車尾。",
                  (-0.14, 0.0, 0.38), subsurf_levels=1)

    # Sculpted Carbon Fiber Rear Tail Cowls + Undertail Pan wrapping into wedge taillight
    bm = bmesh.new()
    tail_stations = [
        # (x, y_in, y_out, z_bot, z_mid, z_top)
        (-0.54, 0.088, 0.132, 0.718, 0.742, 0.778),
        (-0.64, 0.094, 0.144, 0.732, 0.766, 0.808),
        (-0.74, 0.092, 0.142, 0.750, 0.788, 0.830),
        (-0.84, 0.082, 0.130, 0.768, 0.806, 0.844),
        (-0.93, 0.062, 0.106, 0.784, 0.818, 0.850),
        (-1.00, 0.036, 0.074, 0.796, 0.824, 0.848),
        (-1.045, 0.016, 0.044, 0.806, 0.824, 0.838),
    ]
    for sy in (-1, 1):
        t_secs = []
        for (tx, yin, yout, zb, zm, zt) in tail_stations:
            ym = 0.5 * (yin + yout)
            sec = [
                (tx, sy * yin, zb + 0.008),
                (tx, sy * ym, zb),
                (tx, sy * yout, zm - 0.006),
                (tx, sy * (yout - 0.008), zm + 0.016),
                (tx, sy * ym, zt),
                (tx, sy * yin, zt - 0.012),
            ]
            t_secs.append(sec)
        H["loft"](bm, _ensure_outward_loft(t_secs), closed_loop=True, cap_ends=True)
    # Sleek carbon undertail pan bridging left & right cowls cleanly
    ut_secs = [
        [(-0.68, -0.092, 0.742), (-0.68, 0.0, 0.734), (-0.68, +0.092, 0.742), (-0.68, 0.0, 0.754)],
        [(-0.84, -0.082, 0.772), (-0.84, 0.0, 0.764), (-0.84, +0.082, 0.772), (-0.84, 0.0, 0.784)],
        [(-1.00, -0.046, 0.798), (-1.00, 0.0, 0.792), (-1.00, +0.046, 0.798), (-1.00, 0.0, 0.808)],
    ]
    H["loft"](bm, _ensure_outward_loft(ut_secs), closed_loop=True, cap_ends=True)
    H["finalize"]("BODY_TailCarbon", bm, "carbon", "body",
                  "碳纖維尾殼側護蓋與下飾板", "改裝件 / Carbon",
                  "實車後座兩側流線收窄 2×2 亮面斜紋碳纖維尾殼，無縫包覆車尾楔形尾燈。",
                  (-0.34, 0.0, 0.22), subsurf_levels=1)

    # Sharp Sculpted Wedge LED Taillight (matching rear_right_masked.jpg!)
    bm = bmesh.new()
    tl_secs = [
        # Tapered V-arrow wedge tucked cleanly between carbon tail cowls
        [(-0.985, 0.0, 0.792), (-0.985, -0.042, 0.804), (-0.985, -0.064, 0.838), (-0.985, 0.0, 0.854), (-0.985, +0.064, 0.838), (-0.985, +0.042, 0.804)],
        [(-1.022, 0.0, 0.788), (-1.022, -0.036, 0.802), (-1.022, -0.056, 0.836), (-1.022, 0.0, 0.856), (-1.022, +0.056, 0.836), (-1.022, +0.036, 0.802)],
        [(-1.054, 0.0, 0.794), (-1.054, -0.022, 0.806), (-1.054, -0.034, 0.832), (-1.054, 0.0, 0.848), (-1.054, +0.034, 0.832), (-1.054, +0.022, 0.806)],
        [(-1.066, 0.0, 0.804), (-1.066, -0.008, 0.812), (-1.066, -0.012, 0.826), (-1.066, 0.0, 0.834), (-1.066, +0.012, 0.826), (-1.066, +0.008, 0.812)],
    ]
    H["loft"](bm, _ensure_outward_loft(tl_secs), closed_loop=True, cap_ends=True)
    H["finalize"]("BODY_TailLight", bm, "taillight_red", "body",
                  "LED 楔形高亮度尾燈", "OEM 63 21",
                  "銳利楔形紅光 LED 尾燈總成，緊密嵌合於碳纖維尾殼末端。", (-0.42, 0.0, 0.24))

    # Clean Rear Fender, Plate Bracket & Rear Turn Signals (strictly in front of red plate!)
    bm = bmesh.new()
    # Upper contoured fender stalk descending from undertail
    H["box"](bm, (-1.022, 0.0, 0.742), (0.024, 0.096, 0.105), rot=(0, 0.36, 0))
    # Plate backing bracket cleanly offset +X from the plate so zero z-fighting!
    H["box"](bm, (-1.084, 0.0, 0.652), (0.014, 0.165, 0.095), rot=(0, 0.36, 0))
    # License plate lamp hood above plate
    H["box"](bm, (-1.068, 0.0, 0.736), (0.036, 0.068, 0.020), rot=(0, 0.18, 0))
    # Left & right rear LED turn signals
    for sy in (-1, 1):
        H["cyl"](bm, (-1.032, sy * 0.045, 0.748), (-1.038, sy * 0.120, 0.748), 0.007, 0.008, segs=8)
        H["box"](bm, (-1.040, sy * 0.130, 0.748), (0.018, 0.036, 0.013))
    H["finalize"]("BODY_RearFender", bm, "engine_black", "body",
                  "後牌照架與 LED 後方向燈組", "OEM 46 62",
                  "車尾俐落短牌照架、牌照燈罩與雙側後方向燈座。", (-0.46, 0.0, 0.16))

    # Crisp Unobstructed Taiwan Red License Plate 'K1300R'
    bm = bmesh.new()
    H["panel"](bm,
               (-1.125, +0.125, 0.578), (-1.125, -0.125, 0.578),
               (-1.072, -0.125, 0.718), (-1.072, +0.125, 0.718), thickness=0.005)
    H["finalize"]("BODY_LicensePlate_K1300R", bm, "plate_k1300r", "body",
                  "台灣重機紅牌（客製 K1300R）", "Custom Plate",
                  "無遮擋客製台灣紅底白字大型重機金屬車牌：K1300R。", (-0.58, 0.0, 0.14))

    # =========================================================================
    # 8. HANDLEBARS, CNC TRIPLE CLAMP, SCULPTED TEARDROP MIRRORS & TWIN-DIAL COCKPIT
    # =========================================================================
    bm = bmesh.new()
    # Sculpted forked CNC silver upper triple clamp + central steering nut cap
    H["box"](bm, (0.402, 0.0, 0.900), (0.088, 0.215, 0.022), rot=(0, +0.18, 0))
    H["cyl"](bm, (0.404, 0.0, 0.908), (0.400, 0.0, 0.922), 0.022, 0.019, segs=18)
    for sy in (-1, 1):
        # Forged angled clip-on handlebar risers & tubes
        H["cyl"](bm, (0.400, sy * 0.085, 0.910), (0.372, sy * 0.158, 0.928), 0.017, 0.015, segs=14)
        H["cyl"](bm, (0.372, sy * 0.158, 0.928), (0.328, sy * 0.340, 0.948), 0.014, 0.012, segs=14)
        # Curved aluminum brake & clutch levers
        H["tube"](bm, [
            (0.378, sy * 0.232, 0.935),
            (0.390, sy * 0.285, 0.938),
            (0.378, sy * 0.342, 0.942),
            (0.362, sy * 0.366, 0.944),
        ], [0.0055, 0.005, 0.0048, 0.007], segs=8, cap=True)
        # Mirror stalk + ball joint knuckle
        H["cyl"](bm, (0.370, sy * 0.212, 0.944), (0.360, sy * 0.260, 1.032), 0.0065, 0.0060, segs=10)
        H["cyl"](bm, (0.360, sy * 0.260, 1.032), (0.352, sy * 0.336, 1.132), 0.0060, 0.0055, segs=10)
        H["sphere"](bm, (0.352, sy * 0.336, 1.132), (0.011, 0.011, 0.011), segs=10, rings=8)
        # Sculpted 6-station teardrop-facet silver mirror housing (matching front_masked.jpg!)
        m_secs = []
        # Stations along mirror width from pointed inner tip (sy*0.295) to broad rounded outer wing (sy*0.425)
        m_prof = [
            (0.00, 0.006, 0.008, 0.000),
            (0.18, 0.014, 0.024, 0.004),
            (0.42, 0.020, 0.036, 0.008),
            (0.68, 0.022, 0.044, 0.012),
            (0.88, 0.018, 0.038, 0.014),
            (1.00, 0.007, 0.016, 0.015),
        ]
        for (mf, rx_m, rz_m, dz_m) in m_prof:
            my = sy * (0.296 + mf * 0.132)
            mx = 0.362 - mf * 0.024  # Swept gently back toward rider
            mz = 1.124 + dz_m
            ring = []
            for k in range(10):
                a = 2.0 * math.pi * k / 10.0
                ca, sa = math.cos(a), math.sin(a)
                # Slightly flatter rear glass face (-X), domed aerodynamic front silver shell (+X)
                dx = rx_m * (1.25 * ca if ca > 0 else 0.55 * ca)
                dz = rz_m * sa
                ring.append((mx + dx, my, mz + dz))
            m_secs.append(ring)
        H["loft"](bm, _ensure_outward_loft(m_secs), closed_loop=True, cap_ends=True)
    H["finalize"]("BODY_Handlebars_Mirrors", bm, "alu_bright", "body",
                  "銀色三角台、手把、拉桿與水滴型後視鏡", "OEM 32 71",
                  "CNC 銀灰鍛造上三角台、寬把、雙側拉桿與實車流線水滴型銀殼後視鏡。",
                  (0.28, 0.0, 0.46), bevel_w=0.002)

    bm = bmesh.new()
    for sy in (-1, 1):
        # Rubber handgrips + flange collars + bar-end weights
        H["cyl"](bm, (0.352, sy * 0.242, 0.935), (0.314, sy * 0.372, 0.952), 0.0175, 0.0170, segs=14)
        H["cyl"](bm, (0.354, sy * 0.238, 0.934), (0.350, sy * 0.248, 0.936), 0.023, 0.023, segs=14)
        H["cyl"](bm, (0.314, sy * 0.372, 0.952), (0.306, sy * 0.398, 0.955), 0.0155, 0.0135, segs=12)
        # Switchgear control pods
        H["box"](bm, (0.362, sy * 0.222, 0.934), (0.042, 0.034, 0.044), rot=(0, 0, sy * -0.25))
    # Right brake & left clutch fluid reservoir cups
    H["cyl"](bm, (0.390, -0.175, 0.952), (0.390, -0.175, 0.996), 0.019, 0.020, segs=14)
    H["cyl"](bm, (0.390, +0.175, 0.950), (0.390, +0.175, 0.988), 0.016, 0.017, segs=14)
    # Sculpted Twin-Dial BMW K1300R Instrument Cluster (asym. dual gauges + side LCD + glare visor!)
    H["box"](bm, (0.502, 0.0, 0.958), (0.068, 0.168, 0.066), rot=(0, 0.56, 0))
    # Twin circular gauge bezel housings facing rider (-X, +Z)
    n_g = Vector((-0.82, 0.0, 0.57)).normalized()
    for (gy, gr) in [(-0.042, 0.036), (+0.038, 0.033)]:
        gc = Vector((0.494, gy, 0.964))
        H["cyl"](bm, gc - n_g * 0.012, gc + n_g * 0.014, gr, gr * 0.94, segs=18)
    # Top instrument sun-visor brow
    H["box"](bm, (0.512, 0.0, 1.002), (0.072, 0.174, 0.012), rot=(0, 0.42, 0))
    H["finalize"]("BODY_Cockpit_Grips", bm, "rubber_grip", "body",
                  "雙環數位儀表總成、握把與煞車油杯", "OEM 62 11",
                  "K1300R 雙環類比數位儀表與遮陽罩、防滑握把、開關總成、平衡端子與煞車油杯。",
                  (0.34, 0.0, 0.50), bevel_w=0.002)

    # =========================================================================
    # 9. REMOVABLE BMW MOTORRAD SPORT EXPANDABLE DUAL PANNIERS
    # =========================================================================
    def build_sport_pannier(side_sign, name_prefix, label_zh):
        # Cleanly tilted upward rearward (+0.26 rad) to follow tail & clear Two Brothers exhaust by >110mm!
        cx, cy, cz = -0.77, side_sign * 0.280, 0.742
        tilt = +0.26

        # 9a. Multi-section Faceted-Ergonomic Silver Clamshell (10 stations x 14 ring pts!)
        bm_shell = bmesh.new()
        us = [-0.98, -0.84, -0.62, -0.36, -0.10, +0.16, +0.42, +0.66, +0.86, +0.98]
        sh_secs = []
        for u in us:
            ring = [_pannier_point(cx, cy, cz, side_sign, tilt, u, 2.0 * math.pi * k / 14.0) for k in range(14)]
            sh_secs.append(ring)
        H["loft"](bm_shell, _ensure_outward_loft(sh_secs), closed_loop=True, cap_ends=True)
        H["finalize"](f"{name_prefix}_Shell", bm_shell, "pannier_shell", "pannier",
                      f"{label_zh}（銀灰多切面伸縮箱體）", "OEM 71 60",
                      "BMW Motorrad 原廠 Sport 可擴充側箱多斷面人體工學銀灰外殼（可一鍵拆除／安裝，與兄弟管保持完美安全間距）。",
                      (-0.18, side_sign * 0.52, 0.18), subsurf_levels=1)

        # 9b. Matte Black Inner Half, Dual Flush Vertical Rib Straps, Wrap-Around Bumper, Carry Handle & Latch
        bm_rib = bmesh.new()
        # Matte black expandable inner backing shell (tucked seamlessly behind silver clamshell)
        in_secs = []
        for u in [-0.94, -0.65, -0.25, +0.20, +0.62, +0.92]:
            ring = []
            for k in range(12):
                p = _pannier_point(cx, cy - side_sign * 0.036, cz, side_sign, tilt, u, 2.0 * math.pi * k / 12.0)
                ring.append(p)
            in_secs.append(ring)
        H["loft"](bm_rib, _ensure_outward_loft(in_secs), closed_loop=True, cap_ends=True)

        # Twin thick vertical matte black rib straps hugging the EXACT outer clamshell surface!
        for u_rib in (-0.28, +0.28):
            rib_pts = []
            for k in range(17):
                # Sweep cleanly around top, outer silver dome, and bottom
                ang = -math.pi * 0.62 + (k / 16.0) * (math.pi * 1.24)
                p = _pannier_point(cx, cy, cz, side_sign, tilt, u_rib, ang)
                # Offset gently outward from shell center along local radial
                radial = _v_norm((0.0, p[1] - cy, p[2] - cz))
                rib_pts.append(_v_add(p, _v_scale(radial, 0.008)))
            H["tube"](bm_rib, rib_pts, 0.0155, segs=10, cap=True)

        # Chunky Curved Wrap-Around Horizontal Bumper Bar hugging the rear corner & outer shell!
        bump_pts = []
        # Sweep from rear-inner corner around rear tail (-1.0) and forward along outer clamshell (+0.74)
        for k in range(13):
            if k < 3:
                # Wrap cleanly around the rear end!
                frac_r = k / 3.0
                ang_b = math.pi * 0.55 - frac_r * math.pi * 0.58
                p = _pannier_point(cx, cy, cz, side_sign, tilt, -0.92 + 0.04 * frac_r, ang_b)
                out_dir = _v_norm((-0.75, side_sign * (0.2 + 0.8 * frac_r), -0.05))
                bump_pts.append(_v_add(p, _v_scale(out_dir, 0.012)))
            else:
                frac_f = (k - 3) / 9.0
                u_b = -0.88 + frac_f * 1.64  # -0.88 -> +0.76
                p = _pannier_point(cx, cy, cz, side_sign, tilt, u_b, -0.08)
                bump_pts.append((p[0], p[1] + side_sign * 0.011, p[2]))
        bump_radii = [0.018, 0.020, 0.022, 0.023, 0.024, 0.024, 0.024, 0.023, 0.022, 0.021, 0.019, 0.017, 0.014]
        H["tube"](bm_rib, bump_pts, bump_radii, segs=10, cap=True)

        # Integrated Top Carry Handle (arched grip bridge with hand clearance) + Rear Latch Housing
        ct, st = math.cos(tilt), math.sin(tilt)
        def loc_to_world(lx, ly, lz):
            return (cx + lx * ct + lz * st, cy + side_sign * ly, cz - lx * st + lz * ct)
        H["tube"](bm_rib, [
            loc_to_world(-0.085, -0.010, 0.130),
            loc_to_world(-0.068, -0.010, 0.162),
            loc_to_world( 0.000, -0.010, 0.168),
            loc_to_world(+0.068, -0.010, 0.162),
            loc_to_world(+0.085, -0.010, 0.130),
        ], [0.012, 0.013, 0.014, 0.013, 0.012], segs=8, cap=True)
        # Rear lock/latch housing block
        H["box"](bm_rib, loc_to_world(-0.145, -0.005, 0.116), (0.062, 0.048, 0.036), rot=(0, tilt, 0))

        H["finalize"](f"{name_prefix}_Straps", bm_rib, "pannier_black", "pannier",
                      f"{label_zh}（黑色護帶、環繞防撞樑與提把）", "OEM 71 60",
                      "BMW Sport 側箱貼合式雙直條護帶、後繞式弧形防撞護樑、頂部提把與後鎖扣總成。",
                      (-0.18, side_sign * 0.58, 0.20), bevel_w=0.002)

    build_sport_pannier(-1, "PANNIER_Right", "右側 BMW Sport 側箱")
    build_sport_pannier(+1, "PANNIER_Left",  "左側 BMW Sport 側箱")
