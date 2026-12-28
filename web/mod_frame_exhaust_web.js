function buildFrameExhaustWeb(addPart, V3) {
  addPart('FRAME_MainBridge','exhaust','frame_silver','銀灰壓鑄鋁合金橋式主車架','OEM 46 51','K1300R 寬幅雙翼樑鋁合金鑄造主車架與三角引擎吊耳補強結構。',[0,0,0.09],null, mb => {
    [-1,1].forEach(sy => {
      mb.tube([[0.43,sy*0.082,0.795],[0.26,sy*0.152,0.655],[0.04,sy*0.174,0.612],[-0.20,sy*0.168,0.592],[-0.33,sy*0.154,0.500],[-0.34,sy*0.142,0.355]],[0.028,0.039,0.045,0.047,0.043,0.033],12);
      mb.cyl([0.20,sy*0.158,0.625],[0.14,sy*0.162,0.480],0.022,0.020,10);
      mb.cyl([0.01,sy*0.172,0.605],[0.14,sy*0.162,0.480],0.022,0.020,10);
      mb.cyl([-0.34,sy*0.125,0.415],[-0.34,sy*0.172,0.415],0.036,0.034,14);
    });
    mb.cyl([0.44,0,0.675],[0.39,0,0.875],0.037,0.035,16);
    mb.cyl([-0.32,-0.145,0.555],[-0.32,0.145,0.555],0.024,0.024,12);
  }, 3);

  addPart('FRAME_RearSubframe','exhaust','engine_black','黑色副車架與腳踏總成','OEM 46 51','鏤空強化後副車架、騎士腳踏與後座腳踏支架。',[-0.18,0,0.16],null, mb => {
    [-1,1].forEach(sy => {
      mb.cyl([-0.31,sy*0.135,0.585],[-0.95,sy*0.105,0.815],0.016,0.014,9);
      mb.cyl([-0.34,sy*0.135,0.430],[-0.72,sy*0.125,0.695],0.015,0.013,9);
      mb.cyl([-0.52,sy*0.132,0.640],[-0.58,sy*0.165,0.500],0.012,0.010,8);
      mb.cyl([-0.64,sy*0.128,0.700],[-0.58,sy*0.165,0.500],0.012,0.010,8);
      mb.cyl([-0.36,sy*0.145,0.340],[-0.36,sy*0.238,0.340],0.012,0.011,9);
      mb.cyl([-0.58,sy*0.165,0.500],[-0.58,sy*0.228,0.500],0.010,0.009,9);
    });
  }, 3);

  addPart('FRAME_HeelGuards','exhaust','alu_bright','鋁合金騎士防燙護踵板','OEM 46 71','腳踏上方銀色鍛造鋁護踵飾板。',[-0.12,0,-0.06],null, mb => {
    [-1,1].forEach(sy => mb.box([-0.39,sy*0.165,0.415],[0.065,0.010,0.112],[0,-0.35,0]));
  }, 3);

  addPart('FRAME_PannierRails_Rack','body','engine_black','原廠後貨架與側箱快拆支架','OEM 71 60','拆下側箱後保留之黑色鋁合金後貨架與 BMW Sport 側箱掛載鐵架。',[-0.30,0,0.28],null, mb => {
    mb.box([-0.98,0,0.878],[0.26,0.21,0.015]);
    [-1,1].forEach(sy => {
      mb.tube([[-0.74,sy*0.12,0.80],[-0.86,sy*0.115,0.862],[-1.04,sy*0.095,0.875]],0.011,9);
      mb.tube([[-0.56,sy*0.145,0.65],[-0.62,sy*0.165,0.61],[-0.88,sy*0.165,0.68],[-0.92,sy*0.125,0.79]],0.009,9);
    });
  }, 1);

  addPart('EXHAUST_Headers_Midpipe','exhaust','exhaust_pipe','4合1 不鏽鋼前段與中段排氣管','OEM 18 11','高溫回火金屬質感四出頭段、三元催化匯流段與中段管路。',[-0.08,-0.22,-0.20],null, mb => {
    [-0.112,-0.037,0.037,0.112].forEach(cy => mb.tube([[0.24,cy,0.435],[0.29,cy*0.85,0.275],[0.14,cy*0.55,0.192],[-0.22,-0.06,0.200]],0.020,10));
    mb.tube([[-0.22,-0.06,0.200],[-0.42,-0.155,0.255],[-0.62,-0.198,0.348]],[0.032,0.030,0.032],12);
  }, 3);

  addPart('EXHAUST_HeatShield','exhaust','alu_bright','原廠開孔銀色中段防燙蓋','OEM 18 12','中段集氣管與兄弟管銜接處的銀色金屬開孔防燙護蓋。',[-0.16,-0.34,-0.10],null, mb => {
    mb.tube([[-0.43,-0.172,0.265],[-0.58,-0.206,0.332]],[0.044,0.040],12);
  }, 3);

  const mp1 = [-0.61,-0.208,0.345], mp2 = [-1.03,-0.238,0.575];
  const mt = V3.norm(V3.sub(mp2, mp1));
  addPart('EXHAUST_TwoBrothers','exhaust','exhaust_tbr','Two Brothers Racing 兄弟管（拉絲鈦合金筒）','改裝件 / TBR','美製 Two Brothers Racing M-2 V.A.L.E. 圓筒排氣管、開孔鋁束環與經典黃黑廠徽。',[-0.30,-0.44,-0.02],null, mb => {
    let od = [0,-1,0]; const dot = V3.dot(od, mt);
    od = V3.norm([od[0]-mt[0]*dot, od[1]-mt[1]*dot, od[2]-mt[2]*dot]);
    const um = V3.norm(V3.cross(mt, od));
    const segs = 28, r = 0.064, s1 = [], s2 = [];
    for (let i=0;i<=segs;i++) {
      const a = 2*Math.PI*(i/segs - 0.5), ca=Math.cos(a), sa=Math.sin(a);
      const rad = [(od[0]*ca+um[0]*sa)*r, (od[1]*ca+um[1]*sa)*r, (od[2]*ca+um[2]*sa)*r];
      s1.push(V3.add(mp1, rad)); s2.push(V3.add(mp2, rad));
    }
    mb.loft([s2, s1], false, false);
    const mid = V3.mul(V3.add(mp1, mp2), 0.5);
    mb.cyl(V3.add(mid, V3.mul(mt,-0.021)), V3.add(mid, V3.mul(mt,0.021)), r+0.005, r+0.005, 24);
    mb.cyl([mid[0],mid[1]+0.01,mid[2]+0.055],[-0.58,-0.168,0.51],0.009,0.009,8);
  }, 3);

  addPart('EXHAUST_CarbonTip','exhaust','carbon','排氣管碳纖維尾蓋','改裝件 / TBR','Two Brothers Racing 圓錐 2×2 斜紋碳纖維出口尾蓋。',[-0.42,-0.50,0.04],null, mb => {
    mb.cyl(mp2, V3.add(mp2, V3.mul(mt, 0.068)), 0.064, 0.041, 22, true);
  }, 3);

  addPart('EXHAUST_OutletBore','exhaust','exhaust_bore','排氣管消音出口內口','改裝件 / TBR','尾段黑化排氣出口內孔。',[-0.44,-0.51,0.05],null, mb => {
    mb.cyl(V3.add(mp2, V3.mul(mt, 0.055)), V3.add(mp2, V3.mul(mt, 0.073)), 0.028, 0.028, 18, true);
  }, 3);
}
