# BMW K1300R (K43) V2 — 3D Exploded View × RealOEM Parts Catalog

**English** | [繁體中文](./README.zh-TW.md)

A **zero-cost** custom 3D exploded-view showcase and reusable workflow template built for a **BMW K1300R (K43)** using **Blender 4.0.2**, **WebGL2**, **FFmpeg**, and **Cloudflare Pages**.

- **Live Site (EN / 繁中 toggle)**: https://k1300r-3d.pages.dev
- **Interactive 3D Viewer**: https://k1300r-3d.pages.dev/viewer
- **Repository**: https://github.com/ncslsa/moto-3d-exploded

---

## Highlights & Specs

- **63 Modular Assemblies**:
  - 34 sculpted exterior, suspension, wheel, lighting, and removable pannier parts
  - 20-part **55° forward-inclined inline-4 engine cutaway** (airbox, 46 mm throttle bodies, stick coils, DOHC cams, pistons, crankshaft, 6-speed cassette gearbox, clutch basket, water pump, copper stator, etc.)
  - 9 frame & exhaust parts (**Two Brothers Racing** brushed titanium muffler with carbon end-cap & perforated silver heat shield)
- **Removable BMW Sport Dual Panniers**: One-click toggle between **Streetfighter** and **Touring** configurations.
- **BMW RealOEM K43 11-Digit Catalog**: `63 / 63` parts mapped in `data/k1300r_realoem_parts.json` (**56 verified** from official microfiche sources; 7 optional/aftermarket items honestly marked `verified: false`). Searchable in-viewer with one-click OEM code copy.
- **10-Second Mobile Showcase Video**: H.264 MP4 (`yuv420p`, `30 fps`, `+faststart`, 7.6 MB) showing assembled hero → 360° orbit + explode → rear plate & left Paralever swingarm → re-assemble loop.
- **Bilingual UI (English / Traditional Chinese)**: Both `index.html` and `viewer.html` include a live `繁中 | EN` switcher persisted via `localStorage` and `?lang=` query params.
- **Mobile-Friendly Controls**: High-contrast dark UI, single-finger orbit, two-finger pinch-to-zoom, and widened clip planes (`0.01 .. 80.0`) so parts stay visible when zoomed in.
- **Privacy**: Raw reference photos (`refs/`), cutouts (`cutouts/`), and large intermediate render frames (`renders/video_frames/`) are excluded via `.gitignore`.

---

## Directory Structure

```text
k1300r-3d/
├── CONTRACT.md                     # Coordinate system, scale & module contract
├── README.md                       # English documentation (default)
├── README.zh-TW.md                 # Traditional Chinese documentation
├── blender/                        # Blender 4.0.2 parametric scripts & renders
│   ├── gen_textures.py             # Procedural PBR textures (11 PNGs)
│   ├── mod_exterior.py             # 34 exterior / suspension / pannier parts
│   ├── mod_engine.py               # 20-part 55° inline-4 engine cutaway
│   ├── mod_frame_exhaust.py        # 9 frame & Two Brothers exhaust parts
│   ├── build_k1300r_v2.py          # Integrates V2 .blend / .glb & 5 Cycles renders
│   └── render_k1300r_video.py      # 10s 360° explode/assemble frame renderer (resumable)
├── data/
│   └── k1300r_realoem_parts.json   # 63-entry BMW K1300R (K43) 11-digit OEM catalog
├── web/
│   ├── v2_shell.html               # WebGL2 PBR viewer shell (EN/ZH, pinch-zoom, dark UI)
│   ├── mod_exterior_web.js         # WebGL2 exterior geometry
│   ├── mod_engine_web.js           # WebGL2 engine geometry
│   ├── mod_frame_exhaust_web.js    # WebGL2 frame & exhaust geometry
│   └── build_v2_html.py            # Injects JSON/JS, runs node --check & dry-run
├── textures/                       # Generated PBR textures (PNG)
├── renders/                        # Final Cycles studio verification renders
├── output/                         # Exported .blend, .glb, .mp4 & standalone HTML
└── site/                           # Cloudflare Pages static deploy folder
```

---

## Prerequisites & Rebuild Commands

Free open-source tools required:
- **Blender 4.0+** (install `python3-numpy` if glTF export complains)
- **Node.js 18+** (for `node --check` and dry-run validation)
- **Python 3.10+** (`numpy`, `Pillow` for texture generation)
- **FFmpeg** (for mobile-compatible H.264 MP4 encoding)

```bash
# 1. Regenerate procedural PBR textures
python3 blender/gen_textures.py

# 2. Build V2 .blend, .glb, and 5 Cycles studio renders
blender --background --python blender/build_k1300r_v2.py

# 3. Assemble interactive WebGL2 HTML (runs syntax check + 63/63 RealOEM dry-run)
python3 web/build_v2_html.py

# 4. Stage public viewer (swap Tailwind CDN URL for Cloudflare Pages)
sed 's|https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js|https://cdn.tailwindcss.com|g' \
  output/bmw_k1300r_v2_exploded_viewer.html > site/viewer.html

# 5. (Optional) Encode 10s mobile H.264 MP4 after rendering frames
ffmpeg -y -framerate 30 -i renders/video_frames/frame_%03d.png \
  -c:v libx264 -pix_fmt yuv420p -crf 20 -movflags +faststart \
  output/bmw_k1300r_v2_360_explode_10s.mp4

# 6. Deploy to Cloudflare Pages
npx wrangler pages deploy site --project-name=k1300r-3d --branch=main
```

> **Note for CPU-only machines**: `scene.cycles.use_denoising = False` is used if Blender was built without OpenImageDenoiser. `render_k1300r_video.py` skips existing PNGs larger than 10 KB so long renders can resume safely.

---

## Adapting This Repo for Your Own Motorcycle

This repository is a **parametric 3D showcase template**, not an automatic photo-to-3D converter. Swapping in photos alone will still display the K1300R, because the geometry and part catalog are coded specifically for the K43.

### What you can reuse directly (~60–70%)
- `CONTRACT.md` — coordinate convention (`+X` front, `+Y` left, `-Y` right, `+Z` up; WebGL2 `b2gl(x,y,z) → (x,z,-y)`) and 3-module split
- `web/v2_shell.html` — WebGL2 PBR engine, high-contrast UI, pinch-zoom, exploded stage bar, searchable OEM catalog, one-click copy, and `繁中 / EN` toggle
- `web/build_v2_html.py` — automated HTML assembly, syntax check, and catalog key matching check
- `blender/render_k1300r_video.py` & `ffmpeg` recipe — 10-second 360° explode/assemble mobile video pipeline
- `site/index.html` — bilingual Cloudflare Pages landing page template

### What you need to customize for a new bike
1. **Reference photos**: Capture left/right side profiles, front/rear 45°, dead front/rear, cockpit, wheels/brakes, exhaust, engine close-ups, and any luggage/aftermarket parts.
2. **Geometry modules**: Rewrite `mod_exterior.py/.js`, `mod_engine.py/.js` (single, twin, V-twin, boxer, or inline-4 layout), and `mod_frame_exhaust.py/.js` to match your bike's proportions.
3. **Textures**: Update `blender/gen_textures.py` with your license plate text, brand roundel/emblems, model decals, and exhaust badge.
4. **OEM Part Catalog (`data/*.json`)**: Look up your bike's genuine part numbers from public microfiche catalogs:
   - **BMW**: RealOEM, MaxBMW, Bob's Motorcycles
   - **Honda / Yamaha / Kawasaki / Suzuki**: Partzilla, CMSNL, Webike, Megazip
   - **Ducati / Triumph / KTM**: Official PDF parts catalogs or dealer microfiches
   - **Aftermarket parts**: Check the manufacturer's SKU directly and mark `verified: false` to distinguish from OEM codes.

> ⚠️ **VIN Disclaimer**: Part numbers vary by model year and regional spec (ECE / US / TW). Always double-check against your **VIN** before ordering actual parts.

---

## License / Notes

Shared as a reference workflow and community example. BMW, K1300R, RealOEM, and Two Brothers Racing names belong to their respective trademark holders.
