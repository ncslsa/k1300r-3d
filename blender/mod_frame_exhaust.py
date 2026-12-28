import bmesh
import math
from mathutils import Vector

def build_frame_exhaust(H):
    """Build BMW K1300R cast aluminum bridge frame, rear trellis subframe, luggage rack/rails,
    4-into-1 headers, OEM perforated heat shield, and Two Brothers Racing exhaust (upright badge!)."""

    # 1. Sculpted Cast Aluminum Main Bridge Frame
    bm = bmesh.new()
    for sy in (-1, 1):
        pts = [
            (0.43, sy * 0.082, 0.795),
            (0.26, sy * 0.152, 0.655),
            (0.04, sy * 0.174, 0.612),
            (-0.20, sy * 0.168, 0.592),
            (-0.33, sy * 0.154, 0.500),
            (-0.34, sy * 0.142, 0.355),
        ]
        H["tube"](bm, pts, [0.028, 0.039, 0.045, 0.047, 0.043, 0.033], segs=16)
        # Sculpted triangular engine hanger gusset dropping to Wunderlich mount
        H["cyl"](bm, (0.20, sy*0.158, 0.625), (0.14, sy*0.162, 0.480), 0.022, 0.020, segs=12)
        H["cyl"](bm, (0.01, sy*0.172, 0.605), (0.14, sy*0.162, 0.480), 0.022, 0.020, segs=12)
        # Rear pivot boss collar
        H["cyl"](bm, (-0.34, sy*0.125, 0.415), (-0.34, sy*0.172, 0.415), 0.036, 0.034, segs=18)
    # Cross bridge & steering head column
    H["cyl"](bm, (0.44, 0.0, 0.675), (0.39, 0.0, 0.875), 0.037, 0.035, segs=20)
    H["cyl"](bm, (-0.32, -0.145, 0.555), (-0.32, +0.145, 0.555), 0.024, 0.024, segs=14)
    H["finalize"]("FRAME_MainBridge", bm, "frame_silver", "exhaust",
                  "銀灰壓鑄鋁合金橋式主車架", "OEM 46 51",
                  "K1300R 寬幅雙翼樑鋁合金鑄造主車架與三角引擎吊耳補強結構。",
                  (0.0, 0.0, 0.09))

    # 2. Rear Black Subframe + Footpegs
    bm = bmesh.new()
    for sy in (-1, 1):
        H["cyl"](bm, (-0.31, sy*0.135, 0.585), (-0.95, sy*0.105, 0.815), 0.016, 0.014, segs=12)
        H["cyl"](bm, (-0.34, sy*0.135, 0.430), (-0.72, sy*0.125, 0.695), 0.015, 0.013, segs=12)
        H["cyl"](bm, (-0.52, sy*0.132, 0.640), (-0.58, sy*0.165, 0.500), 0.012, 0.010, segs=10)
        H["cyl"](bm, (-0.64, sy*0.128, 0.700), (-0.58, sy*0.165, 0.500), 0.012, 0.010, segs=10)
        # Rider & passenger footpegs
        H["cyl"](bm, (-0.36, sy*0.145, 0.340), (-0.36, sy*0.238, 0.340), 0.012, 0.011, segs=12)
        H["cyl"](bm, (-0.58, sy*0.165, 0.500), (-0.58, sy*0.228, 0.500), 0.010, 0.009, segs=10)
    H["finalize"]("FRAME_RearSubframe", bm, "engine_black", "exhaust",
                  "黑色副車架與腳踏總成", "OEM 46 51",
                  "鏤空強化後副車架、騎士腳踏與後座腳踏支架。",
                  (-0.18, 0.0, 0.16))

    # 3. Silver Aluminum Rider Heel Guards
    bm = bmesh.new()
    for sy in (-1, 1):
        H["box"](bm, (-0.39, sy*0.165, 0.415), (0.065, 0.010, 0.112), rot=(0, -0.35, 0))
    H["finalize"]("FRAME_HeelGuards", bm, "alu_bright", "exhaust",
                  "鋁合金騎士防燙護踵板", "OEM 46 71",
                  "腳踏上方銀色鍛造鋁護踵飾板。",
                  (-0.12, 0.0, -0.06), bevel_w=0.003)

    # 4. OEM Rear Luggage Rack & Quick-Release Side Pannier Mounting Rails
    bm = bmesh.new()
    H["box"](bm, (-0.98, 0.0, 0.878), (0.26, 0.21, 0.015))
    for sy in (-1, 1):
        H["tube"](bm, [(-0.74, sy*0.12, 0.80), (-0.86, sy*0.115, 0.862), (-1.04, sy*0.095, 0.875)], 0.011, segs=10)
        H["tube"](bm, [(-0.56, sy*0.145, 0.65), (-0.62, sy*0.165, 0.61), (-0.88, sy*0.165, 0.68), (-0.92, sy*0.125, 0.79)], 0.009, segs=10)
    H["finalize"]("FRAME_PannierRails_Rack", bm, "engine_black", "body",
                  "原廠後貨架與側箱快拆支架", "OEM 71 60",
                  "拆下側箱後保留之黑色鋁合金後貨架與 BMW Sport 側箱掛載鐵架。",
                  (-0.30, 0.0, 0.28), bevel_w=0.003)

    # 5. 4-into-2-into-1 Heat-Tinted Stainless Exhaust Headers & Mid-pipe
    bm = bmesh.new()
    for cy in (-0.112, -0.037, +0.037, +0.112):
        H["tube"](bm, [
            (0.24, cy, 0.435),
            (0.29, cy*0.85, 0.275),
            (0.14, cy*0.55, 0.192),
            (-0.22, -0.06, 0.200),
        ], 0.020, segs=12)
    H["tube"](bm, [
        (-0.22, -0.06, 0.200),
        (-0.42, -0.155, 0.255),
        (-0.62, -0.198, 0.348),
    ], [0.032, 0.030, 0.032], segs=16)
    H["finalize"]("EXHAUST_Headers_Midpipe", bm, "exhaust_pipe", "exhaust",
                  "4合1 不鏽鋼前段與中段排氣管", "OEM 18 11",
                  "高溫回火金屬質感四出頭段、三元催化匯流段與中段管路。",
                  (-0.08, -0.22, -0.20))

    # 6. OEM Silver Perforated Mid-Pipe Heat Shield
    bm = bmesh.new()
    H["tube"](bm, [(-0.43, -0.172, 0.265), (-0.58, -0.206, 0.332)], [0.044, 0.040], segs=16)
    H["finalize"]("EXHAUST_HeatShield", bm, "alu_bright", "exhaust",
                  "原廠開孔銀色中段防燙蓋", "OEM 18 12",
                  "中段集氣管與兄弟管銜接處的銀色金屬開孔防燙護蓋。",
                  (-0.16, -0.34, -0.10))

    # 7. Two Brothers Racing M-2 V.A.L.E. Brushed Titanium Muffler (UPRIGHT L-to-R Badge!)
    bm = bmesh.new()
    muf_p1 = Vector((-0.61, -0.208, 0.345))
    muf_p2 = Vector((-1.03, -0.238, 0.575))
    t_dir = (muf_p2 - muf_p1).normalized()
    out_dir = Vector((0, -1, 0))
    out_dir = (out_dir - t_dir * out_dir.dot(t_dir)).normalized()
    up_muf = t_dir.cross(out_dir).normalized()
    uv_layer = bm.loops.layers.uv.verify()
    segs = 32
    r_muf = 0.064
    r_rear, r_front = [], []
    for i in range(segs):
        a = 2 * math.pi * (i / segs - 0.5)
        radial = (out_dir * math.cos(a) + up_muf * math.sin(a)) * r_muf
        r_rear.append(bm.verts.new(muf_p2 + radial))
        r_front.append(bm.verts.new(muf_p1 + radial))
    for i in range(segs):
        inext = (i + 1) % segs
        v0, v1 = i / segs, (i + 1) / segs
        # u=0 at REAR (left when viewed from right -Y), u=1 at FRONT (right) -> upright text!
        f = bm.faces.new((r_rear[i], r_front[i], r_front[inext], r_rear[inext]))
        f.loops[0][uv_layer].uv = (0.0, v0)
        f.loops[1][uv_layer].uv = (1.0, v0)
        f.loops[2][uv_layer].uv = (1.0, v1)
        f.loops[3][uv_layer].uv = (0.0, v1)
    bm.faces.new(list(reversed(r_front)))
    bm.faces.new(r_rear)
    mid_muf = (muf_p1 + muf_p2) * 0.5
    H["cyl"](bm, mid_muf - t_dir*0.021, mid_muf + t_dir*0.021, r_muf + 0.005, r_muf + 0.005, segs=32)
    H["cyl"](bm, mid_muf + Vector((0, 0.01, 0.055)), (-0.58, -0.168, 0.51), 0.009, 0.009, segs=8)
    H["finalize"]("EXHAUST_TwoBrothers", bm, "exhaust_tbr", "exhaust",
                  "Two Brothers Racing 兄弟管（拉絲鈦合金筒）", "改裝件 / TBR",
                  "美製 Two Brothers Racing M-2 V.A.L.E. 圓筒排氣管、開孔鋁束環與經典黃黑廠徽。",
                  (-0.30, -0.44, -0.02))

    # 8. Carbon Fiber End-Cap & Dark Recessed Bore
    bm = bmesh.new()
    H["cyl"](bm, muf_p2, muf_p2 + t_dir*0.068, r_muf, r_muf*0.64, segs=28, cap=True)
    H["finalize"]("EXHAUST_CarbonTip", bm, "carbon", "exhaust",
                  "排氣管碳纖維尾蓋", "改裝件 / TBR",
                  "Two Brothers Racing 圓錐 2×2 斜紋碳纖維出口尾蓋。",
                  (-0.42, -0.50, 0.04))

    bm = bmesh.new()
    H["cyl"](bm, muf_p2 + t_dir*0.055, muf_p2 + t_dir*0.073, r_muf*0.44, r_muf*0.44, segs=22)
    H["finalize"]("EXHAUST_OutletBore", bm, "exhaust_bore", "exhaust",
                  "排氣管消音出口內口", "改裝件 / TBR",
                  "尾段黑化排氣出口內孔。",
                  (-0.44, -0.51, 0.05))
