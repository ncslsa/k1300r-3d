# BMW K1300R (K43) V2 — 3D 爆炸圖 × RealOEM 11 碼料號 × Cloudflare Pages

客製 **BMW K1300R (K43)** 3D 爆炸分解系統，全程零付費成本打造：
- **線上網站**：https://k1300r-3d.pages.dev （支援 **繁中 / EN** 即時切換）
- **互動 3D 檢視器**：https://k1300r-3d.pages.dev/viewer
- **規格**：深灰綠金屬烤漆、Two Brothers Racing 鈦合金排氣管、碳纖下導流、BMW Sport 可拆雙側箱（街車／旅行切換）、紅牌 `K1300R`
- **規模**：63 組獨立可拆模組（含 20 件 55° 直列四缸引擎內部機構）、63/63 對應 BMW RealOEM 11 碼料號（56 筆官方目錄驗證）
- **手機友善影片**：10 秒 360° 分解＋結合循環展示 MP4（H.264 `yuv420p` / 30 fps / `+faststart`）

## 目錄結構

```text
k1300r-3d/
├── CONTRACT.md                  # 座標系、比例尺與模組介面規範
├── blender/                     # Blender 4.0.2 參數化建模、貼圖與影片渲染腳本
│   ├── gen_textures.py
│   ├── mod_exterior.py          # 34 件外觀／懸吊／雙側箱精雕模組
│   ├── mod_engine.py            # 20 件 55° 直列四缸引擎內部機構
│   ├── mod_frame_exhaust.py     # 9 件鋁車架與 Two Brothers 排氣系統
│   ├── build_k1300r_v2.py       # 整合輸出 .blend / .glb 與 5 張 Cycles 檢核圖
│   └── render_k1300r_video.py   # 10 秒 360° 分解結合動畫影格渲染（支援續傳）
├── data/
│   └── k1300r_realoem_parts.json  # BMW K1300R (K43) 63 筆 11 碼 RealOEM 料號清冊
├── web/
│   ├── v2_shell.html            # WebGL2 PBR 檢視器外殼（高對比深色 UI、雙指縮放、繁中/EN 切換）
│   ├── mod_exterior_web.js
│   ├── mod_engine_web.js
│   ├── mod_frame_exhaust_web.js
│   └── build_v2_html.py         # 注入 JSON/JS、執行 node --check 與乾跑檢查
├── textures/                    # 11 張程序化 PBR 貼圖 (PNG)
├── renders/                     # 最終 Cycles 攝影棚檢核圖（不含 121 MB 暫存影格）
├── output/                      # 匯出產物 (.blend, .glb, .mp4, 獨立 HTML)
└── site/                        # Cloudflare Pages 部署靜態站（含繁中/EN 首頁與檢視器）
```

## 重建與部署指令

```bash
# 1. 重新產生程序化貼圖
python3 blender/gen_textures.py

# 2. 透過 Blender 建置 .blend / .glb 與攝影棚檢核圖
blender --background --python blender/build_k1300r_v2.py

# 3. 建置互動 3D 爆炸圖 HTML（含 JS 語法與 63/63 料號乾跑檢查）
python3 web/build_v2_html.py

# 4. 同步到 Cloudflare Pages 靜態站（公開站使用 cdn.tailwindcss.com）
sed 's|https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js|https://cdn.tailwindcss.com|g' \
  output/bmw_k1300r_v2_exploded_viewer.html > site/viewer.html

# 5. 部署至 Cloudflare Pages
npx wrangler pages deploy site --project-name=k1300r-3d --branch=main
```

> 註：實車原始照片（含車牌影像）已列入 `.gitignore`（`refs/`），不會推送至 GitHub。
