"""
Unified Bilingual Live Translation Engine (English + Khmer / EN | ខ្មែរ)
Supports instant dynamic UI retranslation across all modules without restarting.
"""

from typing import Dict, Callable, List
from PyQt5.QtCore import QObject, pyqtSignal

LANG_EN = "en"
LANG_KM = "km"

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    # === App Shell & Navigation ===
    "app_title": {
        "en": "RZ Creative & Media Studio",
        "km": "វេឡូ & អ៊ែរហ្សិត ស្ទូឌីយោ",
    },
    "tab_id_photo": {
        "en": "📸 RZ ID Photo",
        "km": "📸 កែរូបថតកាត 30s",
    },
    "tab_picsart": {
        "en": "🎨 RZ Photo & Cutout",
        "km": "🎨 កាត់ផ្ទៃ & កែរូប",
    },
    "tab_print_shop": {
        "en": "🖨️ RZ Print & Prepress",
        "km": "🖨️ រៀបពុម្ព A4/A3 & រោងពុម្ព",
    },
    "tab_downloader": {
        "en": "🚀 RZ 50+ Downloader",
        "km": "🚀 ទាញយកវីដេអូ 50+",
    },
    "profile_low": {
        "en": "🍃 Low-Spec PC",
        "km": "🍃 កុំព្យូទ័រមធ្យម",
    },
    "profile_high": {
        "en": "🚀 High-Spec PC",
        "km": "🚀 កុំព្យូទ័រខ្លាំង",
    },
    "cpu_usage": {
        "en": "CPU: {0}%",
        "km": "CPU: {0}%",
    },
    "ram_usage": {
        "en": "RAM: {0}% ({1:.1f}/{2:.1f} GB)",
        "km": "RAM: {0}% ({1:.1f}/{2:.1f} GB)",
    },
    "engine_onnx_ready": {
        "en": "AI Engine: ONNX Active",
        "km": "ម៉ាស៊ីន AI: ONNX សកម្ម",
    },
    "engine_ffmpeg_ready": {
        "en": "FFmpeg: Available",
        "km": "FFmpeg: ដំណើរការល្អ",
    },
    "engine_ffmpeg_missing": {
        "en": "FFmpeg: Missing (limited conversions)",
        "km": "FFmpeg: មិនទាន់មាន",
    },
    "ready": {
        "en": "Ready",
        "km": "រួចរាល់",
    },

    # === Module 1: ID Photo Studio ===
    "open_image": {
        "en": "Open Portrait Photo",
        "km": "ផ្ទុករូបថតដើម",
    },
    "drag_drop_hint": {
        "en": "Drag & drop portrait image here or click Open",
        "km": "ទម្លាក់រូបថតនៅទីនេះ ឬចុចផ្ទុករូប",
    },
    "mode_adult": {
        "en": "Adult / Work ID",
        "km": "មនុស្សធំ / ការងារ",
    },
    "mode_child": {
        "en": "Child / Student ID",
        "km": "កុមារ / សិស្ស",
    },
    "outfit_original": {
        "en": "Keep Original",
        "km": "រក្សាអាវដើម",
    },
    "outfit_mens_suit": {
        "en": "Men's Suit",
        "km": "អាវធំបុរស",
    },
    "outfit_womens_blazer": {
        "en": "Women's Blazer",
        "km": "អាវធំស្ត្រី",
    },
    "outfit_uniform": {
        "en": "School Uniform",
        "km": "អាវសិស្សសាលា",
    },
    "outfit_upload_custom": {
        "en": "+ Upload Custom Outfit PNG",
        "km": "+ ផ្ទុកអាវ PNG ផ្ទាល់ខ្លួន",
    },
    "retouch_skin_bright": {
        "en": "Natural Bright Skin",
        "km": "កែស្បែកមុខភ្លឺថ្លាធម្មជាតិ",
    },
    "retouch_child_makeup": {
        "en": "Child Mode Soft Makeup",
        "km": "បន្ថែម Make up កុមារ",
    },
    "retouch_rosy_tone": {
        "en": "Rosy / Cute Tone",
        "km": "កម្រិតឃ្យូត / ពណ៌ស៊ីជម្ពូ",
    },
    "retouch_blemish_smooth": {
        "en": "Skin Smooth & Blemish Remove",
        "km": "លុបស្នាម និងធ្វើឱ្យស្បែកម៉ដ្ឋ",
    },
    "bg_color_label": {
        "en": "Background Color:",
        "km": "ប្ដូរផ្ទៃខាងក្រោយ:",
    },
    "color_blue": {
        "en": "Blue",
        "km": "ខៀវ",
    },
    "color_white": {
        "en": "White",
        "km": "ស",
    },
    "color_red": {
        "en": "Red",
        "km": "ក្រហម",
    },
    "color_black": {
        "en": "Black",
        "km": "ខ្មៅ",
    },
    "color_custom": {
        "en": "Custom...",
        "km": "ពណ៌ផ្សេងៗ...",
    },
    "btn_generate_id": {
        "en": "⚡ Generate ID Photo (30s)",
        "km": "⚡ ចាប់ផ្ដើមកែរូបថតកាត (30s)",
    },
    "btn_cancel_render": {
        "en": "Cancel Render",
        "km": "បោះបង់ការកែ",
    },
    "btn_download_edited": {
        "en": "💾 Download Single ID Photo",
        "km": "💾 ទាញយករូបកែរួច",
    },
    "btn_download_before_after": {
        "en": "🖼️ Download Before / After Card",
        "km": "🖼️ ទាញយករូប Before/After",
    },
    "btn_export_a3": {
        "en": "🖨️ Export A3 Print Sheet",
        "km": "🖨️ បោះពុម្ពក្រដាស A3",
    },
    "btn_send_to_editor": {
        "en": "Send to RZ Photo Editor →",
        "km": "បញ្ជូនទៅកាត់តរូបភាព RZ →",
    },
    "label_face_framing": {
        "en": "Alignment & Framing:",
        "km": "កែសម្រួលទីតាំងមុខ:",
    },
    "slider_zoom": {
        "en": "Zoom",
        "km": "ពង្រីក/បង្រួម",
    },
    "slider_x_offset": {
        "en": "Position X",
        "km": "ទីតាំង ឆ្វេង/ស្ដាំ",
    },
    "slider_y_offset": {
        "en": "Position Y",
        "km": "ទីតាំង លើ/ក្រោម",
    },
    "slider_tilt": {
        "en": "Head Tilt",
        "km": "បង្វិលក្បាលត្រង់",
    },
    "id_size_select": {
        "en": "Standard ID Size:",
        "km": "ទំហំរូបថតកាត:",
    },
    "size_3x4": {
        "en": "3x4 cm (Standard ID)",
        "km": "3x4 cm (រូបកាតទូទៅ)",
    },
    "size_4x6": {
        "en": "4x6 cm (Passport)",
        "km": "4x6 cm (លិខិតឆ្លងដែន)",
    },
    "size_2x2": {
        "en": "2x2 inch (US Visa)",
        "km": "2x2 អ៊ីញ (ទិដ្ឋាការ)",
    },
    "a3_grid_select": {
        "en": "A3 Grid Multi-Up:",
        "km": "ប្លង់ក្រដាស A3:",
    },
    "a3_x3": {
        "en": "A3 Sheet (3x4 cm Grid)",
        "km": "ក្រដាស A3 (ក្រឡា 3x4 cm)",
    },
    "a3_x4": {
        "en": "A3 Sheet (4x6 cm Grid)",
        "km": "ក្រដាស A3 (ក្រឡា 4x6 cm)",
    },
    "a3_x5": {
        "en": "A3 Combo Mixed Sheet",
        "km": "ក្រដាស A3 (ចម្រុះគ្រប់ទំហំ)",
    },
    "dpi_label": {
        "en": "Export Resolution:",
        "km": "កម្រិតច្បាស់ DPI:",
    },
    "dpi_300": {
        "en": "300 DPI (High Print)",
        "km": "300 DPI (បោះពុម្ពស្អាត)",
    },
    "dpi_600": {
        "en": "600 DPI (Ultra Pro)",
        "km": "600 DPI (ច្បាស់កម្រិតខ្ពស់)",
    },
    "before_label": {
        "en": "Before (មុន)",
        "km": "មុន (Before)",
    },
    "after_label": {
        "en": "After (ក្រោយ)",
        "km": "ក្រោយ (After)",
    },

    # === Module 2: PicsArt Cutout & Photo Editor ===
    "tool_cutout": {
        "en": "Cutout",
        "km": "កាត់ផ្ទៃ",
    },
    "tool_filters": {
        "en": "Filters",
        "km": "ហ្វីលធ័រ",
    },
    "tool_adjust": {
        "en": "Adjust & Retouch",
        "km": "កែពណ៌ & ស្បែក",
    },
    "tool_text_stickers": {
        "en": "Text & Stickers",
        "km": "អក្សរ & ស្ទីគ័រ",
    },
    "tool_crop": {
        "en": "Crop & Ratio",
        "km": "កាត់ទំហំ",
    },
    "btn_ai_remove_bg": {
        "en": "⚡ AI Auto Remove BG",
        "km": "⚡ កាត់ផ្ទៃក្រោយស្វ័យប្រវត្តិ (AI)",
    },
    "brush_erase": {
        "en": "Erase Brush",
        "km": "ជក់លុបផ្ទៃ",
    },
    "brush_restore": {
        "en": "Restore Brush",
        "km": "ជក់ស្ដារផ្ទៃ",
    },
    "brush_size": {
        "en": "Brush Size",
        "km": "ទំហំជក់",
    },
    "brush_hardness": {
        "en": "Hardness",
        "km": "កម្រិតរឹង/ទន់",
    },
    "bg_replace_title": {
        "en": "Background Replacement:",
        "km": "ជំនួសផ្ទៃខាងក្រោយ:",
    },
    "bg_transparent": {
        "en": "Transparent",
        "km": "ថ្លា (Checkerboard)",
    },
    "bg_solid": {
        "en": "Solid Color",
        "km": "ពណ៌សុទ្ធ",
    },
    "bg_blur": {
        "en": "Blur Original BG",
        "km": "ធ្វើឱ្យផ្ទៃដើមព្រិល",
    },
    "bg_custom_img": {
        "en": "Custom Background Image",
        "km": "រូបភាពផ្ទៃខាងក្រោយថ្មី",
    },
    "filter_original": {
        "en": "Original",
        "km": "ធម្មជាតិ",
    },
    "filter_vibrant": {
        "en": "Vibrant Pop",
        "km": "ពណ៌ស្រស់",
    },
    "filter_golden": {
        "en": "Warm Golden",
        "km": "មាសកក់ក្ដៅ",
    },
    "filter_cinema": {
        "en": "Cool Cinema",
        "km": "ភាពយន្តត្រជាក់",
    },
    "filter_pastel": {
        "en": "Soft Pastel",
        "km": "ផាសថែលស្រទន់",
    },
    "filter_noir": {
        "en": "B&W Noir",
        "km": "សខ្មៅប្រណិត",
    },
    "filter_hdr": {
        "en": "HDR Crisp",
        "km": "HDR ច្បាស់ដិត",
    },
    "filter_vintage": {
        "en": "Vintage Film",
        "km": "ហ្វីលបុរាណ",
    },
    "filter_intensity": {
        "en": "Filter Intensity",
        "km": "កម្រិតឥទ្ធិពលហ្វីលធ័រ",
    },
    "slider_brightness": {
        "en": "Brightness",
        "km": "ពន្លឺ",
    },
    "slider_contrast": {
        "en": "Contrast",
        "km": "កម្រិតពណ៌ដិត",
    },
    "slider_saturation": {
        "en": "Saturation",
        "km": "ភាពឆ្អែតពណ៌",
    },
    "slider_warmth": {
        "en": "Warmth",
        "km": "កម្តៅពណ៌",
    },
    "slider_sharpness": {
        "en": "Sharpness",
        "km": "ភាពមុតច្បាស់",
    },
    "slider_bilateral_smooth": {
        "en": "Facial Bilateral Smooth",
        "km": "កែស្បែកមុខម៉ដ្ឋទន់ (Bilateral)",
    },
    "btn_add_text": {
        "en": "+ Add Text (Khmer Unicode)",
        "km": "+ បន្ថែមអក្សរ (ខ្មែរ/អង់គ្លេស)",
    },
    "btn_add_sticker": {
        "en": "+ Add RZ Sticker",
        "km": "+ បន្ថែមស្ទីគ័រ RZ",
    },
    "text_color": {
        "en": "Text Color",
        "km": "ពណ៌អក្សរ",
    },
    "text_outline": {
        "en": "Outline Color",
        "km": "ពណ៌ស៊ុមអក្សរ",
    },
    "text_size": {
        "en": "Font Size",
        "km": "ទំហំអក្សរ",
    },
    "btn_apply_crop": {
        "en": "Apply Crop",
        "km": "កាត់ទំហំនេះ",
    },
    "btn_reset_crop": {
        "en": "Reset Crop",
        "km": "កំណត់ដើមវិញ",
    },
    "ratio_free": {
        "en": "Freeform",
        "km": "សេរី",
    },
    "ratio_1_1": {
        "en": "1:1 Square (Instagram)",
        "km": "1:1 ការ៉េ (Instagram)",
    },
    "ratio_9_16": {
        "en": "9:16 Story / TikTok",
        "km": "9:16 ស្តូរី / TikTok",
    },
    "ratio_16_9": {
        "en": "16:9 Landscape / YouTube",
        "km": "16:9 ផ្ដេក / YouTube",
    },
    "ratio_3_4": {
        "en": "3:4 Portrait",
        "km": "3:4 បញ្ឈរ",
    },
    "ratio_4_3": {
        "en": "4:3 Classic",
        "km": "4:3 បុរាណ",
    },
    "btn_hold_compare": {
        "en": "Hold to Compare (ដើម)",
        "km": "ចុចមើលរូបដើម (Original)",
    },
    "btn_export_image": {
        "en": "💾 Export Photo (300 DPI)",
        "km": "💾 រក្សាទុករូបភាព (300 DPI)",
    },

    # === Module 3: VeloGrab Video Downloader ===
    "url_placeholder": {
        "en": "Paste Video, Short, Profile or Playlist URL from TikTok, YouTube, FB, IG, Douyin...",
        "km": "ដាក់តំណភ្ជាប់វីដេអូ ឬ Playlist ពី TikTok, YouTube, Facebook, Instagram, Douyin...",
    },
    "btn_scrape": {
        "en": "🔍 Fetch / Scrape",
        "km": "🔍 ទាញយកព័ត៌មាន",
    },
    "btn_view_sites": {
        "en": "🌐 Supported 50+ Sites",
        "km": "🌐 បណ្ដាញសង្គម 50+ ដែលគាំទ្រ",
    },
    "cookie_browser": {
        "en": "Browser Cookies:",
        "km": "ខូឃី Browser:",
    },
    "cookie_none": {
        "en": "None (Anonymous)",
        "km": "គ្មាន (អនាមិក)",
    },
    "filter_type": {
        "en": "Type Filter:",
        "km": "ប្រភេទវីដេអូ:",
    },
    "filter_ratio": {
        "en": "Ratio Filter:",
        "km": "ទំហំសមាមាត្រ:",
    },
    "type_all": {
        "en": "All Media Types",
        "km": "គ្រប់ប្រភេទ",
    },
    "type_shorts": {
        "en": "Shorts / Reels (9:16)",
        "km": "Shorts / Reels (ខ្លី)",
    },
    "type_long": {
        "en": "Full Videos (16:9)",
        "km": "វីដេអូវែង",
    },
    "type_audio": {
        "en": "Audio Only (MP3)",
        "km": "សម្លេងសុទ្ធ (MP3)",
    },
    "ratio_all": {
        "en": "All Ratios",
        "km": "គ្រប់សមាមាត្រ",
    },
    "table_col_thumb": {
        "en": "Thumbnail",
        "km": "រូបតំណាង",
    },
    "table_col_title": {
        "en": "Title",
        "km": "ចំណងជើង",
    },
    "table_col_platform": {
        "en": "Platform",
        "km": "ប្រភព",
    },
    "table_col_ratio": {
        "en": "Ratio",
        "km": "សមាមាត្រ",
    },
    "table_col_duration": {
        "en": "Duration",
        "km": "រយៈពេល",
    },
    "table_col_progress": {
        "en": "Progress",
        "km": "ដំណើរការ",
    },
    "table_col_speed": {
        "en": "Speed",
        "km": "ល្បឿន",
    },
    "table_col_status": {
        "en": "Status",
        "km": "ស្ថានភាព",
    },
    "btn_download_selected": {
        "en": "⬇️ Download Selected",
        "km": "⬇️ ទាញយកដែលបានជ្រើស",
    },
    "btn_download_all": {
        "en": "⬇️ Download All ({0})",
        "km": "⬇️ ទាញយកទាំងអស់ ({0})",
    },
    "btn_pause_all": {
        "en": "⏸️ Pause All",
        "km": "⏸️ ផ្អាកទាំងអស់",
    },
    "btn_cancel_all": {
        "en": "⏹️ Cancel All",
        "km": "⏹️ បោះបង់ទាំងអស់",
    },
    "btn_choose_folder": {
        "en": "📁 Save To...",
        "km": "📁 រក្សាទុកនៅ...",
    },
    "ratio_converter_title": {
        "en": "Aspect Ratio Post-Processing (FFmpeg):",
        "km": "ប្ដូរសមាមាត្រវីដេអូពេលទាញយក (FFmpeg):",
    },
    "ratio_keep_original": {
        "en": "Keep Original Format",
        "km": "រក្សាទ្រង់ទ្រាយដើម",
    },
    "ratio_pad_9_16": {
        "en": "Pad/Crop to 9:16 (Shorts/Reels)",
        "km": "កែទៅជា 9:16 (Shorts/Reels)",
    },
    "ratio_pad_16_9": {
        "en": "Pad/Crop to 16:9 (Landscape)",
        "km": "កែទៅជា 16:9 (ផ្ដេក)",
    },
    "ratio_pad_1_1": {
        "en": "Pad/Crop to 1:1 (Square)",
        "km": "កែទៅជា 1:1 (ការ៉េ)",
    },

    # === Module 3: Print & Prepress Pro (100% Offline) ===
    "subtab_n_up": {
        "en": "📄 Smart N-Up Imposition",
        "km": "📄 រៀបពុម្ពសន្លឹក A4/A3/A3+",
    },
    "subtab_bulk_badges": {
        "en": "🎫 Bulk ID / Certificate",
        "km": "🎫 ព្រីនកាតសិស្ស / ប័ណ្ណសរសើរ",
    },
    "subtab_qr_barcode": {
        "en": "🏷️ QR & Barcode Maker",
        "km": "🏷️ បង្កើត QR / Barcode",
    },
    "subtab_prepress_dpi": {
        "en": "🔍 Prepress DPI & CMYK",
        "km": "🔍 ពិនិត្យគុណភាព & ពណ៌",
    },
    "paper_size": {
        "en": "Paper Size:",
        "km": "ទំហំក្រដាស:",
    },
    "item_size": {
        "en": "Item Preset:",
        "km": "ទំហំកាត/រូប:",
    },
    "gap_spacing": {
        "en": "Spacing Gap (mm):",
        "km": "គម្លាតចន្លោះ (mm):",
    },
    "bleed_margin": {
        "en": "Bleed Margin (mm):",
        "km": "រឹម Bleed (mm):",
    },
    "crop_marks": {
        "en": "Print Crop Marks",
        "km": "គំនូសកាត់ (Crop Marks)",
    },
    "page_border": {
        "en": "Safety Margin Border",
        "km": "បន្ទាត់សុវត្ថិភាព",
    },
    "btn_export_pdf_300": {
        "en": "🖨️ Export Print PDF (300 DPI)",
        "km": "🖨️ នាំចេញ PDF ព្រីន (300 DPI)",
    },
    "btn_export_pdf_600": {
        "en": "🖨️ Export Ultra PDF (600 DPI)",
        "km": "🖨️ នាំចេញ PDF ព្រីន (600 DPI)",
    },
    "btn_load_excel": {
        "en": "📂 Load Excel / CSV",
        "km": "📂 ផ្ទុកឯកសារ Excel/CSV",
    },
    "btn_load_template": {
        "en": "🖼️ Load Card Template",
        "km": "🖼️ ផ្ទុកសន្លឹកកាតគំរូ",
    },
    "btn_batch_generate": {
        "en": "⚡ Batch Generate All",
        "km": "⚡ បង្កើតកាតទាំងអស់",
    },
    "qr_text_placeholder": {
        "en": "Enter URL, Wi-Fi, Phone or KHQR string...",
        "km": "បញ្ចូលតំណភ្ជាប់, លេខទូរស័ព្ទ ឬ KHQR...",
    },
    "barcode_text_placeholder": {
        "en": "Enter Barcode Digits / SKU (e.g. 885123456789)...",
        "km": "បញ្ចូលលេខកូដទំនិញ Barcode / SKU...",
    },
    "btn_generate_qr": {
        "en": "⚡ Create QR Code",
        "km": "⚡ បង្កើត QR Code",
    },
    "btn_generate_barcode": {
        "en": "⚡ Create Barcode",
        "km": "⚡ បង្កើត Barcode",
    },
    "btn_auto_levels_wb": {
        "en": "🎨 Auto Levels & White Balance",
        "km": "🎨 កែពន្លឺ & ពណ៌ស្វ័យប្រវត្តិ",
    },
    "btn_upscale_photo": {
        "en": "🚀 Offline Super-Res Upscale (2x)",
        "km": "🚀 ពង្រីករូបច្បាស់មិនបែក (2x)",
    },
    "btn_export_cmyk_pdf": {
        "en": "📑 Export CMYK Print PDF",
        "km": "📑 នាំចេញ CMYK PDF",
    },
    "btn_send_to_imposition": {
        "en": "🖨️ Send to Print Imposition →",
        "km": "🖨️ បញ្ជូនទៅរៀបពុម្ព A4/A3 →",
    },

    # === PicsArt-style FX / Fit / Shapes ===
    "tool_fx": {"en": "FX", "km": "ឥទ្ធិពល"},
    "tool_fit": {"en": "Fit", "km": "សមរូប"},
    "tool_shapes": {"en": "Shapes", "km": "រាង"},
    "fx_intensity": {"en": "FX Strength", "km": "កម្រិតឥទ្ធិពល"},
    "btn_bake_fx": {"en": "📌 Apply FX & Stack Another", "km": "📌 អនុវត្ត FX ហើយបន្ថែមទៀត"},
    "fx_baked_msg": {"en": "FX applied! Pick another FX to stack.", "km": "បានអនុវត្ត FX! ជ្រើស FX ផ្សេងទៀតដើម្បីបន្ថែម។"},
    "fit_mode_blur": {"en": "Blurred Photo Fill", "km": "ផ្ទៃក្រោយព្រាល"},
    "fit_mode_solid": {"en": "Solid Color Fill", "km": "ពណ៌តែមួយ"},
    "fit_mode_gradient": {"en": "Gradient Fill", "km": "ពណ៌ជម្រាល"},
    "fit_padding": {"en": "Border Padding", "km": "គម្លាតគែម"},
    "btn_apply_fit": {"en": "🔲 Apply Square Fit", "km": "🔲 ដាក់រូបឱ្យសម"},
    "btn_fill_color": {"en": "🎨 Fill Color", "km": "🎨 ពណ៌ខាងក្នុង"},
    "btn_outline_color": {"en": "🖊️ Outline Color", "km": "🖊️ ពណ៌គែម"},
    "shapes_hint": {
        "en": "Click a shape to add it, then drag it on the canvas. Add text on top from the Text tool.",
        "km": "ចុចលើរាងដើម្បីបន្ថែម រួចអូសវានៅលើផ្ទាំង។ បន្ថែមអក្សរពីឧបករណ៍អក្សរ។",
    },

    # === Auto-Updater & Hardware Profiles ===
    "btn_check_update": {
        "en": "🔄 Updates",
        "km": "🔄 កំណែថ្មី",
    },
    "update_dialog_title": {
        "en": "Software Update — RZ Creative & Media Studio",
        "km": "ការអាប់ដេតកម្មវិធី — វេឡូ & អ៊ែរហ្សិត ស្ទូឌីយោ",
    },
    "checking_for_updates": {
        "en": "Checking GitHub for latest updates...",
        "km": "កំពុងពិនិត្យមើលកំណែថ្មីពី GitHub...",
    },
    "latest_version_installed": {
        "en": "You are using the latest version (v{0}). RZ Studio is up to date!",
        "km": "អ្នកកំពុងប្រើប្រាស់កំណែចុងក្រោយបង្អស់ (v{0})។ RZ Studio ទាន់សម័យហើយ!",
    },
    "update_available_title": {
        "en": "🚀 New Update Available: v{0} (Current: v{1})",
        "km": "🚀 មានកំណែថ្មី៖ v{0} (កំណែបច្ចុប្បន្ន៖ v{1})",
    },
    "btn_download_update": {
        "en": "⬇️ Download Update from GitHub",
        "km": "⬇️ ទាញយកកំណែថ្មីពី GitHub",
    },
    "btn_close": {
        "en": "Close",
        "km": "បិទ",
    },
    "update_changelog_header": {
        "en": "What's New in this Version:",
        "km": "ចំណុចថ្មីៗនៅក្នុងកំណែនេះ៖",
    },
    "update_offline_msg": {
        "en": "Unable to check for updates offline. Please check your internet connection.",
        "km": "មិនអាចពិនិត្យកំណែថ្មីពេលគ្មានអ៊ីនធឺណិត។ សូមពិនិត្យការតភ្ជាប់បណ្តាញ។",
    },
    "auto_low_spec_applied": {
        "en": "Optimized for your PC: {0} Cores & {1:.1f} GB RAM. Low-Spec Profile active for maximum speed.",
        "km": "បានកំណត់សមស្របសម្រាប់កុំព្យូទ័រ៖ CPU {0} Cores & RAM {1:.1f} GB។ កំពុងដំណើរការ Low-Spec Profile ដើម្បីល្បឿនលឿនបំផុត។",
    },
}


class TranslationManager(QObject):
    """Singleton manager for reactive bilingual localization."""
    language_changed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._current_lang: str = LANG_EN

    @property
    def current_language(self) -> str:
        return self._current_lang

    def set_language(self, lang: str):
        if lang in (LANG_EN, LANG_KM) and lang != self._current_lang:
            self._current_lang = lang
            self.language_changed.emit(lang)

    def t(self, key: str, *args) -> str:
        """Translate a key with optional formatting arguments."""
        entry = TRANSLATIONS.get(key)
        if not entry:
            return key
        text = entry.get(self._current_lang, entry.get(LANG_EN, key))
        if args:
            try:
                return text.format(*args)
            except Exception:
                return text
        return text


# Global translator singleton
i18n = TranslationManager()


def tr(key: str, *args) -> str:
    """Convenience functional access to current translation."""
    return i18n.t(key, *args)
