# BMW K1300R (K43) V2 — 3D 爆炸圖 × RealOEM 11 碼原廠料號

[English](./README.md) | **繁體中文**

這是一個全程 **0 元**（免付費訂閱、免買點數）打造的 **BMW K1300R (K43)** 客製 3D 爆炸分解展示系統，同時也是一套可複製套用到其他機車的開源範本／SOP（技術棧：**Blender 4.0.2** + **WebGL2** + **FFmpeg** + **Cloudflare Pages**）。

- **線上展示站（支援 繁中 / EN 切換）**：https://k1300r-3d.pages.dev
- **互動 3D 爆炸圖檢視器**：https://k1300r-3d.pages.dev/viewer
- **GitHub Repository**：https://github.com/ncslsa/moto-3d-exploded

---

## 專案特色與規格

- **63 組獨立可拆模組**：
  - 34 件精雕外觀、懸吊、輪圈、燈具與可拆雙側箱
  - **20 件 55° 前傾直列四缸引擎內部機構**（集氣箱、46mm 四喉節流閥、高壓考耳、DOHC 雙凸輪軸、活塞連桿、曲軸、6 速卡匣變速箱、多片離合器、水幫浦、銅線定子等）
  - 9 件鋁車架與排氣系統（**Two Brothers Racing** 鈦合金圓筒尾段＋碳纖尾蓋＋銀色多孔防燙蓋）
- **BMW Sport 可拆雙側箱**：支援一鍵切換 **街車模式（拆箱）** ↔ **旅行模式（裝箱）**。
- **BMW RealOEM K43 11 碼原廠料號**：`data/k1300r_realoem_parts.json` 完整收錄 `63 / 63` 筆對應資料（其中 **56 筆**經官方零件目錄驗證，7 筆改裝／選配誠實標記為 `verified: false`）。檢視器內建關鍵字搜尋與一鍵複製料號。
- **10 秒手機友善 360° 旋轉影片**：H.264 MP4（`yuv420p`、`30 fps`、`+faststart`、7.6 MB），完整呈現「組裝 → 360° 旋轉炸開 → 車尾 `K1300R` 紅牌與左側 Paralever 單搖臂 → 重新結合循環」。
- **雙語介面（繁中 / EN）**：首頁與互動 3D 檢視器皆提供右上角 `繁中 | EN` 即時切換，並透過 `localStorage` 與 `?lang=` 參數自動記憶語系。
- **手機操作優化**：高對比深色控制台、單指旋轉、雙指縮放（Pinch-to-zoom）、以及放寬裁切面（`0.01 .. 80.0`），避免放大檢視時爆炸圖消失。
- **隱私保護**：實車原始照片（`refs/`）、去背檔（`cutouts/`）與 121 MB 暫存影格（`renders/video_frames/`）已列入 `.gitignore`，不會上傳至 GitHub。

---

## 目錄結構

```text
k1300r-3d/
├── CONTRACT.md                     # 座標系、比例尺與三模組介面規範
├── README.md                       # 英文說明文件（GitHub 預設顯示）
├── README.zh-TW.md                 # 繁體中文說明文件
├── blender/                        # Blender 4.0.2 參數化建模、貼圖與影片渲染
│   ├── gen_textures.py             # 程序化 PBR 貼圖生成（11 張 PNG）
│   ├── mod_exterior.py             # 34 件外觀／懸吊／雙側箱精雕模組
│   ├── mod_engine.py               # 20 件 55° 直列四缸引擎內部機構
│   ├── mod_frame_exhaust.py        # 9 件鋁車架與 Two Brothers 排氣系統
│   ├── build_k1300r_v2.py          # 整合輸出 .blend / .glb 與 5 張 Cycles 檢核圖
│   └── render_k1300r_video.py      # 10 秒 360° 分解結合影格渲染（支援斷點續傳）
├── data/
│   └── k1300r_realoem_parts.json   # BMW K1300R (K43) 63 筆 11 碼 RealOEM 料號清冊
├── web/
│   ├── v2_shell.html               # WebGL2 PBR 檢視器外殼（繁中/EN、雙指縮放、高對比 UI）
│   ├── mod_exterior_web.js         # WebGL2 外觀幾何模組
│   ├── mod_engine_web.js           # WebGL2 引擎幾何模組
│   ├── mod_frame_exhaust_web.js    # WebGL2 車架與排氣幾何模組
│   └── build_v2_html.py            # 自動注入 JSON/JS、執行 node --check 與乾跑檢查
├── textures/                       # 程序化 PBR 貼圖 (PNG)
├── renders/                        # 最終 Cycles 攝影棚檢核圖
├── output/                         # 匯出產物 (.blend, .glb, .mp4, 獨立 HTML)
└── site/                           # Cloudflare Pages 部署靜態站
```

---

## 環境需求與重建／部署指令

全程使用免費開源工具：
- **Blender 4.0+**（若匯出 glTF 缺少 `numpy`，請安裝 `python3-numpy`）
- **Node.js 18+**（供 `node --check` 與幾何乾跑檢查）
- **Python 3.10+**（`numpy`、`Pillow`）
- **FFmpeg**（壓製手機相容 H.264 MP4）

```bash
# 1. 重新產生程序化 PBR 貼圖
python3 blender/gen_textures.py

# 2. 透過 Blender 建置 V2 .blend / .glb 與 5 張攝影棚檢核圖
blender --background --python blender/build_k1300r_v2.py

# 3. 建置互動 3D 爆炸圖 HTML（自動驗證 JS 語法與 63/63 料號對應）
python3 web/build_v2_html.py

# 4. 同步到 Cloudflare Pages 靜態站（公開站使用 cdn.tailwindcss.com）
sed 's|https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js|https://cdn.tailwindcss.com|g' \
  output/bmw_k1300r_v2_exploded_viewer.html > site/viewer.html

# 5. （選用）將渲染完成的影格壓製成 10 秒手機友善 MP4
ffmpeg -y -framerate 30 -i renders/video_frames/frame_%03d.png \
  -c:v libx264 -pix_fmt yuv420p -crf 20 -movflags +faststart \
  output/bmw_k1300r_v2_360_explode_10s.mp4

# 6. 部署至 Cloudflare Pages
npx wrangler pages deploy site --project-name=k1300r-3d --branch=main
```

> **無 GPU 環境提醒**：若 Blender 編譯時不含 OpenImageDenoiser，請維持 `scene.cycles.use_denoising = False`。`render_k1300r_video.py` 已內建跳過已存在且 `> 10 KB` 的 PNG 影格，方便分段續傳避免逾時。

---

## 其他人想換成自己的機車，該怎麼使用？

這個專案是**參數化 3D 展示範本**，**不是「丟照片進去就自動變出新車」的工具**；如果只換照片不改程式，畫面顯示的仍會是 K1300R。建議照以下方式套用：

### 可直接沿用的部分（約 60%–70%）
- `CONTRACT.md`：統一座標系（`+X` 前、`+Y` 左、`-Y` 右、`+Z` 上；WebGL2 映射 `b2gl(x,y,z) → (x,z,-y)`）與三模組分工方式。
- `web/v2_shell.html`：WebGL2 PBR 檢視器、高對比深色 UI、雙指縮放、爆炸階段進度條、RealOEM 搜尋清冊、一鍵複製料號與 **繁中 / EN 切換**。
- `web/build_v2_html.py`：自動注入資料、語法檢查與料號對應驗證管線。
- `blender/render_k1300r_video.py` ＋ `ffmpeg`：10 秒 360° 分解結合影片產製流程。
- `site/index.html`：Cloudflare Pages 雙語展示首頁模板。

### 需要依新車重做的部分
1. **準備多角度實車照**：左右正側、前後 45°、正前／正尾、儀表座艙、輪框與煞車、排氣管、引擎細節、以及側箱或改裝品特寫。
2. **重寫三組幾何模組**：依新車比例修改 `mod_exterior.py/.js`、`mod_engine.py/.js`（單缸／雙缸／V2／水平對臥／直四配置不同）與 `mod_frame_exhaust.py/.js`。
3. **更新貼圖文字**：修改 `blender/gen_textures.py` 中的車牌號碼、廠徽、型號字樣與排氣管銘牌。
4. **重新查詢零件號碼 (`data/*.json`)**：可從各品牌公開零件圖庫查表建立：
   - **BMW**：RealOEM、MaxBMW、Bob's Motorcycles
   - **Honda / Yamaha / Kawasaki / Suzuki**：Partzilla、CMSNL、Webike 原廠零件圖庫、Megazip
   - **Ducati / Triumph / KTM**：官方 PDF 零件手冊或經銷商查詢網
   - **改裝品**：查詢改裝品牌型號，並在 JSON 標記 `verified: false` 與原廠料號區隔。

> ⚠️ **訂料提醒**：同一車款不同**年份、地區版本（歐規／美規／台規）**的料號可能不同，若真的要購買零件叫料，請務必再以**車身號碼（VIN）**核對。

---

## 說明與聲明

本專案作為 3D 爆炸圖工作流與雙語展示網站範本公開分享。文中提及之 BMW、K1300R、RealOEM、Two Brothers Racing 等名稱均屬各原廠商標所有。
