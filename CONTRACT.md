# BMW K1300R V2 Multi-Agent Interface Contract

## Coordinate System (Blender Metric)
- `+X` = Front (front axle at `(0.793, 0.0, 0.304)`)
- `-X` = Rear  (rear axle at `(-0.792, 0.0, 0.318)`)
- `+Y` = Left  (Paralever single-sided swingarm & shaft drive side; NO exhaust!)
- `-Y` = Right (Two Brothers Racing exhaust & clutch side)
- `+Z` = Up    (ground contact = `0.0`)
- Engine origin: `EO = (-0.02, 0.0, 0.39)`, Cylinder tilt = `55°` forward from vertical:
  - `TILT_DIR  = (+0.81915, 0.0, +0.57358)` (along cylinder axis toward front-up)
  - `TILT_PERP = (-0.57358, 0.0, +0.81915)` (perpendicular, toward rear-up)

## Shared Material Keys (both Blender `MAT[key]` and WebGL2 `MATS[key]`)
- `paint_green` (deep metallic grey-green clearcoat)
- `carbon` (2x2 glossy twill carbon fiber)
- `side_fairing` (matte dark grey with BMW roundel + K1300R decal)
- `matte_dark_grey`
- `frame_silver` (satin gunmetal cast aluminum)
- `alu_bright` (bright CNC aluminum / steel)
- `engine_black` (deep satin black cast engine)
- `engine_steel` (machined forged pistons/crank/gears/clutch plates)
- `engine_bronze` (camshaft lobes / brass / copper windings)
- `engine_copper` (stator copper coil windings, reddish-copper metallic)
- `clutch_friction` (dark bronze-brown friction discs)
- `wheel_dark` (dark gunmetal sport wheel)
- `tire_rubber` (matte Pirelli tire)
- `seat_leather`
- `rubber_grip`
- `exhaust_tbr` (Two Brothers brushed titanium + emblem)
- `exhaust_pipe` (heat-tinted stainless header)
- `exhaust_bore` (matte black inner outlet)
- `brake_rotor` (cross-drilled floating stainless disc)
- `caliper_dark`
- `oil_guard` (silver chevron-slotted guard)
- `windscreen` (smoked transparent)
- `headlight_on` (emissive warm white)
- `taillight_red` (emissive red)
- `orange_reflector`
- `plate_k1300r` (Taiwan red plate `K1300R`)
- `wunderlich` (Wunderlich slider cap)
- `pannier_shell` (silver-grey BMW Sport shell)
- `pannier_black` (matte black ribs & bumper)
- `spring_white` (ESA shock white spring)
- `rad_core` (dark radiator fin core)
- `ignition_red` (coil boot accent / spark insulator ceramic white)
- `ceramic_white` (spark plug ceramic insulator)

## Blender Module Helper API (`H` dict passed into `build_*(H)`)
- `H["finalize"](name, bm, mat_key, group_id, label_zh, oem_code, desc, explode_vec, engine_explode_vec=None, smooth=True, bevel_w=0.0, subsurf_levels=0)`
- `H["box"](bm, center, size, rot=(0,0,0))`
- `H["cyl"](bm, p1, p2, r1, r2=None, segs=24, cap=True)`
- `H["sphere"](bm, center, scale, segs=24, rings=14, rot=(0,0,0))`
- `H["torus"](bm, center, major_r, minor_r, maj_seg=44, min_seg=16, axis='Y', profile_aspect=1.0)`
- `H["loft"](bm, sections, closed_loop=True, cap_ends=True)`
- `H["tube"](bm, pts, radii, segs=16, cap=True)`
- `H["helix"](bm, p1, p2, coil_r, wire_r, turns=7, steps_per_turn=12)`
- `H["panel"](bm, p_bl, p_br, p_tr, p_tl, thickness=0.005)`
- `H["disc"](bm, center, radius, thickness, normal_axis='+Y', segs=40)`

## WebGL2 JS Module Helper API (`addPart` and `mb` methods)
- `addPart(name, group, matKey, label, oem, desc, explodeB, engExplodeB, (mb) => { ... }, stage)`
- `mb` methods: `mb.box(c, s, rot)`, `mb.cyl(p1, p2, r1, r2, segs, cap)`, `mb.sphere(c, s, segs, rings, rot)`, `mb.torus(c, majR, minR, majSeg, minSeg, axis, aspect)`, `mb.loft(secs, closedLoop, capEnds)`, `mb.tube(pts, radii, segs, cap)`, `mb.helix(p1, p2, coilR, wireR, turns, spt)`, `mb.panel(p0, p1, p2, p3, thick)`, `mb.disc(c, r, thick, axis, segs)`, `mb.gear(p1, p2, pitchR, teeth, thick)` (we will provide `mb.gear` too!).
- Note on `mb.loft`: passes Blender `[x,y,z]` arrays; `addPart` converts `explodeB` & `engExplodeB` via `b2gl()`.
- `mb.addQuad(v0, v1, v2, v3, uv0, uv1, uv2, uv3)` also available.
