# RZ Creative & Media Studio (វេឡូ & អ៊ែរហ្សិត ស្ទូឌីយោ)
### 100% Offline-First Commercial Photo, Video & Prepress Desktop Suite (Cambodia Edition)

**RZ Creative & Media Studio** is an all-in-one, production-ready **PyQt5 Windows Desktop Suite** combining four self-contained, plug-and-play workspaces inside one unified, colorful, bilingual (**English + Khmer / `EN | ខ្មែរ`**) desktop application.

It is engineered with an **Offline-First architecture** specifically tailored for commercial print shops, photography studios, and digital content creators across Cambodia.

---

## 🏛️ Modular Suite Architecture

```text
rz_creative_suite/
├── main.py                        # Unified App Shell: 4-Tab Nav, EN/ខ្មែរ Switcher, Low/High PC Spec, Telemetry Bar
├── requirements.txt               # PyQt5, opencv-python-headless, Pillow, numpy, reportlab, pypdf, qrcode, python-barcode, pandas, openpyxl, rembg, onnxruntime, yt-dlp, psutil
├── shared/
│   ├── theme.qss                  # Vibrant Dark-Slate & Neon-Gradient Qt StyleSheet (Noto Sans Khmer fallbacks)
│   ├── i18n.py                    # Complete live English (EN) & Khmer (ខ្មែរ) translation dictionary
│   ├── widgets.py                 # Reusable colorful badges, checkerboard canvas, toast overlay, telemetry bar
│   ├── asset_init.py              # Automatic startup asset generator (outfits, stickers, templates, icons)
│   └── offline_engines.py         # 100% Offline algorithms: Chroma-Key/GrabCut, Lanczos4+CLAHE upscaler, Auto White-Balance, DPI check
├── modules/
│   ├── id_photo_studio/           # MODULE 1: RZ ID Photo Studio (30s ID Card + Outfit + Retouch)
│   │   ├── ui_id_photo.py         # 3-pane ID studio, draggable Before/After split slider, outfit gallery, A3 preview
│   │   └── id_processor.py        # QThread worker, OpenCV auto-face alignment, outfit overlay, skin/rosy child retouch, cloud AI stub
│   ├── picsart_editor/            # MODULE 2: RZ PicsArt-Style Photo & Cutout Editor
│   │   ├── ui_picsart.py          # Left tool rail (76px), zoomable canvas, manual erase/restore brush, Khmer text/stickers
│   │   └── cutout_engine.py       # Offline rembg/Chroma-Key fallback, non-destructive filters, bilateral skin smooth, 2x upscaler
│   ├── print_prepress/            # MODULE 3: RZ Print & Prepress Pro (100% Offline Print Shop Tools)
│   │   ├── ui_print_shop.py       # 4-in-1 Dashboard: N-Up Imposition, Bulk Excel->ID/Certificate, QR/Barcode, DPI/CMYK Check
│   │   └── prepress_engine.py     # ReportLab/PyPDF A4/A3/A3+ imposition with 3mm bleed & crop marks, batch Excel merge, QR/Barcodes
│   └── video_downloader/          # MODULE 4: RZ VeloGrab — 50+ Social Video Downloader & Scraper
│       ├── ui_downloader.py       # URL/Channel/Playlist scraper bar, ratio & type filters, colorful queue table, 50+ sites modal
│       └── media_engine.py        # yt-dlp flat channel/playlist scraper, QThreadPool worker, FFmpeg ratio converter
└── assets/
    ├── branding/                  # Suite logo and window icons
    ├── models/                    # Offline cache directory for local ONNX models
    ├── outfits/                   # Default transparent PNG suits, blazers, and school uniforms
    ├── stickers/                  # RZ Pro, Verified, and Gold Star stickers
    └── templates/                 # ID badge template and sample student records CSV
```

---

## 🌟 4 Integrated Creative Workspaces

### 📸 Module 1: RZ ID Photo Studio (កែរូបថតកាត 30s)
* **Offline Auto-Face Alignment (`ផ្ទុករូប និងកែសម្រួលទីតាំងមុខ`)**: Automatic OpenCV face detection and eye-tilt angle straightening, plus manual Zoom, X/Y offset, and Tilt sliders.
* **Adult vs. Child Mode & Outfits (`ជ្រើសអាវ និងកែរូបមនុស្សធំ ឬកុមារ`)**: Switch between Adult/Work ID and Child/Student ID with presets for Men's Suit, Women's Blazer, School Uniform, or Custom PNG upload. Includes Natural Bright Skin, Soft Makeup, and Rosy/Cute Tone sliders.
* **Interactive Before/After Split Slider**: Draggable handle to compare Before vs. After on canvas.
* **Handoff Shortcuts**: 1-click **`Send to RZ Photo Editor →`** and **`Send to Print Imposition →`**.

### 🎨 Module 2: RZ PicsArt-Style Photo & Cutout Editor (កាត់ផ្ទៃ & កែរូប)
* **100% Offline Cutout & Chroma-Key**: One-click AI Background Removal with fallback to Offline Chroma-Key / Magic Wand for colored backdrops.
* **Offline 2x Super-Resolution Upscaling**: Lanczos4 + Denoise + CLAHE + Unsharp Mask to restore blurry client photos sent over Telegram/Messenger.
* **8 Preset Filters & Adjustments**: Vibrant Pop, Warm Golden, Cool Cinema, Soft Pastel, B&W Noir, HDR Crisp, Vintage Film, and Bilateral Facial Smoothing.
* **Khmer Unicode Text & Stickers**: Draggable, shadow-supported Khmer text layers and built-in RZ badges.

### 🖨️ Module 3: RZ Print & Prepress Pro (រៀបពុម្ព A4/A3 & រោងពុម្ព)
* **Smart N-Up Paper Imposition (`រៀបពុម្ពសន្លឹក A4 / A3 / A3+`)**:
  * Paper Sizes: A4, A3, A3+ (13x19"), 4x6" Photo Paper, Letter.
  * Presets: 3x4 cm ID, 4x6 cm Passport, 2x2" Visa, Business Card (90x54mm), ID-1 CR80 Student Card, Square Stickers, Product Labels.
  * Precise vector crop marks (គំនូសកាត់), 3mm bleed margin, safety borders, and 300 / 600 DPI Print-Ready PDF export via ReportLab.
* **Bulk ID Card & Certificate Mail-Merge (`ព្រីនកាតសិស្ស / ប័ណ្ណសរសើរម្តងរាប់រយនាក់`)**:
  * Imports `.xlsx` or `.csv` lists (Name, ID_Code, Role, Photo_Filename) and merges each student/employee into a badge template with Khmer Unicode text support.
* **Offline QR Code & Barcode Studio (`បង្កើត QR / Barcode & ស្ទីគ័រ`)**:
  * Generates vector QR Codes (URL, Wi-Fi, Phone, KHQR/Payment) and Code128 / EAN13 Barcodes with custom titles/prices underneath.
* **Prepress DPI & CMYK Quality Checker (`ពិនិត្យគុណភាព & ពណ៌`)**:
  * Evaluates effective print DPI (Green >= 300 DPI, Yellow 200-299, Red < 200 DPI), Auto Levels & White Balance to fix dark/yellowish indoor photos, and CMYK PDF export.

### 🚀 Module 4: RZ VeloGrab — 50+ Social Video Downloader (ទាញយកវីដេអូ 50+)
* Scrapes single videos, Shorts/Reels, channels, and playlists from 50+ platforms (YouTube, TikTok, Facebook, Instagram, Douyin, Bilibili, etc.).
* Aspect ratio filtering (16:9, 9:16, 1:1, 3:4, 4:3) and optional FFmpeg post-processing converter.
* Hardware Spec Aware: Low-Spec PC (1 concurrent download, -N 2 fragments) vs. High-Spec PC (4 concurrent downloads, -N 8 fragments).

---

## 🚀 Quick Start Guide

### 1. One-Click Setup & Quick Launcher (Windows)
Simply double-click `setup_rz_studio.bat`. It will automatically:
- Verify Python and install all dependencies.
- Create a Windows Desktop shortcut ("RZ Creative & Media Studio").
- Launch the application directly.

### 2. Manual Installation
```bash
pip install -r requirements.txt
python run.py
```

### 3. Build Windows Executable & Installer
To compile the standalone desktop distribution:
```bash
build_exe.bat
```

To generate the standard Windows Setup Wizard (`RZ_Studio_Setup_v2.1.0.exe`):
```bash
installer\build_installer.bat
```

### 4. Push Updates to GitHub (1-Click)
Simply double-click `push_to_git.bat`. It will stage all changes, ask for a commit message (or use default timestamp), and push directly to `origin/main`.


---

## 🔄 In-App Auto-Updates & GitHub Releases
* **One-Click Update**: Click the **`🔄 Updates (កំណែថ្មី)`** button on the top navigation bar at any time.
* **Direct GitHub Releases**: The suite automatically checks the latest version tag from [GitHub Repository](https://github.com/xiaohonger80-creator/RZ-Studio---Printing-Media) and provides 1-click download of the updated installer or source archive.
* **100% Offline Tolerance**: If you are disconnected from the internet, the suite functions completely normally without freezing or hanging.

---

## 🍃 Low-Spec PC Hardware Optimization
RZ Creative & Media Studio includes intelligent hardware detection:
* **Auto-Detection**: On launch, the app inspects CPU cores and RAM. If the machine has $\le 8.5\text{ GB}$ RAM or $\le 4$ CPU cores, it automatically activates the **Low-Spec Profile (🍃 កុំព្យូទ័រមធ្យម)**.
* **Low-Spec Mode Perks**: Restricts concurrent background video downloads to 1 stream, downsamples live video previews to minimize memory footprint, and leverages ultra-lightweight OpenCV offline Chroma-Key/GrabCut rather than heavy GPU-dependent models.
* **Manual Toggle**: Users can switch between 🍃 Low-Spec and 🚀 High-Spec at any time via the top navigation toggle button.

