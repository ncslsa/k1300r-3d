import json, os, re, subprocess, tempfile

SHELL = "/home/antigravity/k1300r-3d/web/v2_shell.html"
OEM_JSON = "/home/antigravity/k1300r-3d/data/k1300r_realoem_parts.json"
MOD_EXT = "/home/antigravity/k1300r-3d/web/mod_exterior_web.js"
MOD_ENG = "/home/antigravity/k1300r-3d/web/mod_engine_web.js"
MOD_FRM = "/home/antigravity/k1300r-3d/web/mod_frame_exhaust_web.js"
OUT_HTML = "/home/antigravity/k1300r-3d/output/bmw_k1300r_v2_exploded_viewer.html"

html = open(SHELL, encoding="utf-8").read()
oem_data = json.load(open(OEM_JSON, encoding="utf-8"))
oem_compact = json.dumps(oem_data, ensure_ascii=False, separators=(",", ":"))

html = html.replace("/*__REALOEM_JSON__*/", oem_compact)
html = html.replace("/*__MOD_EXTERIOR_JS__*/", open(MOD_EXT, encoding="utf-8").read())
html = html.replace("/*__MOD_ENGINE_JS__*/", open(MOD_ENG, encoding="utf-8").read())
html = html.replace("/*__MOD_FRAME_EXHAUST_JS__*/", open(MOD_FRM, encoding="utf-8").read())

with open(OUT_HTML, "w", encoding="utf-8") as f:
    f.write(html)

# Syntax check inline JS with node --check
scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
assert len(scripts) == 1
with tempfile.NamedTemporaryFile(suffix=".js", mode="w", encoding="utf-8", delete=False) as tf:
    tf.write(scripts[0])
    js_path = tf.name
r = subprocess.run(["node", "--check", js_path], capture_output=True, text=True)
os.unlink(js_path)
print("node --check:", r.returncode, r.stderr)
assert r.returncode == 0, f"JS syntax error: {r.stderr}"

# Dry-run all 3 geometry builders in Node to verify zero runtime exceptions & 100% RealOEM key match
dry_code = f"""
const REALOEM = {oem_compact};
const V3 = {{
  add:(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]], sub:(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],
  mul:(a,s)=>[a[0]*s,a[1]*s,a[2]*s], dot:(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],
  cross:(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],
  len:(a)=>Math.hypot(a[0],a[1],a[2]), norm:(a)=>{{const l=Math.hypot(a[0],a[1],a[2])||1;return[a[0]/l,a[1]/l,a[2]/l];}}
}};
class MockMB {{
  constructor(){{ this.calls=0; }}
  addQuad(){{this.calls++;}} box(){{this.calls++;}} cyl(){{this.calls++;}} sphere(){{this.calls++;}}
  torus(){{this.calls++;}} loft(){{this.calls++;}} tube(){{this.calls++;}} helix(){{this.calls++;}}
  panel(){{this.calls++;}} disc(){{this.calls++;}}
}}
const parts = [];
function addPart(name, group, matKey, label, oem, desc, ex, eex, fn, stage) {{
  const mb = new MockMB();
  fn(mb);
  if (!mb.calls) throw new Error('Empty geometry for ' + name);
  const hit = !!REALOEM.parts[name];
  parts.push({{name, group, matKey, hit, verified: !!(REALOEM.parts[name] && REALOEM.parts[name].verified)}});
}}
{open(MOD_EXT, encoding="utf-8").read()}
{open(MOD_ENG, encoding="utf-8").read()}
{open(MOD_FRM, encoding="utf-8").read()}
buildExteriorWeb(addPart, V3);
buildEngineWeb(addPart, V3);
buildFrameExhaustWeb(addPart, V3);
const missing = parts.filter(p => !p.hit).map(p => p.name);
const verified = parts.filter(p => p.verified).length;
console.log(JSON.stringify({{total: parts.length, matched: parts.length - missing.length, verified, missing}}));
"""
with tempfile.NamedTemporaryFile(suffix=".js", mode="w", encoding="utf-8", delete=False) as tf2:
    tf2.write(dry_code)
    dry_path = tf2.name
r2 = subprocess.run(["node", dry_path], capture_output=True, text=True)
os.unlink(dry_path)
print("Dry-run:", r2.returncode, r2.stdout.strip(), r2.stderr.strip())
assert r2.returncode == 0
print(f"Assembled {OUT_HTML} ({os.path.getsize(OUT_HTML)/1024:.1f} KB)")
