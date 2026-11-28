"""
Presets, Constants, and Bilingual Localization for RZ Studio.
Tailored for professional photo studios and print shops in Cambodia.
Features standard 4R 8-Photo Card layouts, passport/ID sizing, and rich operator controls.
"""

from typing import Dict, Any, Tuple

# Supported Languages
LANG_KM = "km"
LANG_EN = "en"

# Bilingual Dictionary
STRINGS: Dict[str, Dict[str, str]] = {
    # App Header & Branding
    "app_title": {
        "km": "RZ Studio — កម្មវិធីកាត់តរូបថតកាត & បោះពុម្ពសន្លឹក 8 រូប",
        "en": "RZ Studio — Pro ID Photo & 8-Photo Card Print Utility",
    },
    "app_tagline": {
        "km": "ឧបករណ៍កាត់តរូបថតកាតកម្រិតអាជីពសម្រាប់ស្ទូឌីយោ និងអ្នក Printer កម្ពុជា",
        "en": "Pro ID Photo & Card Print Utility for Cambodian Photo Studios & Printers",
    },
    
    # Top Toolbar
    "open_photo": {
        "km": "បើករូបថត (Ctrl+O)",
        "en": "Open Photo (Ctrl+O)",
    },
    "undo": {
        "km": "ត្រឡប់ក្រោយ (Ctrl+Z)",
        "en": "Undo (Ctrl+Z)",
    },
    "redo": {
        "km": "ធ្វើវិញ (Ctrl+Y)",
        "en": "Redo (Ctrl+Y)",
    },
    "view_split": {
        "km": "ប្រៀបធៀប Before/After",
        "en": "Split Before/After",
    },
    "view_single": {
        "km": "មើលរូបទោល",
        "en": "Single View",
    },
    "view_card8": {
        "km": "មើលសន្លឹក 8 រូប (4R)",
        "en": "8-Photo Card Preview",
    },
    "view_sheet": {
        "km": "មើលសន្លឹក A3/A4",
        "en": "A3/A4 Sheet Preview",
    },
    "lang_toggle": {
        "km": "English / ខ្មែរ",
        "en": "ខ្មែរ / English",
    },
    "guide_overlay": {
        "km": "បន្ទាត់តម្រឹមមុខ (Space)",
        "en": "Face Guide Frame (Space)",
    },
    "help_support": {
        "km": "ជំនួយ / ព័ត៌មាន",
        "en": "Help & Support",
    },
    
    # Center Canvas
    "drop_title": {
        "km": "ទម្លាក់រូបថតនៅទីនេះ (Drag & Drop) ឬចុច 'បើករូបថត'",
        "en": "Drag & Drop Studio Portrait Here or Click 'Open Photo'",
    },
    "drop_subtitle": {
        "km": "គាំទ្រ JPG, PNG, WEBP • តម្រឹមស្វ័យប្រវត្តិ • កែតម្រូវបានភ្លាមៗ",
        "en": "Supports JPG, PNG, WEBP • Auto face alignment • Instant editing",
    },
    "label_before": {
        "km": "មុនកែ (Original)",
        "en": "Original (Before)",
    },
    "label_after": {
        "km": "កែរួច (Edited)",
        "en": "Edited (After)",
    },
    "zoom_fit": {
        "km": "សមរម្យ (Fit)",
        "en": "Fit",
    },
    
    # Inspector Tabs
    "tab_face_retouch": {
        "km": "១. តម្រឹម & កែរូប",
        "en": "1. Align & Retouch",
    },
    "tab_bg_outfit": {
        "km": "២. ផ្ទៃ & អាវ",
        "en": "2. Background & Outfit",
    },
    "tab_print_sheets": {
        "km": "៣. បោះពុម្ពសន្លឹក",
        "en": "3. Print & Sheets",
    },

    # Fast Presets
    "preset_student": {
        "km": "🎓 សិស្ស 3x4 (ខៀវ)",
        "en": "🎓 Student 3x4 (Blue)",
    },
    "preset_passport": {
        "km": "🛂 Passport 4x6 (ស)",
        "en": "🛂 Passport 4x6 (White)",
    },
    "preset_work": {
        "km": "💼 ការងារ 4x6 (ខៀវ)",
        "en": "💼 Work ID 4x6 (Blue)",
    },
    
    # Section 1: Face Alignment & Crop
    "sec_face_align": {
        "km": "តម្រឹម និងកែសម្រួលទីតាំងមុខ",
        "en": "Face Alignment & Positioning",
    },
    "auto_detect_btn": {
        "km": "✨ ស្វែងរក & តម្រឹមមុខស្វ័យប្រវត្តិ",
        "en": "✨ Auto-Detect & Center Face",
    },
    "rotate_left": {
        "km": "↺ បង្វិលឆ្វេង",
        "en": "↺ Rotate Left",
    },
    "rotate_right": {
        "km": "↻ បង្វិលស្តាំ",
        "en": "↻ Rotate Right",
    },
    "slider_zoom": {
        "km": "ពង្រីក/បង្រួម (Zoom):",
        "en": "Zoom Level:",
    },
    "slider_offset_x": {
        "km": "រំកិលឆ្វេង/ស្តាំ (X):",
        "en": "Horizontal Offset (X):",
    },
    "slider_offset_y": {
        "km": "រំកិលលើ/ក្រោម (Y):",
        "en": "Vertical Offset (Y):",
    },
    "slider_tilt": {
        "km": "បង្វិលតម្រង់ក្បាល (Tilt):",
        "en": "Head Tilt Angle:",
    },
    "reset_align": {
        "km": "កំណត់ដើមវិញ (Reset)",
        "en": "Reset Alignment",
    },

    # Section 1.2: Face & Hair Enhancement
    "sec_face_enhancement": {
        "km": "ការកែលម្អផ្ទៃមុខ & សក់ (Face & Hair Enhance)",
        "en": "Face & Hair Enhancement",
    },
    "btn_auto_enhance": {
        "km": "⚡ កែលម្អស្វ័យប្រវត្តិ (1-Click Auto Enhance)",
        "en": "⚡ 1-Click Auto Enhance",
    },
    "slider_skin_smooth": {
        "km": "ស្បែកម៉ត់រលោង (Skin Smoothing):",
        "en": "Skin Smoothing:",
    },
    "slider_blemish_removal": {
        "km": "បំបាត់មុន & ស្នាមអុជខ្មៅ (Acne/Blemish Removal):",
        "en": "Acne & Blemish Removal:",
    },
    "slider_hair_refine": {
        "km": "កែសម្រួលសក់ & កាត់សរសៃរញ៉េរញ៉ៃ (Hair Refinement):",
        "en": "Hair Refinement & Anti-Frizz:",
    },
    "slider_skin_brighten": {
        "km": "ពន្លឺស្បែកធម្មជាតិ (Skin Brighten):",
        "en": "Skin Brighten & Tone:",
    },
    "slider_eye_clarity": {
        "km": "បង្កើនពន្លឺភ្នែក (Eye Clarity):",
        "en": "Eye Clarity & Sparkle:",
    },

    # Section 1.3: Image Quality Adjustments (Printer Color Correction)
    "sec_color_adjust": {
        "km": "កែសម្រួលពន្លឺ & ពណ៌សម្រាប់ Printer",
        "en": "Printer Color & Quality Adjustments",
    },
    "slider_brightness": {
        "km": "ពន្លឺ (Brightness):",
        "en": "Brightness:",
    },
    "slider_contrast": {
        "km": "កម្រិតច្បាស់ (Contrast):",
        "en": "Contrast:",
    },
    "slider_sharpness": {
        "km": "ភាពមុតស្រួច (Sharpness):",
        "en": "Sharpness:",
    },
    "skin_brighten": {
        "km": "កែស្បែកម៉ត់រលោងធម្មជាតិ:",
        "en": "Skin Smoothing & Tone:",
    },
    "child_makeup": {
        "km": "បន្ថែម Make up សុភាព (កុមារ):",
        "en": "Soft Makeup (Child):",
    },
    "child_rosy": {
        "km": "កម្រិតឃ្យូត / ស៊ីជម្ពូ:",
        "en": "Rosy/Cute Tone Boost:",
    },

    # Section 2: Background & Outfit
    "sec_background": {
        "km": "ប្ដូរផ្ទៃខាងក្រោយ (Instant Background Swap)",
        "en": "Studio Background Color",
    },
    "bg_blue": {
        "km": "ខៀវស្តង់ដារ (Blue)",
        "en": "Studio Blue",
    },
    "bg_sky": {
        "km": "ខៀវស្រាល (Sky Blue)",
        "en": "Light Sky Blue",
    },
    "bg_white": {
        "km": "សស្អាត (White)",
        "en": "Pure White",
    },
    "bg_red": {
        "km": "ក្រហមឯកសារ (Red)",
        "en": "Document Red",
    },
    "bg_grey": {
        "km": "ប្រផេះ (Grey)",
        "en": "Studio Grey",
    },
    "bg_transparent": {
        "km": "គ្មានផ្ទៃ (Transparent)",
        "en": "Transparent PNG",
    },
    "bg_custom": {
        "km": "ជ្រើសពណ៌ផ្សេង...",
        "en": "Custom Color...",
    },
    "btn_generate": {
        "km": "⚡ ចាប់ផ្ដើមកែស្វ័យប្រវត្តិ (Auto Enhance)",
        "en": "⚡ Auto Enhance ID Photo",
    },
    "btn_cancel": {
        "km": "បោះបង់ (Cancel)",
        "en": "Cancel Processing",
    },
    "processing_time": {
        "km": "កំពុងដំណើរការកាត់ និងកែរូបភាព...",
        "en": "Processing portrait segmentation...",
    },

    "sec_subject_outfit": {
        "km": "ជ្រើសអាវ និងកែរូបមនុស្សធំ ឬកុមារ",
        "en": "Subject Mode & Outfit Swapper",
    },
    "mode_adult": {
        "km": "មនុស្សធំ / ការងារ (Adult)",
        "en": "Adult / Work ID",
    },
    "mode_child": {
        "km": "កុមារ / សិស្ស (Child / Student)",
        "en": "Child / Student ID",
    },
    "outfit_original": {
        "km": "រក្សាអាវដើម",
        "en": "Keep Original",
    },
    "outfit_mens_suit": {
        "km": "អាវធំបុរស (Men's Suit)",
        "en": "Men's Suit/Shirt",
    },
    "outfit_womens_blazer": {
        "km": "អាវធំស្ត្រី (Women's Blazer)",
        "en": "Women's Blazer/Blouse",
    },
    "outfit_school_uniform": {
        "km": "អាវសិស្សសាលា (Uniform)",
        "en": "School Uniform",
    },
    "outfit_custom_upload": {
        "km": "+ បន្ថែមអាវផ្ទាល់ខ្លួន (PNG)",
        "en": "+ Upload Custom Outfit (PNG)",
    },

    # Section 3: Print & Photo Card Settings
    "sec_print": {
        "km": "ទំហំរូប និងការរៀបចំសន្លឹកបោះពុម្ព",
        "en": "Print Sizing & Layout Setup",
    },
    "size_card_8_3x4": {
        "km": "🖨️ សន្លឹក 8 រូប (4R: 2 ជួរ x 4 កាត - ទំហំ 3x4 ស.ម)",
        "en": "🖨️ 8-Photo Card (4R: 2 Rows x 4 Cols - 3x4 cm)",
    },
    "size_card_4_4x6": {
        "km": "🖨️ សន្លឹក 4 រូប (4R: 2 ជួរ x 2 កាត - ទំហំ 4x6 ស.ម)",
        "en": "🖨️ 4-Photo Card (4R: 2 Rows x 2 Cols - 4x6 cm)",
    },
    "size_card_id_4r": {
        "km": "🖨️ សន្លឹក 6 រូប អត្តសញ្ញាណប័ណ្ណ (4R: 2 ជួរ x 3 កាត - 3.5x4.5 ស.ម)",
        "en": "🖨️ 6-Photo Card (4R: 2 Rows x 3 Cols - 3.5x4.5 cm)",
    },
    "size_card_visa_4r": {
        "km": "🖨️ សន្លឹក 2 រូប Visa 2x2 (4R: 2 កាត - 5x5 ស.ម)",
        "en": "🖨️ 2-Photo Card (4R: 2 Cols - 2x2 in / 5x5 cm)",
    },
    "size_3x4": {
        "km": "ទំហំរូបទោល 3x4 ស.ម (ស្តង់ដារកម្ពុជា)",
        "en": "Single 3x4 cm Photo",
    },
    "size_4x6": {
        "km": "ទំហំរូបទោល 4x6 ស.ម (ស្តង់ដារលិខិតឆ្លងដែន)",
        "en": "Single 4x6 cm Photo (Passport)",
    },
    "size_single": {
        "km": "ទំហំ 3.5x4.5 ស.ម (អត្តសញ្ញាណប័ណ្ណខ្មែរ / Visa)",
        "en": "Single 3.5x4.5 cm (National ID / Visa)",
    },
    "size_visa_2x2": {
        "km": "ទំហំរូបទោល 2x2 អ៊ីញ / 5x5 ស.ម (US Visa / e-Visa)",
        "en": "Single 2x2 in / 5x5 cm (US / e-Visa)",
    },
    "size_badge_cr80": {
        "km": "កាតបុគ្គលិក / Work Badge CR80 (85.6 x 54 ម.ម)",
        "en": "Staff Badge CR80 (85.6 x 54 mm)",
    },
    "size_business_card": {
        "km": "នាមប័ណ្ណស្តង់ដារ / Business Card (90 x 54 ម.ម)",
        "en": "Standard Business Card (90 x 54 mm)",
    },
    "size_a4_grid": {
        "km": "សន្លឹក A4 Multi-Up (16 រូប)",
        "en": "A4 Multi-Up Sheet (16 Photos)",
    },
    "size_a3_x3": {
        "km": "ក្រដាស A3: ជួរ x3 (A3 Multi-Up Sheet)",
        "en": "A3 Multi-Up Sheet: x3 Grid",
    },
    "size_a3_x4": {
        "km": "ក្រដាស A3: ជួរ x4 (A3 Multi-Up Sheet)",
        "en": "A3 Multi-Up Sheet: x4 Grid",
    },
    "size_a3_x5": {
        "km": "ក្រដាស A3: ជួរ x5 (A3 Multi-Up Sheet)",
        "en": "A3 Multi-Up Sheet: x5 Grid",
    },

    "opt_cut_lines": {
        "km": "បង្ហាញបន្ទាត់កាត់ (Guillotine Cut Marks)",
        "en": "Show Cutting Guides / Crop Marks",
    },
    "opt_white_border": {
        "km": "បន្ថែមគែមសជុំវិញរូប (White Margin 1mm)",
        "en": "Add 1mm White Margin Around Photos",
    },
    "opt_studio_lighting": {
        "km": "ពន្លឺផ្ទៃខាងក្រោយបែបស្ទូឌីយោ (Studio Backdrop Lighting)",
        "en": "Studio Backdrop Radial Lighting",
    },

    "dpi_standard": {
        "km": "គុណភាពស្តង់ដារ (300 DPI)",
        "en": "Standard Quality (300 DPI)",
    },
    "dpi_high": {
        "km": "គុណភាពខ្ពស់ច្បាស់ខ្លាំង (600 DPI Ultra Sharp)",
        "en": "High-Res / Ultra Sharp (600 DPI)",
    },

    # Action Buttons (Sticky Footer & Quick Actions)
    "btn_print_direct": {
        "km": "🖨️ បោះពុម្ពផ្ទាល់ (Ctrl+P)",
        "en": "🖨️ Print Direct (Ctrl+P)",
    },
    "btn_copy_clipboard": {
        "km": "📋 ចម្លងរូប (Ctrl+C)",
        "en": "📋 Copy Photo (Ctrl+C)",
    },
    "btn_export_card8": {
        "km": "🖨️ រក្សាទុកសន្លឹក 8 រូប (4R)",
        "en": "🖨️ Save 8-Photo Card (4R)",
    },
    "btn_export_edited": {
        "km": "💾 រក្សាទុករូបកែរួច (Save Photo)",
        "en": "💾 Save Edited Photo",
    },
    "btn_export_comparison": {
        "km": "🖼️ រក្សាទុក Before/After",
        "en": "🖼️ Save Before/After Card",
    },
    "btn_export_a3": {
        "km": "📄 រក្សាទុកសន្លឹក A3/A4",
        "en": "📄 Save A3/A4 Print Sheet",
    },

    # Status Bar Messages
    "status_ready": {
        "km": "រួចរាល់សម្រាប់ការងារ • សូមផ្ទុក ឬអូសទម្លាក់រូបថតដើម្បីចាប់ផ្ដើម",
        "en": "Ready • Please load or drag-and-drop a portrait photo to begin",
    },
    "status_loaded": {
        "km": "បានផ្ទុករូបភាព: {name} ({w}x{h} px)",
        "en": "Loaded photo: {name} ({w}x{h} px)",
    },
    "status_processing": {
        "km": "កំពុងដំណើរការកែតម្រូវរូបភាព... [{pct}%]",
        "en": "Processing ID portrait image... [{pct}%]",
    },
    "status_completed": {
        "km": "កែសម្រួលរូបភាពរួចរាល់ដោយជោគជ័យ!",
        "en": "Image processed successfully!",
    },
    "status_cancelled": {
        "km": "បានបញ្ឈប់ដំណើរការ",
        "en": "Processing cancelled by user",
    },
    "status_copied": {
        "km": "បានចម្លងរូបភាពទៅក្នុង Clipboard រួចរាល់! (Paste Ctrl+V)",
        "en": "Photo copied to clipboard successfully! (Paste with Ctrl+V)",
    },
    "status_exported": {
        "km": "បានរក្សាទុកឯកសារ: {path}",
        "en": "Saved file successfully to: {path}",
    },

    # Dialogs & Prompts
    "dlg_help_title": {
        "km": "អំពី RZ Studio និងជំនួយបច្ចេកទេស",
        "en": "About RZ Studio & Technical Support",
    },
    "dlg_help_content": {
        "km": """<b>RZ Studio — កម្មវិធីកាត់តរូបថតកាត & បោះពុម្ពសន្លឹក 8 រូប</b><br>
ជំនាន់ 2.0.0 (Pro Studio Edition)<br><br>
<b>មុខងារសំខាន់ៗសម្រាប់អ្នក Printer៖</b><br>
• <b>Auto Print to 8 Image Card:</b> រៀបចំសន្លឹក 8 រូប (2 ជួរ x 4 កាត) លើក្រដាសរូបថត 4R (10x15 ស.ម) ស្វ័យប្រវត្តិជាមួយបន្ទាត់កាត់!<br>
• <b>Drag & Drop:</b> អូសទម្លាក់រូបថតកែភ្លាមៗ ឬអូសកែទីតាំងលើ Canvas ដោយផ្ទាល់<br>
• <b>ដូរផ្ទៃខាងក្រោយរហ័ស:</b> ខៀវ, ខៀវស្រាល, ស, ក្រហម, ប្រផេះ និងគ្មានផ្ទៃ (Transparent)<br>
• <b>កែពន្លឺ ពណ៌ & ភាពច្បាស់:</b> សម្រាប់ម៉ាស៊ីនព្រីនរូបថតច្បាស់ស្អាត 300/600 DPI<br>
• <b>បោះពុម្ពផ្ទាល់:</b> ចុច Ctrl+P បោះពុម្ពចេញទៅម៉ាស៊ីនព្រីនភ្លាមៗ<br>
• <b>ចម្លងរូប:</b> ចុច Ctrl+C ចម្លងចូល Photoshop / CorelDRAW / Word<br><br>
<b>ផ្លូវកាត់ក្តារចុច (Shortcuts):</b><br>
• <code>Ctrl + O</code> : បើករូបថត<br>
• <code>Ctrl + P</code> : បោះពុម្ពផ្ទាល់ (Direct Print)<br>
• <code>Ctrl + C</code> : ចម្លងរូប (Copy to Clipboard)<br>
• <code>Ctrl + S</code> : រក្សាទុករូបកែរួច<br>
• <code>Space</code> : បិទ/បើកបន្ទាត់តម្រឹមមុខ<br>
• <code>Ctrl + Z / Ctrl + Y</code> : ត្រឡប់ក្រោយ / ធ្វើវិញ""",
        "en": """<b>RZ Studio — Pro ID Photo & 8-Photo Card Print Utility</b><br>
Version 2.0.0 (Pro Studio Edition)<br><br>
<b>Key Features for Studio Operators & Printers:</b><br>
• <b>Auto 8-Photo Card Print:</b> Auto-tile 8 photos (2 rows x 4 columns) onto standard 4R (4x6 in) photo cards with clean cutting guides!<br>
• <b>Drag & Drop:</b> Instant drop to load and edit, plus direct canvas dragging for face positioning<br>
• <b>Instant Background Replacement:</b> Studio Blue, Sky Blue, White, Red, Grey, Transparent PNG<br>
• <b>Printer Color Adjustments:</b> Brightness, Contrast, and Sharpness enhancement for thermal/inkjet photo printers<br>
• <b>Direct Printing:</b> Press Ctrl+P to print straight to your printer<br>
• <b>Copy to Clipboard:</b> Press Ctrl+C to paste directly into Photoshop / Word<br><br>
<b>Keyboard Shortcuts:</b><br>
• <code>Ctrl + O</code> : Open Photo<br>
• <code>Ctrl + P</code> : Direct Print Dialog<br>
• <code>Ctrl + C</code> : Copy to Clipboard<br>
• <code>Ctrl + S</code> : Save Edited Photo<br>
• <code>Space</code> : Toggle Alignment Guide Overlay<br>
• <code>Ctrl + Z / Ctrl + Y</code> : Undo / Redo""",
    },
}

def tr(key: str, lang: str = LANG_KM, **kwargs) -> str:
    """Retrieve localized string with optional formatting."""
    entry = STRINGS.get(key, {})
    template = entry.get(lang, entry.get(LANG_EN, key))
    if kwargs:
        try:
            return template.format(**kwargs)
        except Exception:
            return template
    return template


# Studio ID Photo Dimensions in Millimeters (mm)
ID_SIZES_MM: Dict[str, Tuple[float, float]] = {
    "3x4": (30.0, 40.0),            # Cambodian standard 3x4 cm
    "4x6": (40.0, 60.0),            # Cambodian standard 4x6 cm / Passport
    "single_cut": (35.0, 45.0),     # 35x45mm international / visa
    "national_id": (35.0, 45.0),    # Cambodian National ID / Driving License
    "visa_2x2": (50.8, 50.8),       # 2x2 in (50.8 x 50.8 mm) US Visa
    "badge_cr80": (85.6, 53.98),    # CR80 standard credit-card sized badge
    "business_card": (90.0, 54.0),  # Standard Business Card
    "card_8_3x4": (30.0, 40.0),     # 8-Photo 4R card (30x40mm)
    "card_4_4x6": (40.0, 60.0),     # 4-Photo 4R card (40x60mm)
    "card_id_4r": (35.0, 45.0),     # 6-Photo 4R card (35x45mm)
    "card_visa_4r": (50.8, 50.8),   # 2-Photo 4R card (50.8x50.8mm)
}

# Standard Paper Dimensions in Millimeters (mm)
# Standard 4R Photo Paper: 4 x 6 inches = 101.6mm x 152.4mm
PHOTO_4R_WIDTH_MM = 152.4   # Landscape width
PHOTO_4R_HEIGHT_MM = 101.6  # Landscape height

# A4 Dimensions: 210mm x 297mm
A4_WIDTH_MM = 210.0
A4_HEIGHT_MM = 297.0

# A3 Dimensions: 297mm x 420mm
A3_WIDTH_MM = 297.0
A3_HEIGHT_MM = 420.0

# Print DPI Configurations
DPI_STANDARD = 300
DPI_HIGH = 600

def mm_to_pixels(mm: float, dpi: int = DPI_STANDARD) -> int:
    """Convert millimeters to pixel dimensions based on DPI."""
    return int(round((mm / 25.4) * dpi))

# Studio Background Swatches
STUDIO_BG_COLORS = {
    "blue": {
        "name_km": "ខៀវស្តង់ដារ (Blue)",
        "name_en": "Studio Blue",
        "hex": "#1A56DB",
        "rgb": (26, 86, 219),
    },
    "sky_blue": {
        "name_km": "ខៀវស្រាល (Sky Blue)",
        "name_en": "Light Sky Blue",
        "hex": "#3B82F6",
        "rgb": (59, 130, 246),
    },
    "white": {
        "name_km": "សស្អាត (White)",
        "name_en": "Pure White",
        "hex": "#FFFFFF",
        "rgb": (255, 255, 255),
    },
    "red": {
        "name_km": "ក្រហមឯកសារ (Red)",
        "name_en": "Document Red",
        "hex": "#DC2626",
        "rgb": (220, 38, 38),
    },
    "grey": {
        "name_km": "ប្រផេះ (Grey)",
        "name_en": "Studio Grey",
        "hex": "#9CA3AF",
        "rgb": (156, 163, 175),
    },
}

# Outfit Preset Definitions
OUTFIT_PRESETS = [
    {
        "id": "original",
        "key": "outfit_original",
        "file": None,
    },
    {
        "id": "mens_suit",
        "key": "outfit_mens_suit",
        "file": "mens_suit.png",
    },
    {
        "id": "womens_blazer",
        "key": "outfit_womens_blazer",
        "file": "womens_blazer.png",
    },
    {
        "id": "school_uniform",
        "key": "outfit_school_uniform",
        "file": "school_uniform.png",
    },
]
