// BMW K1300R V2 — Sculpted Exterior Bodywork, Wheels, Suspension & Removable Panniers (WebGL2)
// Exact 1:1 CAD parity with /home/antigravity/k1300r-3d/blender/mod_exterior.py

function buildExteriorWeb(addPart, V3) {
  const vSub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const vAdd = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
  const vScale = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
  const vCross = (a, b) => [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0],
  ];
  const vDot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const vNorm = (a) => {
    const l = Math.hypot(a[0], a[1], a[2]);
    return l > 1e-8 ? [a[0] / l, a[1] / l, a[2] / l] : [0, 0, 1];
  };
  const sgnPow = (v, p) => (v >= 0 ? 1 : -1) * Math.pow(Math.abs(v), p);

  function ensureOutwardLoft(sections) {
    if (sections.length < 2 || sections[0].length < 3) return sections;
    let midI = Math.floor(sections.length / 2);
    if (midI >= sections.length - 1) midI = sections.length - 2;
    const r0 = sections[midI];
    const r1 = sections[midI + 1];
    const n = r0.length;
    let cx = 0, cy = 0, cz = 0;
    for (let j = 0; j < n; j++) {
      cx += r0[j][0]; cy += r0[j][1]; cz += r0[j][2];
    }
    cx /= n; cy /= n; cz /= n;
    let score = 0;
    for (let j = 0; j < n; j++) {
      const jn = (j + 1) % n;
      const fn = vCross(vSub(r1[j], r0[j]), vSub(r0[jn], r0[j]));
      score += vDot(fn, [r0[j][0] - cx, r0[j][1] - cy, r0[j][2] - cz]);
    }
    if (score < 0) return sections.map((sec) => sec.slice().reverse());
    return sections;
  }

  function offsetGridNormals(grid, thickness, outwardHint) {
    const nu = grid.length;
    const nv = grid[0].length;
    const inner = [];
    for (let i = 0; i < nu; i++) {
      const i0 = Math.max(0, i - 1), i1 = Math.min(nu - 1, i + 1);
      const row = [];
      for (let j = 0; j < nv; j++) {
        const j0 = Math.max(0, j - 1), j1 = Math.min(nv - 1, j + 1);
        const du = vSub(grid[i1][j], grid[i0][j]);
        const dv = vSub(grid[i][j1], grid[i][j0]);
        let n = vNorm(vCross(du, dv));
        if (vDot(n, outwardHint) < 0) n = vScale(n, -1);
        row.push(vSub(grid[i][j], vScale(n, thickness)));
      }
      inner.push(row);
    }
    return inner;
  }

  function addThickGrid(mb, outerGrid, innerGrid) {
    const nu = outerGrid.length;
    const nv = outerGrid[0].length;
    const ci = Math.min(nu - 2, Math.floor(nu / 2));
    const cj = Math.min(nv - 2, Math.floor(nv / 2));
    const eu = vSub(outerGrid[ci + 1][cj], outerGrid[ci][cj]);
    const ev = vSub(outerGrid[ci][cj + 1], outerGrid[ci][cj]);
    const thickVec = vSub(outerGrid[ci][cj], innerGrid[ci][cj]);
    const flip = vDot(vCross(eu, ev), thickVec) < 0;

    const og = flip ? outerGrid.map((r) => r.slice().reverse()) : outerGrid;
    const ig = flip ? innerGrid.map((r) => r.slice().reverse()) : innerGrid;

    // Outer sculpted surface (u=0..1 along i, v=0..1 along j, outward normals!)
    mb.loft(og, false, false);
    // Inner backing surface (reversed j -> opposite outward normal!)
    mb.loft(ig.map((r) => r.slice().reverse()), false, false);
    // 4 watertight perimeter edge ribbons
    const botO = og.map((r) => r[0]), botI = ig.map((r) => r[0]);
    const topO = og.map((r) => r[nv - 1]), topI = ig.map((r) => r[nv - 1]);
    mb.loft([botO, botI], false, false);
    mb.loft([topI, topO], false, false);
    mb.loft([ig[0], og[0]], false, false);
    mb.loft([og[nu - 1], ig[nu - 1]], false, false);
  }

  function evalTankStation(x) {
    const u = Math.max(0, Math.min(1, (x - (-0.24)) / 0.65));
    let zb;
    if (u < 0.25) {
      zb = 0.715 - 0.025 * Math.sin((u / 0.25) * Math.PI * 0.5);
    } else if (u < 0.75) {
      zb = 0.690 + 0.015 * Math.pow((u - 0.25) / 0.50, 1.5);
    } else {
      zb = 0.705 + 0.065 * Math.pow((u - 0.75) / 0.25, 1.3);
    }
    let zt;
    if (u < 0.48) {
      const t = u / 0.48;
      zt = 0.788 + 0.202 * Math.pow(Math.sin(t * Math.PI * 0.5), 1.15);
    } else {
      const t = (u - 0.48) / 0.52;
      zt = 0.990 - 0.135 * Math.pow(t, 1.55);
    }
    const arch = Math.sin(Math.pow(u, 0.85) * Math.PI);
    const wBase = 0.095 + 0.092 * arch;
    const wMid = 0.105 + 0.114 * Math.pow(Math.sin(Math.pow(u, 0.88) * Math.PI), 0.9);
    const wTop = 0.072 + 0.098 * Math.pow(Math.sin(Math.pow(u, 0.82) * Math.PI), 0.95);
    let kneeCut = 0;
    if (x >= -0.21 && x <= 0.045) {
      const kt = (x - (-0.21)) / 0.255;
      kneeCut = 0.032 * Math.pow(Math.sin(kt * Math.PI), 1.15);
    }
    const spineDip = 0.007 * Math.sin(u * Math.PI);
    return [zb, zt, wBase, wMid, wTop, kneeCut, spineDip];
  }

  function tankFlankPoint(x, s, sideSign) {
    const [zb, zt, wb, wm, wt, kneeCut, spineDip] = evalTankStation(x);
    const h = zt - zb;
    const pts = [
      [0.0, zb],
      [wb * 0.68, zb + h * 0.06],
      [Math.max(0.055, wb * 0.96 - kneeCut * 0.72), zb + h * 0.22],
      [Math.max(0.060, wm * 0.94 - kneeCut * 1.00), zb + h * 0.42],
      [Math.max(0.068, wm * 1.00 - kneeCut * 0.55), zb + h * 0.60],
      [wt * 0.96, zb + h * 0.79],
      [wt * 0.62, zb + h * 0.935],
      [wt * 0.26, zt - spineDip * 0.4],
      [0.0, zt + 0.006],
    ];
    const nSeg = pts.length - 1;
    const f = Math.max(0, Math.min(1, s)) * nSeg;
    const idx = Math.min(nSeg - 1, Math.floor(f));
    const frac = f - idx;
    const ym = pts[idx][0] + (pts[idx + 1][0] - pts[idx][0]) * frac;
    const zm = pts[idx][1] + (pts[idx + 1][1] - pts[idx][1]) * frac;
    return [x, sideSign * ym, zm];
  }

  function pannierPoint(cx, cy, cz, sideSign, tilt, u, ang) {
    const L = 0.218;
    const endTaper = Math.sqrt(Math.max(0.03, 1.0 - 0.94 * u * u));
    const frontTaper = 1.0 - 0.14 * Math.max(0.0, u);
    const hRad = 0.136 * endTaper * frontTaper;
    const wOut = 0.116 * Math.sqrt(Math.max(0.04, 1.0 - 0.88 * u * u)) * (1.0 - 0.10 * Math.max(0.0, u));
    const wIn = 0.056 * endTaper;
    const ca = Math.cos(ang), sa = Math.sin(ang);
    const ly = ca >= 0
      ? sideSign * (0.012 + wOut * sgnPow(ca, 0.78))
      : sideSign * (0.012 + wIn * sgnPow(ca, 0.88));
    const lz = hRad * sgnPow(sa, 0.76) + 0.010 * (1.0 - u * u);
    const lx = u * L;
    const ct = Math.cos(tilt), st = Math.sin(tilt);
    return [cx + lx * ct + lz * st, cy + ly, cz - lx * st + lz * ct];
  }

  function buildSportWheelRim(mb, center, rimR, width, hollowHub) {
    const [cx, cy, cz] = center;
    const hw = width * 0.48;
    // Closed drop-center rim barrel profile (reversed order for outward normals under mb.loft!)
    const prof = [
      [rimR - 0.012, -hw],
      [rimR - 0.024, -hw * 0.42],
      [rimR - 0.024, +hw * 0.42],
      [rimR - 0.012, +hw],
      [rimR + 0.008, +hw],
      [rimR + 0.008, +hw - 0.010],
      [rimR - 0.006, +hw - 0.014],
      [rimR - 0.016, +hw * 0.45],
      [rimR - 0.016, -hw * 0.45],
      [rimR - 0.006, -hw + 0.014],
      [rimR + 0.008, -hw + 0.010],
      [rimR + 0.008, -hw],
    ];
    const segs = 36;
    const barrelRings = [];
    for (let i = 0; i <= segs; i++) {
      const th = (2 * Math.PI * (i % segs)) / segs;
      const ct = Math.cos(th), st = Math.sin(th);
      barrelRings.push(prof.map(([r, yo]) => [cx + r * ct, cy + yo, cz + r * st]));
    }
    mb.loft(barrelRings, true, false);

    if (hollowHub) {
      mb.torus([cx, cy - 0.006, cz], 0.052, 0.016, 28, 10, 'Y', 2.6);
      mb.torus([cx, cy - 0.036, cz], 0.056, 0.009, 28, 8, 'Y', 1.1);
      for (let k = 0; k < 5; k++) {
        const a = (k * 2 * Math.PI) / 5 + 0.18;
        const bx = cx + 0.052 * Math.cos(a);
        const bz = cz + 0.052 * Math.sin(a);
        mb.cyl([bx, cy - 0.048, bz], [bx, cy + 0.015, bz], 0.0075, 0.0075, 8, true);
      }
    } else {
      mb.cyl([cx, cy - 0.062, cz], [cx, cy + 0.062, cz], 0.042, 0.042, 22, true);
      [-1, 1].forEach((sy) => {
        mb.cyl([cx, cy + sy * 0.048, cz], [cx, cy + sy * 0.062, cz], 0.056, 0.054, 22, true);
      });
    }

    // 10 Swept Curved Tornado Twin-Spokes (5 pairs)
    const hubR = hollowHub ? 0.062 : 0.045;
    for (let i = 0; i < 5; i++) {
      const baseA = (i * 2 * Math.PI) / 5;
      [-0.11, +0.21].forEach((offsetA, pairIdx) => {
        const pts = [];
        const radii = [];
        for (let ti = 0; ti < 7; ti++) {
          const frac = ti / 6;
          const r = hubR + frac * (rimR - 0.018 - hubR);
          const sweep = pairIdx === 0 ? 0.46 * Math.pow(frac, 1.32) : 0.36 * Math.pow(frac, 1.25);
          const ang = baseA + offsetA + sweep;
          const yOff = hollowHub
            ? (pairIdx === 0 ? -0.018 : -0.004) * (1 - frac) + (pairIdx === 0 ? 0.010 : -0.010) * frac
            : (pairIdx === 0 ? 0.018 : -0.018) * (1 - 0.55 * frac);
          pts.push([cx + r * Math.cos(ang), cy + yOff, cz + r * Math.sin(ang)]);
          radii.push(0.0135 - 0.0048 * Math.sin(frac * Math.PI * 0.85));
        }
        mb.tube(pts, radii, 7, true);
      });
    }

    // Valve stem at bottom rim drop-center well
    const va = -Math.PI * 0.5 + 0.14;
    mb.cyl(
      [cx + (rimR - 0.022) * Math.cos(va), cy - 0.010, cz + (rimR - 0.022) * Math.sin(va)],
      [cx + (rimR - 0.046) * Math.cos(va), cy - 0.010, cz + (rimR - 0.046) * Math.sin(va)],
      0.0045, 0.0038, 8, true
    );
  }

  const FA = [0.793, 0.0, 0.304];
  const RA = [-0.792, 0.0, 0.318];

  // =========================================================================
  // 1. FRONT WHEEL, BRAKES & DUOLEVER SUSPENSION
  // =========================================================================
  addPart('FRONT_Tire', 'front', 'tire_rubber',
    '前輪胎 Pirelli Diablo 120/70 ZR17', 'OEM 36 31',
    '17 吋運動跑胎，搭配閃電排水胎紋與深霧面橡膠 PBR 材質。',
    [0.55, 0, -0.06], null, (mb) => {
      mb.torus(FA, 0.244, 0.060, 48, 18, 'Y', 1.02);
    }, 2);

  addPart('FRONT_Rim', 'front', 'wheel_dark',
    '前輪圈 BMW Sport 10輻旋風鋁圈', 'OEM 36 31',
    '深灰金屬烤漆 5 組雙爪彎曲葉片式運動輪圈、內凹輪框槽與氣嘴。',
    [0.42, 0, -0.04], null, (mb) => {
      buildSportWheelRim(mb, FA, 0.216, 0.105, false);
    }, 2);

  addPart('FRONT_BrakeDiscs', 'front', 'brake_rotor',
    '前 320mm 浮動式打孔雙碟盤與 ABS 感應盤', 'OEM 34 11',
    '不鏽鋼放射拉絲雙碟盤、打孔散熱孔、浮動扣與 ABS 讀取齒盤。',
    [0.48, 0, 0.02], null, (mb) => {
      mb.disc([FA[0], -0.068, FA[2]], 0.160, 0.006, '-Y', 44);
      mb.disc([FA[0], +0.068, FA[2]], 0.160, 0.006, '+Y', 44);
      mb.torus([FA[0], -0.058, FA[2]], 0.066, 0.0045, 28, 6, 'Y', 0.6);
    }, 2);

  addPart('FRONT_Calipers', 'front', 'caliper_dark',
    '前 BMW 輻射對向四活塞卡鉗', 'OEM 34 11',
    '左右對稱高剛性輻射式煞車卡鉗，附雙活塞凸蓋與油管接頭。',
    [0.36, 0, -0.14], null, (mb) => {
      [-1, 1].forEach((sy) => {
        const cp = [FA[0] - 0.128, sy * 0.072, FA[2] - 0.052];
        mb.box(cp, [0.060, 0.044, 0.098], [0, -0.38, 0]);
        mb.box([cp[0] - 0.012, sy * 0.074, cp[2] + 0.004], [0.036, 0.050, 0.072], [0, -0.38, 0]);
        [-0.026, +0.026].forEach((dz) => {
          mb.cyl([cp[0], sy * 0.098, cp[2] + dz], [cp[0], sy * 0.046, cp[2] + dz], 0.0155, 0.0155, 12, true);
        });
        mb.cyl([cp[0] - 0.018, sy * 0.072, cp[2] + 0.048], [cp[0] - 0.032, sy * 0.072, cp[2] + 0.064], 0.006, 0.005, 8, true);
      });
    }, 2);

  addPart('FRONT_Duolever_Forks', 'front', 'paint_green',
    'BMW Duolever 前叉支臂', 'OEM 31 42',
    'K1300R 經典 Duolever 刀刃切面高剛性前叉腿（車身同色深灰綠金屬烤漆）。',
    [0.34, 0, 0.10], null, (mb) => {
      const forkStations = [
        [FA[0] + 0.000, 0.098, FA[2] + 0.000, 0.024, 0.016],
        [FA[0] - 0.042, 0.104, FA[2] + 0.095, 0.032, 0.019],
        [FA[0] - 0.092, 0.107, FA[2] + 0.195, 0.040, 0.021],
        [FA[0] - 0.148, 0.106, FA[2] + 0.295, 0.045, 0.022],
        [FA[0] - 0.198, 0.098, FA[2] + 0.375, 0.042, 0.021],
        [FA[0] - 0.238, 0.080, FA[2] + 0.432, 0.034, 0.020],
      ];
      [-1, 1].forEach((sy) => {
        const fSecs = forkStations.map(([fx, fyMag, fz, rx, ry]) => {
          const cyF = sy * fyMag;
          const sec = [];
          for (let k = 0; k < 10; k++) {
            const a = (2 * Math.PI * k) / 10;
            const ca = Math.cos(a), sa = Math.sin(a);
            const dxLoc = rx * (ca * (ca > 0 ? 1.12 : 0.92));
            sec.push([fx + dxLoc * 0.91, cyF + ry * sa, fz - dxLoc * 0.41]);
          }
          return sec;
        });
        mb.loft(ensureOutwardLoft(fSecs), true, true);
        mb.box([FA[0] - 0.068, sy * 0.094, FA[2] - 0.026], [0.088, 0.018, 0.034], [0, -0.34, 0]);
        mb.cyl([FA[0], sy * 0.082, FA[2]], [FA[0], sy * 0.118, FA[2]], 0.024, 0.021, 16, true);
      });
      mb.tube([
        [FA[0] - 0.235, -0.084, FA[2] + 0.425],
        [FA[0] - 0.248, -0.044, FA[2] + 0.452],
        [FA[0] - 0.254,  0.000, FA[2] + 0.462],
        [FA[0] - 0.248, +0.044, FA[2] + 0.452],
        [FA[0] - 0.235, +0.084, FA[2] + 0.425],
      ], [0.028, 0.033, 0.036, 0.033, 0.028], 14, true);
      mb.cyl([FA[0], -0.114, FA[2]], [FA[0], +0.114, FA[2]], 0.014, 0.014, 16, true);
    }, 3);

  addPart('FRONT_Reflectors', 'front', 'orange_reflector',
    '前叉橘色側反光片', 'OEM 63 14',
    '實車前叉刀刃外緣服貼式橘色反光片。',
    [0.44, 0, 0.12], null, (mb) => {
      [-1, 1].forEach((sy) => {
        mb.box([FA[0] - 0.092, sy * 0.129, FA[2] + 0.195], [0.019, 0.007, 0.072], [0, -0.44, 0]);
      });
    }, 2);

  addPart('FRONT_Duolever_Linkage', 'front', 'alu_bright',
    'Duolever 鍛造雙A臂與中央避震器', 'OEM 31 42',
    '抗煞車點頭鍛造雙A臂、剪刀式轉向連桿與中央螺旋彈簧避震總成。',
    [0.24, 0, 0.18], null, (mb) => {
      [-1, 1].forEach((sy) => {
        mb.cyl([FA[0] - 0.155, sy * 0.088, FA[2] + 0.275], [0.352, sy * 0.078, 0.608], 0.0145, 0.0155, 12, true);
        mb.cyl([FA[0] - 0.155, sy * 0.088, FA[2] + 0.275], [0.352, sy * 0.042, 0.608], 0.011, 0.012, 10, true);
        mb.cyl([FA[0] - 0.236, sy * 0.074, FA[2] + 0.428], [0.382, sy * 0.068, 0.770], 0.0135, 0.014, 12, true);
        mb.cyl([0.352, sy * 0.092, 0.608], [0.352, sy * 0.055, 0.608], 0.020, 0.020, 12, true);
      });
      mb.cyl([0.50, -0.078, 0.592], [0.50, +0.078, 0.592], 0.014, 0.014, 12, true);
      mb.cyl([0.47, -0.068, 0.750], [0.47, +0.068, 0.750], 0.012, 0.012, 12, true);
      mb.cyl([0.415, 0, 0.875], [0.495, 0, 0.825], 0.011, 0.011, 10, true);
      mb.cyl([0.495, 0, 0.825], [0.542, 0, 0.756], 0.011, 0.011, 10, true);
      mb.cyl([0.472, 0, 0.558], [0.372, 0, 0.802], 0.018, 0.018, 16, true);
      mb.cyl([0.456, 0, 0.596], [0.448, 0, 0.614], 0.034, 0.034, 16, true);
      mb.cyl([0.392, 0, 0.754], [0.384, 0, 0.772], 0.034, 0.034, 16, true);
      mb.helix([0.452, 0, 0.604], [0.388, 0, 0.760], 0.031, 0.0055, 7, 11);
    }, 3);

  addPart('FRONT_Fender_Carbon', 'body', 'carbon',
    '亮面碳纖維前土除', '改裝件 / Carbon',
    '實車改裝 2×2 斜紋亮面碳纖維前泥除，含雙側前叉貼合翼板。',
    [0.46, 0, 0.26], null, (mb) => {
      const fOuter = [];
      const fInner = [];
      for (let i = 0; i < 12; i++) {
        const frac = i / 11;
        const ang = (20 + frac * 116) * (Math.PI / 180);
        const rF = 0.315 + 0.003 * Math.sin(frac * Math.PI);
        const cxF = FA[0] + rF * Math.cos(ang);
        const czF = FA[2] + rF * Math.sin(ang);
        const cheek = Math.exp(-Math.pow((frac - 0.56) / 0.18, 2));
        const w = 0.072 * (0.76 + 0.24 * Math.sin(frac * Math.PI)) + 0.016 * cheek;
        const drop = 0.022 + 0.036 * cheek;
        const inDir = [Math.cos(ang), 0, Math.sin(ang)];
        const rowO = [], rowI = [];
        for (let k = 0; k < 9; k++) {
          const s = (k / 8) * 2 - 1;
          const rd = drop * s * s;
          const p = [cxF - rd * Math.cos(ang), s * w, czF - rd * Math.sin(ang)];
          rowO.push(p);
          const nLoc = vNorm([inDir[0] * (1 - 0.45 * Math.abs(s)), s * 0.55, inDir[2] * (1 - 0.45 * Math.abs(s))]);
          rowI.push(vSub(p, vScale(nLoc, 0.0045)));
        }
        fOuter.push(rowO);
        fInner.push(rowI);
      }
      addThickGrid(mb, fOuter, fInner);
    }, 1);

  // =========================================================================
  // 2. REAR WHEEL, BRAKE & PARALEVER SINGLE-SIDED SWINGARM
  // =========================================================================
  addPart('REAR_Tire', 'rear', 'tire_rubber',
    '後輪胎 Pirelli Diablo 180/55 ZR17', 'OEM 36 31',
    '寬幅 180mm 運動後胎與真實霧面閃電胎紋質感。',
    [-0.58, 0, -0.06], null, (mb) => {
      mb.torus(RA, 0.242, 0.076, 48, 20, 'Y', 1.18);
    }, 2);

  addPart('REAR_Rim', 'rear', 'wheel_dark',
    '後輪圈 單搖臂中空 10輻旋風鋁圈', 'OEM 36 31',
    '右側完全露出的單搖臂中空軸心、5顆防盜輪圈螺絲＋5組雙爪旋風鋁圈。',
    [-0.44, 0, -0.04], null, (mb) => {
      buildSportWheelRim(mb, RA, 0.216, 0.155, true);
    }, 2);

  addPart('REAR_Brake', 'rear', 'brake_rotor',
    '後 265mm 打孔煞車碟盤與卡鉗', 'OEM 34 21',
    '配置於左側單搖臂內側之 265mm 打孔後碟盤與雙活塞卡鉗總成。',
    [-0.36, 0.18, -0.10], null, (mb) => {
      mb.disc([RA[0], +0.095, RA[2]], 0.1325, 0.006, '+Y', 36);
      mb.box([RA[0] + 0.012, +0.104, RA[2] - 0.116], [0.080, 0.042, 0.056], [0, 0.14, 0]);
      mb.cyl([RA[0] + 0.012, +0.080, RA[2] - 0.116], [RA[0] + 0.012, +0.128, RA[2] - 0.116], 0.018, 0.018, 12, true);
    }, 2);

  addPart('REAR_Paralever_Swingarm', 'rear', 'frame_silver',
    'BMW Paralever 單搖臂與軸傳動', 'OEM 33 17',
    '左側專屬壓鑄鋁單搖臂軸傳動機構、防扭力拉桿與終傳齒輪箱（右側無搖臂，完整露出輪圈）。',
    [-0.28, 0.24, -0.05], null, (mb) => {
      const paraStations = [
        [-0.34, +0.112, 0.415, 0.046, 0.036],
        [-0.42, +0.124, 0.396, 0.044, 0.034],
        [-0.52, +0.134, 0.372, 0.042, 0.032],
        [-0.62, +0.140, 0.350, 0.044, 0.033],
        [-0.67, +0.142, 0.340, 0.038, 0.036],
        [-0.75, +0.138, 0.324, 0.054, 0.040],
        [-0.80, +0.132, 0.318, 0.058, 0.042],
      ];
      const pSecs = paraStations.map(([px, py, pz, rz, ry]) => {
        const sec = [];
        for (let k = 0; k < 10; k++) {
          const a = (2 * Math.PI * k) / 10;
          sec.push([px, py + ry * sgnPow(Math.cos(a), 0.78), pz + rz * sgnPow(Math.sin(a), 0.78)]);
        }
        return sec;
      });
      mb.loft(ensureOutwardLoft(pSecs), true, true);
      mb.cyl([RA[0], +0.072, RA[2]], [RA[0], +0.172, RA[2]], 0.074, 0.064, 24, true);
      mb.torus([RA[0], +0.172, RA[2]], 0.048, 0.010, 24, 8, 'Y', 1.1);
      mb.cyl([-0.67, +0.095, 0.340], [-0.67, +0.180, 0.340], 0.018, 0.018, 12, true);
      mb.cyl([-0.36, +0.112, 0.492], [-0.74, +0.138, 0.402], 0.011, 0.011, 10, true);
      mb.cyl([-0.36, +0.098, 0.492], [-0.36, +0.126, 0.492], 0.016, 0.016, 10, true);
      mb.cyl([-0.74, +0.122, 0.402], [-0.74, +0.154, 0.402], 0.016, 0.016, 10, true);
      mb.cyl([-0.34, -0.105, 0.415], [-0.34, +0.135, 0.415], 0.030, 0.030, 16, true);
    }, 3);

  addPart('REAR_MonoShock', 'rear', 'spring_white',
    '後中置 ESA 電子避震器（白彈簧）', 'OEM 33 53',
    '實車白色後避震彈簧與電子預載阻尼總成。',
    [-0.18, 0, 0.16], null, (mb) => {
      mb.cyl([-0.365, 0, 0.388], [-0.276, 0, 0.654], 0.019, 0.019, 14, true);
      mb.cyl([-0.290, 0, 0.614], [-0.278, 0, 0.650], 0.038, 0.034, 16, true);
      mb.cyl([-0.354, 0, 0.420], [-0.348, 0, 0.436], 0.038, 0.038, 16, true);
      mb.helix([-0.350, 0, 0.430], [-0.292, 0, 0.610], 0.036, 0.0072, 7, 11);
    }, 3);

  // =========================================================================
  // 3. SCULPTED MUSCULAR FUEL TANK, RAM-AIR COWLS, FUEL CAP & FLUSH KNEE PADS
  // =========================================================================
  addPart('BODY_FuelTank', 'body', 'paint_green',
    '深灰綠金屬烤漆油箱與強制進氣車頭整流罩', 'OEM 16 11',
    '實車專屬深墨灰綠金屬烤漆（Clearcoat 雙層金油反光），12 斷面立體折線油箱、中央脊線、膝部內凹槽與前伸 Ram-Air 進氣整流罩。',
    [0.04, 0, 0.36], null, (mb) => {
      const tankXs = [-0.24, -0.19, -0.13, -0.06, 0.00, 0.06, 0.12, 0.18, 0.24, 0.30, 0.36, 0.41];
      const tankSecs = tankXs.map((x) => {
        const ring = [tankFlankPoint(x, 0.0, 1.0)];
        for (let k = 1; k < 8; k++) ring.push(tankFlankPoint(x, k / 8, -1.0));
        ring.push(tankFlankPoint(x, 1.0, 1.0));
        for (let k = 7; k >= 1; k--) ring.push(tankFlankPoint(x, k / 8, +1.0));
        return ring;
      });
      mb.loft(ensureOutwardLoft(tankSecs), true, true);

      const cowlStations = [
        [0.20, 0.105, 0.202, 0.785, 0.822, 0.895],
        [0.28, 0.112, 0.212, 0.778, 0.818, 0.885],
        [0.36, 0.115, 0.208, 0.772, 0.812, 0.875],
        [0.44, 0.112, 0.198, 0.768, 0.806, 0.865],
        [0.52, 0.104, 0.184, 0.768, 0.804, 0.855],
        [0.58, 0.098, 0.166, 0.772, 0.804, 0.844],
        [0.625, 0.102, 0.148, 0.778, 0.802, 0.832],
      ];
      [-1, 1].forEach((sy) => {
        const cSecs = cowlStations.map(([cxC, yin, yout, zb, zm, zt]) => {
          const ym = 0.5 * (yin + yout);
          return [
            [cxC, sy * yin, zb + 0.008],
            [cxC, sy * ym, zb],
            [cxC, sy * (yout - 0.006), zb + 0.015],
            [cxC, sy * yout, zm],
            [cxC, sy * (yout - 0.018), zt - 0.012],
            [cxC, sy * ym, zt],
            [cxC, sy * yin, zt - 0.014],
            [cxC, sy * (yin - 0.008), zm],
          ];
        });
        mb.loft(ensureOutwardLoft(cSecs), true, true);
      });
    }, 1);

  addPart('BODY_FuelCap', 'body', 'alu_bright',
    '航空快拆鋁合金油箱蓋', 'OEM 16 11',
    '油箱頂部 CNC 銀色航空油箱蓋，含六點外圍不鏽鋼螺絲與鎖蓋。',
    [0.04, 0, 0.50], null, (mb) => {
      const capC = [0.105, 0.0, 0.988];
      const nCap = vNorm([0.085, 0.0, 0.996]);
      mb.cyl(vSub(capC, vScale(nCap, 0.012)), vAdd(capC, vScale(nCap, 0.008)), 0.056, 0.053, 24, true);
      mb.cyl(vAdd(capC, vScale(nCap, 0.006)), vAdd(capC, vScale(nCap, 0.012)), 0.039, 0.037, 22, true);
      mb.box([0.132, 0.0, 0.996], [0.022, 0.016, 0.008], [0, 0.085, 0]);
      for (let k = 0; k < 6; k++) {
        const a = (k * Math.PI) / 3 + Math.PI / 6;
        const bx = capC[0] + 0.046 * Math.cos(a);
        const by = capC[1] + 0.046 * Math.sin(a);
        const bz = capC[2] - 0.046 * Math.cos(a) * 0.085;
        mb.cyl([bx, by, bz + 0.004], [bx, by, bz + 0.011], 0.0038, 0.0038, 8, true);
      }
    }, 1);

  addPart('BODY_TankKneePads', 'body', 'rubber_grip',
    '黑色止滑油箱貼（Knee Grip）', '改裝件 / Pad',
    '精準服貼於油箱兩側膝部凹槽曲面之霧面防滑止滑貼（零縫隙零突兀）。',
    [0.0, 0, 0.42], null, (mb) => {
      const padXs = [-0.195, -0.160, -0.125, -0.090, -0.055, -0.020, +0.012];
      const nvP = 6;
      [-1, 1].forEach((sy) => {
        const baseGrid = padXs.map((x, i) => {
          const fu = i / (padXs.length - 1);
          const sLo = 0.16 + 0.05 * Math.pow(fu, 1.4);
          const sHi = 0.56 + 0.04 * Math.sin(fu * Math.PI);
          const row = [];
          for (let j = 0; j < nvP; j++) {
            const fv = j / (nvP - 1);
            row.push(tankFlankPoint(x, sLo + (sHi - sLo) * fv, sy));
          }
          return row;
        });
        const nuP = baseGrid.length;
        const pOuter = [], pInner = [];
        const hint = [0, sy * 1.0, 0.15];
        for (let i = 0; i < nuP; i++) {
          const i0 = Math.max(0, i - 1), i1 = Math.min(nuP - 1, i + 1);
          const rowO = [], rowI = [];
          for (let j = 0; j < nvP; j++) {
            const j0 = Math.max(0, j - 1), j1 = Math.min(nvP - 1, j + 1);
            const du = vSub(baseGrid[i1][j], baseGrid[i0][j]);
            const dv = vSub(baseGrid[i][j1], baseGrid[i][j0]);
            let n = vNorm(vCross(du, dv));
            if (vDot(n, hint) < 0) n = vScale(n, -1);
            const isEdge = i === 0 || i === nuP - 1 || j === 0 || j === nvP - 1;
            const thOut = isEdge ? 0.0032 : 0.0062;
            rowI.push(vSub(baseGrid[i][j], vScale(n, 0.0015)));
            rowO.push(vAdd(baseGrid[i][j], vScale(n, thOut)));
          }
          pOuter.push(rowO);
          pInner.push(rowI);
        }
        addThickGrid(mb, pOuter, pInner);
      });
    }, 1);

  // =========================================================================
  // 4. SCULPTED CURVED TAPERED K1300R SIDE FAIRINGS (CRISP 0..1 OUTER UV!)
  // =========================================================================
  addPart('BODY_SideFairings_K1300R', 'body', 'side_fairing',
    'K1300R 消光灰立體弧面側飾板與 BMW 廠徽', 'OEM 46 63',
    '順應鋁合金橋式主車架弧線的立體雙曲面消光深灰導風板，印有白色 K1300R 字標與藍白 BMW 圓標。',
    [0.14, 0, 0.24], null, (mb) => {
      const fairingProf = [
        [0.000, -0.055, 0.652, -0.015, 0.735, 0.190, 0.200, 0.184],
        [0.125,  0.005, 0.658,  0.042, 0.778, 0.196, 0.210, 0.192],
        [0.250,  0.070, 0.662,  0.105, 0.812, 0.198, 0.218, 0.196],
        [0.375,  0.138, 0.660,  0.168, 0.828, 0.198, 0.220, 0.196],
        [0.500,  0.206, 0.650,  0.228, 0.826, 0.196, 0.218, 0.192],
        [0.625,  0.274, 0.638,  0.288, 0.812, 0.192, 0.214, 0.186],
        [0.750,  0.340, 0.624,  0.348, 0.794, 0.186, 0.206, 0.180],
        [0.875,  0.402, 0.612,  0.404, 0.774, 0.178, 0.194, 0.172],
        [1.000,  0.460, 0.606,  0.452, 0.754, 0.168, 0.178, 0.162],
      ];
      const nvF = 6;
      [-1, 1].forEach((sy) => {
        const ordered = sy < 0 ? fairingProf : fairingProf.slice().reverse();
        const outerG = ordered.map(([, xb, zb, xt, zt, yb, ym, yt]) => {
          const row = [];
          for (let j = 0; j < nvF; j++) {
            const fv = j / (nvF - 1);
            const px = xb + (xt - xb) * fv;
            const pz = zb + (zt - zb) * fv;
            const archY = (1 - fv) * yb + fv * yt + (ym - 0.5 * (yb + yt)) * Math.sin(fv * Math.PI);
            row.push([px, sy * archY, pz]);
          }
          return row;
        });
        const innerG = offsetGridNormals(outerG, 0.014, [0, sy * 1.0, 0]);
        addThickGrid(mb, outerG, innerG);
      });
    }, 1);

  // =========================================================================
  // 5. SCULPTED CARBON FIBER BELLY PAN / ENGINE SPOILER (BOAT-HULL LOFT)
  // =========================================================================
  addPart('BODY_BellyPan_Carbon', 'body', 'carbon',
    '大片亮面碳纖維引擎下導流（Belly Pan）', '改裝件 / Carbon',
    '實車最具辨識度之船底式大型 2×2 斜紋亮面碳纖維下導流、水箱雙側包覆翼與前尖下巴。',
    [0.16, 0, -0.28], null, (mb) => {
      const bellyStations = [
        [-0.30, 0.168, 0.212, 0.088, 0.125, 0.000],
        [-0.20, 0.156, 0.218, 0.112, 0.152, 0.000],
        [-0.08, 0.150, 0.228, 0.126, 0.168, 0.000],
        [+0.04, 0.152, 0.248, 0.132, 0.178, 0.004],
        [+0.14, 0.156, 0.345, 0.134, 0.194, 0.010],
        [+0.22, 0.160, 0.485, 0.132, 0.204, 0.014],
        [+0.30, 0.165, 0.558, 0.122, 0.202, 0.012],
        [+0.38, 0.170, 0.548, 0.106, 0.186, 0.008],
        [+0.44, 0.176, 0.445, 0.082, 0.148, 0.004],
        [+0.478, 0.188, 0.310, 0.042, 0.086, 0.000],
      ];
      const bOuter = [];
      const bInner = [];
      bellyStations.forEach(([bx, zk, zt, wk, wc, pinch]) => {
        const h = zt - zk;
        const halfPts = [
          [0.0, zk - 0.006],
          [wk * 0.48, zk],
          [wk * 0.90, zk + 0.016],
          [wk * 1.05 - pinch * 0.5, zk + h * 0.26],
          [wc * 0.94 - pinch, zk + h * 0.50],
          [wc * 1.00, zk + h * 0.78],
          [wc * 0.92, zt],
        ];
        const rowO = [];
        for (let k = halfPts.length - 1; k >= 1; k--) rowO.push([bx, -halfPts[k][0], halfPts[k][1]]);
        for (let k = 0; k < halfPts.length; k++) rowO.push([bx, +halfPts[k][0], halfPts[k][1]]);
        const rowI = rowO.map((p, k) => {
          const s = (k / (rowO.length - 1)) * 2 - 1;
          const nOut = vNorm([0, s * 0.92, -(1 - Math.abs(s) * 0.85)]);
          return vSub(p, vScale(nOut, 0.006));
        });
        bOuter.push(rowO);
        bInner.push(rowI);
      });
      addThickGrid(mb, bOuter, bInner);
    }, 1);

  // =========================================================================
  // 6. ASYMMETRIC PREDATOR HEADLIGHT MASK, LENSES, DOUBLE-BUBBLE WINDSCREEN & GUARD
  // =========================================================================
  addPart('BODY_HeadlightHousing', 'body', 'engine_black',
    'K1300R 不對稱雙眼大燈面罩與霧燈座', 'OEM 63 12',
    'K1300R 侵略性不對稱掠食者大燈面罩、雙斜開孔側腮散熱格柵與雙側外掛 LED 霧燈筒身。',
    [0.48, 0, 0.24], null, (mb) => {
      const hlStations = [
        [0.545, 0.82], [0.568, 0.94], [0.598, 1.00],
        [0.630, 0.99], [0.652, 0.94], [0.664, 0.88],
      ];
      const hlSecs = hlStations.map(([hx, sc]) => {
        const ring = [];
        for (let k = 0; k < 16; k++) {
          const a = (2 * Math.PI * k) / 16;
          const ca = Math.cos(a), sa = Math.sin(a);
          let py, pz;
          if (ca < 0) {
            py = 0.128 * sc * sgnPow(ca, 0.72);
            pz = 0.844 + 0.056 * sc * sgnPow(sa, 0.72);
          } else {
            py = 0.120 * sc * sgnPow(ca, 0.84);
            pz = 0.844 + 0.049 * sc * sgnPow(sa, 0.86);
          }
          if (sa > 0.5 && Math.abs(ca) < 0.4) {
            pz -= 0.008 * (1 - Math.abs(ca) / 0.4) * sc;
          }
          ring.push([hx, py, pz]);
        }
        return ring;
      });
      mb.loft(ensureOutwardLoft(hlSecs), true, true);
      mb.torus([0.656, -0.044, 0.844], 0.046, 0.009, 22, 8, 'X', 1.15);
      mb.torus([0.656, +0.064, 0.844], 0.038, 0.008, 20, 8, 'X', 1.0);
      [-1, 1].forEach((sy) => {
        mb.box([0.592, sy * 0.136, 0.878], [0.095, 0.022, 0.014], [0, +0.20, sy * 0.08]);
        mb.box([0.582, sy * 0.136, 0.822], [0.092, 0.022, 0.014], [0, +0.20, sy * 0.08]);
        mb.box([0.586, sy * 0.128, 0.850], [0.088, 0.010, 0.058], [0, +0.20, sy * 0.08]);
        [0.556, 0.586, 0.616].forEach((gx) => {
          mb.box([gx, sy * 0.141, 0.850], [0.014, 0.016, 0.056], [0, 0.32, 0]);
        });
        mb.box([0.606, sy * 0.150, 0.848], [0.020, 0.042, 0.014]);
        mb.cyl([0.596, sy * 0.172, 0.848], [0.638, sy * 0.172, 0.848], 0.022, 0.021, 16, true);
        mb.cyl([0.558, sy * 0.132, 0.766], [0.562, sy * 0.195, 0.768], 0.007, 0.008, 8, true);
        mb.box([0.566, sy * 0.200, 0.768], [0.018, 0.036, 0.013], [0, 0, sy * -0.15]);
      });
    }, 2);

  addPart('BODY_HeadlightLenses', 'body', 'headlight_on',
    '不對稱大燈燈具、小燈與雙側 LED 霧燈', 'OEM 63 12',
    '右側大型圓角矩形近光燈、左側圓形遠光燈、下眉日行小燈與左右 LED 輔助霧燈（支援一鍵亮燈）。',
    [0.58, 0, 0.26], null, (mb) => {
      const lbSecs = [[0.654, 1.00], [0.664, 0.94], [0.672, 0.72], [0.675, 0.25]].map(([lx, sc]) => {
        const ring = [];
        for (let k = 0; k < 16; k++) {
          const a = (2 * Math.PI * k) / 16;
          ring.push([lx, -0.044 + 0.052 * sc * sgnPow(Math.cos(a), 0.66), 0.844 + 0.035 * sc * sgnPow(Math.sin(a), 0.66)]);
        }
        return ring;
      });
      mb.loft(ensureOutwardLoft(lbSecs), true, true);
      mb.sphere([0.656, +0.064, 0.844], [0.018, 0.034, 0.034], 18, 10);
      mb.sphere([0.660, +0.014, 0.799], [0.012, 0.022, 0.008], 14, 8);
      [-1, 1].forEach((sy) => {
        mb.sphere([0.636, sy * 0.172, 0.848], [0.010, 0.0175, 0.0175], 14, 8);
      });
    }, 2);

  // Precompute windscreen grids so bolts sit 100% flush!
  const wsOuter = [];
  const nuWs = 10, nvWs = 11;
  for (let i = 0; i < nuWs; i++) {
    const fu = i / (nuWs - 1);
    const xBase = 0.648 - 0.195 * Math.pow(fu, 1.06);
    const zBase = 0.892 + 0.242 * Math.pow(fu, 0.94);
    const w = 0.164 * (1 - 0.56 * Math.pow(fu, 1.85)) + 0.014 * Math.sin(fu * Math.PI);
    const row = [];
    for (let j = 0; j < nvWs; j++) {
      const s = (j / (nvWs - 1)) * 2 - 1;
      const wrapX = -0.056 * s * s * (1 - 0.35 * fu);
      const bubble = 0.026 * Math.exp(-Math.pow(s / 0.44, 2)) * Math.sin(fu * Math.PI);
      const zArch = -0.024 * s * s * (0.45 + 0.55 * fu) + 0.014 * Math.exp(-Math.pow(s / 0.44, 2)) * Math.sin(fu * Math.PI);
      row.push([xBase + wrapX + bubble, s * w, zBase + zArch]);
    }
    wsOuter.push(row);
  }
  const wsInner = offsetGridNormals(wsOuter, 0.0045, [0.78, 0, 0.62]);

  addPart('BODY_Windscreen_Smoked', 'body', 'windscreen',
    '雙氣泡燻黑運動風鏡', 'OEM 46 63',
    '高透亮深燻黑雙氣泡運動型風鏡，中央隆起氣流導槽有效降低胸口風壓。',
    [0.48, 0, 0.42], null, (mb) => {
      addThickGrid(mb, wsOuter, wsInner);
    }, 1);

  addPart('BODY_Windscreen_Bolts', 'body', 'alu_bright',
    '風鏡不鏽鋼固定螺絲組（4顆）', 'OEM 46 63',
    '燻黑風鏡正面四點亮銀不鏽鋼固定螺栓。',
    [0.48, 0, 0.42], null, (mb) => {
      [[1, 2], [1, 8], [4, 2], [4, 8]].forEach(([ii, jj]) => {
        const p = wsOuter[ii][jj], pIn = wsInner[ii][jj];
        const n = vNorm(vSub(p, pIn));
        mb.cyl(vSub(pIn, vScale(n, 0.002)), vAdd(p, vScale(n, 0.0045)), 0.0068, 0.0056, 12, true);
      });
    }, 1);

  addPart('ENG_OilCoolerGuard', 'body', 'oil_guard',
    '銀色鏤空鋁合金油冷排護網', '改裝件 / Guard',
    '實車頭燈下方專屬微弧形 V 型斜紋雷切銀色油冷排護網。',
    [0.52, 0, 0.08], [0.54, 0, 0.10], (mb) => {
      const ogOuter = [];
      const nuOg = 7, nvOg = 3;
      for (let i = 0; i < nuOg; i++) {
        const s = (i / (nuOg - 1)) * 2 - 1;
        const y = s * 0.106;
        const curveX = -0.013 * s * s;
        const row = [];
        for (let j = 0; j < nvOg; j++) {
          const fv = j / (nvOg - 1);
          row.push([0.598 + curveX - 0.016 * fv, y, 0.678 + 0.086 * fv]);
        }
        ogOuter.push(row);
      }
      const ogInner = offsetGridNormals(ogOuter, 0.005, [1.0, 0, 0.18]);
      addThickGrid(mb, ogOuter, ogInner);
      [-1, 1].forEach((sy) => {
        mb.box([0.576, sy * 0.072, 0.772], [0.020, 0.022, 0.014], [0, -0.18, 0]);
      });
    }, 2);

  // =========================================================================
  // 7. SCULPTED SEAT, CARBON TAIL COWLS, WEDGE LED TAILLIGHT, FENDER & PLATE
  // =========================================================================
  addPart('BODY_Seat', 'body', 'seat_leather',
    '一體式雙階人體工學防滑皮革坐墊', 'OEM 52 53',
    '低座高凹槽騎士座與明顯隆起腰靠雙階皮革坐墊，流暢銜接油箱與車尾。',
    [-0.14, 0, 0.38], null, (mb) => {
      const seatStations = [
        [-0.22, 0.718, 0.790, 0.096, 0.000],
        [-0.29, 0.704, 0.778, 0.128, 0.006],
        [-0.37, 0.698, 0.774, 0.146, 0.009],
        [-0.45, 0.706, 0.782, 0.150, 0.007],
        [-0.51, 0.720, 0.802, 0.146, 0.003],
        [-0.56, 0.736, 0.842, 0.140, 0.000],
        [-0.62, 0.754, 0.876, 0.136, -0.004],
        [-0.70, 0.770, 0.884, 0.132, -0.006],
        [-0.78, 0.786, 0.884, 0.124, -0.005],
        [-0.86, 0.802, 0.878, 0.108, -0.003],
        [-0.92, 0.816, 0.868, 0.086, 0.000],
        [-0.96, 0.826, 0.854, 0.056, 0.000],
      ];
      const sSecs = seatStations.map(([sx, zb, zt, w, dip]) => {
        const zm = 0.5 * (zb + zt);
        const h = zt - zb;
        const halfP = [
          [0.0, zb],
          [w * 0.62, zb + h * 0.08],
          [w * 0.94, zb + h * 0.28],
          [w * 1.00, zm + h * 0.06],
          [w * 0.88, zt - h * 0.14],
          [w * 0.56, zt + 0.006],
          [0.0, zt + 0.008 - dip],
        ];
        const ring = [[sx, 0, zb]];
        for (let k = 1; k < halfP.length - 1; k++) ring.push([sx, -halfP[k][0], halfP[k][1]]);
        ring.push([sx, 0, halfP[halfP.length - 1][1]]);
        for (let k = halfP.length - 2; k >= 1; k--) ring.push([sx, +halfP[k][0], halfP[k][1]]);
        return ring;
      });
      mb.loft(ensureOutwardLoft(sSecs), true, true);
    }, 1);

  addPart('BODY_TailCarbon', 'body', 'carbon',
    '碳纖維尾殼側護蓋與下飾板', '改裝件 / Carbon',
    '實車後座兩側流線收窄 2×2 亮面斜紋碳纖維尾殼，無縫包覆車尾楔形尾燈。',
    [-0.34, 0, 0.22], null, (mb) => {
      const tailStations = [
        [-0.54, 0.088, 0.132, 0.718, 0.742, 0.778],
        [-0.64, 0.094, 0.144, 0.732, 0.766, 0.808],
        [-0.74, 0.092, 0.142, 0.750, 0.788, 0.830],
        [-0.84, 0.082, 0.130, 0.768, 0.806, 0.844],
        [-0.93, 0.062, 0.106, 0.784, 0.818, 0.850],
        [-1.00, 0.036, 0.074, 0.796, 0.824, 0.848],
        [-1.045, 0.016, 0.044, 0.806, 0.824, 0.838],
      ];
      [-1, 1].forEach((sy) => {
        const tSecs = tailStations.map(([tx, yin, yout, zb, zm, zt]) => {
          const ym = 0.5 * (yin + yout);
          return [
            [tx, sy * yin, zb + 0.008],
            [tx, sy * ym, zb],
            [tx, sy * yout, zm - 0.006],
            [tx, sy * (yout - 0.008), zm + 0.016],
            [tx, sy * ym, zt],
            [tx, sy * yin, zt - 0.012],
          ];
        });
        mb.loft(ensureOutwardLoft(tSecs), true, true);
      });
      const utSecs = [
        [[-0.68, -0.092, 0.742], [-0.68, 0, 0.734], [-0.68, +0.092, 0.742], [-0.68, 0, 0.754]],
        [[-0.84, -0.082, 0.772], [-0.84, 0, 0.764], [-0.84, +0.082, 0.772], [-0.84, 0, 0.784]],
        [[-1.00, -0.046, 0.798], [-1.00, 0, 0.792], [-1.00, +0.046, 0.798], [-1.00, 0, 0.808]],
      ];
      mb.loft(ensureOutwardLoft(utSecs), true, true);
    }, 1);

  addPart('BODY_TailLight', 'body', 'taillight_red',
    'LED 楔形高亮度尾燈', 'OEM 63 21',
    '銳利楔形紅光 LED 尾燈總成，緊密嵌合於碳纖維尾殼末端。',
    [-0.42, 0, 0.24], null, (mb) => {
      const tlSecs = [
        [[-0.985, 0, 0.792], [-0.985, -0.042, 0.804], [-0.985, -0.064, 0.838], [-0.985, 0, 0.854], [-0.985, +0.064, 0.838], [-0.985, +0.042, 0.804]],
        [[-1.022, 0, 0.788], [-1.022, -0.036, 0.802], [-1.022, -0.056, 0.836], [-1.022, 0, 0.856], [-1.022, +0.056, 0.836], [-1.022, +0.036, 0.802]],
        [[-1.054, 0, 0.794], [-1.054, -0.022, 0.806], [-1.054, -0.034, 0.832], [-1.054, 0, 0.848], [-1.054, +0.034, 0.832], [-1.054, +0.022, 0.806]],
        [[-1.066, 0, 0.804], [-1.066, -0.008, 0.812], [-1.066, -0.012, 0.826], [-1.066, 0, 0.834], [-1.066, +0.012, 0.826], [-1.066, +0.008, 0.812]],
      ];
      mb.loft(ensureOutwardLoft(tlSecs), true, true);
    }, 2);

  addPart('BODY_RearFender', 'body', 'engine_black',
    '後牌照架與 LED 後方向燈組', 'OEM 46 62',
    '車尾俐落短牌照架、牌照燈罩與雙側後方向燈座。',
    [-0.46, 0, 0.16], null, (mb) => {
      mb.box([-1.022, 0, 0.742], [0.024, 0.096, 0.105], [0, 0.36, 0]);
      mb.box([-1.084, 0, 0.652], [0.014, 0.165, 0.095], [0, 0.36, 0]);
      mb.box([-1.068, 0, 0.736], [0.036, 0.068, 0.020], [0, 0.18, 0]);
      [-1, 1].forEach((sy) => {
        mb.cyl([-1.032, sy * 0.045, 0.748], [-1.038, sy * 0.120, 0.748], 0.007, 0.008, 8, true);
        mb.box([-1.040, sy * 0.130, 0.748], [0.018, 0.036, 0.013]);
      });
    }, 2);

  addPart('BODY_LicensePlate_K1300R', 'body', 'plate_k1300r',
    '台灣重機紅牌（客製 K1300R）', 'Custom Plate',
    '無遮擋客製台灣紅底白字大型重機金屬車牌：K1300R。',
    [-0.58, 0, 0.14], null, (mb) => {
      mb.panel(
        [-1.125, +0.125, 0.578], [-1.125, -0.125, 0.578],
        [-1.072, -0.125, 0.718], [-1.072, +0.125, 0.718], 0.005
      );
    }, 1);

  // =========================================================================
  // 8. HANDLEBARS, CNC TRIPLE CLAMP, SCULPTED TEARDROP MIRRORS & TWIN-DIAL COCKPIT
  // =========================================================================
  addPart('BODY_Handlebars_Mirrors', 'body', 'alu_bright',
    '銀色三角台、手把、拉桿與水滴型後視鏡', 'OEM 32 71',
    'CNC 銀灰鍛造上三角台、寬把、雙側拉桿與實車流線水滴型銀殼後視鏡。',
    [0.28, 0, 0.46], null, (mb) => {
      mb.box([0.402, 0, 0.900], [0.088, 0.215, 0.022], [0, +0.18, 0]);
      mb.cyl([0.404, 0, 0.908], [0.400, 0, 0.922], 0.022, 0.019, 18, true);
      const mProf = [
        [0.00, 0.006, 0.008, 0.000],
        [0.18, 0.014, 0.024, 0.004],
        [0.42, 0.020, 0.036, 0.008],
        [0.68, 0.022, 0.044, 0.012],
        [0.88, 0.018, 0.038, 0.014],
        [1.00, 0.007, 0.016, 0.015],
      ];
      [-1, 1].forEach((sy) => {
        mb.cyl([0.400, sy * 0.085, 0.910], [0.372, sy * 0.158, 0.928], 0.017, 0.015, 14, true);
        mb.cyl([0.372, sy * 0.158, 0.928], [0.328, sy * 0.340, 0.948], 0.014, 0.012, 14, true);
        mb.tube([
          [0.378, sy * 0.232, 0.935],
          [0.390, sy * 0.285, 0.938],
          [0.378, sy * 0.342, 0.942],
          [0.362, sy * 0.366, 0.944],
        ], [0.0055, 0.005, 0.0048, 0.007], 8, true);
        mb.cyl([0.370, sy * 0.212, 0.944], [0.360, sy * 0.260, 1.032], 0.0065, 0.0060, 10, true);
        mb.cyl([0.360, sy * 0.260, 1.032], [0.352, sy * 0.336, 1.132], 0.0060, 0.0055, 10, true);
        mb.sphere([0.352, sy * 0.336, 1.132], [0.011, 0.011, 0.011], 10, 8);
        const mSecs = mProf.map(([mf, rxM, rzM, dzM]) => {
          const my = sy * (0.296 + mf * 0.132);
          const mx = 0.362 - mf * 0.024;
          const mz = 1.124 + dzM;
          const ring = [];
          for (let k = 0; k < 10; k++) {
            const a = (2 * Math.PI * k) / 10;
            const ca = Math.cos(a), sa = Math.sin(a);
            const dx = rxM * (ca > 0 ? 1.25 * ca : 0.55 * ca);
            ring.push([mx + dx, my, mz + rzM * sa]);
          }
          return ring;
        });
        mb.loft(ensureOutwardLoft(mSecs), true, true);
      });
    }, 2);

  addPart('BODY_Cockpit_Grips', 'body', 'rubber_grip',
    '雙環數位儀表總成、握把與煞車油杯', 'OEM 62 11',
    'K1300R 雙環類比數位儀表與遮陽罩、防滑握把、開關總成、平衡端子與煞車油杯。',
    [0.34, 0, 0.50], null, (mb) => {
      [-1, 1].forEach((sy) => {
        mb.cyl([0.352, sy * 0.242, 0.935], [0.314, sy * 0.372, 0.952], 0.0175, 0.0170, 14, true);
        mb.cyl([0.354, sy * 0.238, 0.934], [0.350, sy * 0.248, 0.936], 0.023, 0.023, 14, true);
        mb.cyl([0.314, sy * 0.372, 0.952], [0.306, sy * 0.398, 0.955], 0.0155, 0.0135, 12, true);
        mb.box([0.362, sy * 0.222, 0.934], [0.042, 0.034, 0.044], [0, 0, sy * -0.25]);
      });
      mb.cyl([0.390, -0.175, 0.952], [0.390, -0.175, 0.996], 0.019, 0.020, 14, true);
      mb.cyl([0.390, +0.175, 0.950], [0.390, +0.175, 0.988], 0.016, 0.017, 14, true);
      mb.box([0.502, 0, 0.958], [0.068, 0.168, 0.066], [0, 0.56, 0]);
      const nG = vNorm([-0.82, 0, 0.57]);
      [[-0.042, 0.036], [+0.038, 0.033]].forEach(([gy, gr]) => {
        const gc = [0.494, gy, 0.964];
        mb.cyl(vSub(gc, vScale(nG, 0.012)), vAdd(gc, vScale(nG, 0.014)), gr, gr * 0.94, 18, true);
      });
      mb.box([0.512, 0, 1.002], [0.072, 0.174, 0.012], [0, 0.42, 0]);
    }, 2);

  // =========================================================================
  // 9. REMOVABLE BMW MOTORRAD SPORT EXPANDABLE DUAL PANNIERS
  // =========================================================================
  function buildSportPannier(sideSign, namePrefix, labelZh) {
    const cx = -0.77, cy = sideSign * 0.280, cz = 0.742;
    const tilt = +0.26;

    addPart(`${namePrefix}_Shell`, 'pannier', 'pannier_shell',
      `${labelZh}（銀灰多切面伸縮箱體）`, 'OEM 71 60',
      'BMW Motorrad 原廠 Sport 可擴充側箱多斷面人體工學銀灰外殼（可一鍵拆除／安裝，與兄弟管保持完美安全間距）。',
      [-0.18, sideSign * 0.52, 0.18], null, (mb) => {
        const us = [-0.98, -0.84, -0.62, -0.36, -0.10, +0.16, +0.42, +0.66, +0.86, +0.98];
        const shSecs = us.map((u) => {
          const ring = [];
          for (let k = 0; k < 14; k++) ring.push(pannierPoint(cx, cy, cz, sideSign, tilt, u, (2 * Math.PI * k) / 14));
          return ring;
        });
        mb.loft(ensureOutwardLoft(shSecs), true, true);
      }, 1);

    addPart(`${namePrefix}_Straps`, 'pannier', 'pannier_black',
      `${labelZh}（黑色護帶、環繞防撞樑與提把）`, 'OEM 71 60',
      'BMW Sport 側箱貼合式雙直條護帶、後繞式弧形防撞護樑、頂部提把與後鎖扣總成。',
      [-0.18, sideSign * 0.58, 0.20], null, (mb) => {
        const inSecs = [-0.94, -0.65, -0.25, +0.20, +0.62, +0.92].map((u) => {
          const ring = [];
          for (let k = 0; k < 12; k++) {
            ring.push(pannierPoint(cx, cy - sideSign * 0.036, cz, sideSign, tilt, u, (2 * Math.PI * k) / 12));
          }
          return ring;
        });
        mb.loft(ensureOutwardLoft(inSecs), true, true);

        // Twin thick vertical matte black rib straps hugging the exact outer clamshell
        [-0.28, +0.28].forEach((uRib) => {
          const ribPts = [];
          for (let k = 0; k < 17; k++) {
            const ang = -Math.PI * 0.62 + (k / 16) * (Math.PI * 1.24);
            const p = pannierPoint(cx, cy, cz, sideSign, tilt, uRib, ang);
            const radial = vNorm([0, p[1] - cy, p[2] - cz]);
            ribPts.push(vAdd(p, vScale(radial, 0.008)));
          }
          mb.tube(ribPts, 0.0155, 10, true);
        });

        // Curved wrap-around horizontal protective bumper bar
        const bumpPts = [];
        for (let k = 0; k < 13; k++) {
          if (k < 3) {
            const fracR = k / 3;
            const angB = Math.PI * 0.55 - fracR * Math.PI * 0.58;
            const p = pannierPoint(cx, cy, cz, sideSign, tilt, -0.92 + 0.04 * fracR, angB);
            const outDir = vNorm([-0.75, sideSign * (0.2 + 0.8 * fracR), -0.05]);
            bumpPts.push(vAdd(p, vScale(outDir, 0.012)));
          } else {
            const fracF = (k - 3) / 9;
            const uB = -0.88 + fracF * 1.64;
            const p = pannierPoint(cx, cy, cz, sideSign, tilt, uB, -0.08);
            bumpPts.push([p[0], p[1] + sideSign * 0.011, p[2]]);
          }
        }
        const bumpRadii = [0.018, 0.020, 0.022, 0.023, 0.024, 0.024, 0.024, 0.023, 0.022, 0.021, 0.019, 0.017, 0.014];
        mb.tube(bumpPts, bumpRadii, 10, true);

        // Top carry handle bridge & rear latch housing
        const ct = Math.cos(tilt), st = Math.sin(tilt);
        const locToWorld = (lx, ly, lz) => [cx + lx * ct + lz * st, cy + sideSign * ly, cz - lx * st + lz * ct];
        mb.tube([
          locToWorld(-0.085, -0.010, 0.130),
          locToWorld(-0.068, -0.010, 0.162),
          locToWorld( 0.000, -0.010, 0.168),
          locToWorld(+0.068, -0.010, 0.162),
          locToWorld(+0.085, -0.010, 0.130),
        ], [0.012, 0.013, 0.014, 0.013, 0.012], 8, true);
        mb.box(locToWorld(-0.145, -0.005, 0.116), [0.062, 0.048, 0.036], [0, tilt, 0]);
      }, 1);
  }

  buildSportPannier(-1, 'PANNIER_Right', '右側 BMW Sport 側箱');
  buildSportPannier(+1, 'PANNIER_Left',  '左側 BMW Sport 側箱');
}
