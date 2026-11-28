"""
Auto-generate fallback sample outfits, stickers, and branding assets on first launch.
Ensures the entire suite runs out-of-the-box without missing file errors.
"""

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def get_assets_root() -> Path:
    """Return the absolute path to the rz_creative_suite assets directory."""
    assets_dir = Path(__file__).resolve().parent.parent / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    return assets_dir


def ensure_all_assets():
    """Generate all fallback outfits, stickers, and icons if not present."""
    root = get_assets_root()
    outfits_dir = root / "outfits"
    stickers_dir = root / "stickers"
    branding_dir = root / "branding"
    templates_dir = root / "templates"
    models_dir = root / "models"

    outfits_dir.mkdir(parents=True, exist_ok=True)
    stickers_dir.mkdir(parents=True, exist_ok=True)
    branding_dir.mkdir(parents=True, exist_ok=True)
    templates_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)

    # 1. Fallback Outfits
    _create_suit_outfit(outfits_dir / "mens_suit.png", (20, 35, 60))
    _create_suit_outfit(outfits_dir / "womens_blazer.png", (45, 25, 45))
    _create_uniform_outfit(outfits_dir / "school_uniform.png")

    # 2. Fallback Stickers
    _create_badge_sticker(stickers_dir / "rz_pro_badge.png", "RZ PRO", "#8B5CF6")
    _create_badge_sticker(stickers_dir / "verified_badge.png", "VERIFIED", "#06B6D4")
    _create_star_sticker(stickers_dir / "gold_star.png")

    # 3. Branding Icon
    _create_logo_icon(branding_dir / "rz_logo.png")

    # 4. Print & Badge Templates
    _create_badge_template(templates_dir / "badge_template.png")
    _create_sample_csv(templates_dir / "sample_students.csv")


def _create_suit_outfit(path: Path, color: tuple):
    if path.exists():
        return
    img = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Torso suit body
    draw.polygon([
        (50, 600), (550, 600), (520, 260), (370, 240),
        (300, 380), (230, 240), (80, 260)
    ], fill=color + (255,))

    # White dress shirt in the V-neck opening
    draw.polygon([
        (230, 240), (370, 240), (300, 410)
    ], fill=(245, 248, 252, 255))

    # Dark silk tie
    draw.polygon([
        (290, 250), (310, 250), (320, 330), (300, 520), (280, 330)
    ], fill=(180, 20, 30, 255))

    # Lapel collar flaps
    draw.polygon([
        (230, 240), (200, 360), (260, 370), (300, 380)
    ], fill=(color[0] + 15, color[1] + 15, color[2] + 20, 255))
    draw.polygon([
        (370, 240), (400, 360), (340, 370), (300, 380)
    ], fill=(color[0] + 15, color[1] + 15, color[2] + 20, 255))

    img.save(str(path), "PNG")


def _create_uniform_outfit(path: Path):
    if path.exists():
        return
    img = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # White school shirt body
    draw.polygon([
        (60, 600), (540, 600), (510, 260), (380, 240),
        (300, 340), (220, 240), (90, 260)
    ], fill=(245, 248, 252, 255))

    # Navy blue collar flaps
    draw.polygon([(220, 240), (180, 310), (270, 320)], fill=(25, 45, 85, 255))
    draw.polygon([(380, 240), (420, 310), (330, 320)], fill=(25, 45, 85, 255))

    # Center blue student ribbon
    draw.polygon([(290, 320), (310, 320), (325, 420), (300, 440), (275, 420)], fill=(30, 60, 140, 255))

    img.save(str(path), "PNG")


def _create_badge_sticker(path: Path, text: str, hex_color: str):
    if path.exists():
        return
    img = Image.new("RGBA", (300, 100), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Pill background
    r, g, b = tuple(int(hex_color.lstrip("#")[i:i+2], 16) for i in (0, 2, 4))
    draw.rounded_rectangle([10, 10, 290, 90], radius=24, fill=(r, g, b, 240), outline=(255, 255, 255, 200), width=3)
    draw.text((150, 50), text, fill=(255, 255, 255, 255), anchor="mm")
    img.save(str(path), "PNG")


def _create_star_sticker(path: Path):
    if path.exists():
        return
    img = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Simple golden star polygon
    points = [
        (100, 15), (124, 72), (185, 75), (137, 114),
        (154, 172), (100, 138), (46, 172), (63, 114),
        (15, 75), (76, 72)
    ]
    draw.polygon(points, fill=(245, 180, 0, 255), outline=(255, 220, 80, 255))
    img.save(str(path), "PNG")


def _create_logo_icon(path: Path):
    if path.exists():
        return
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Gradient background circle
    draw.ellipse([10, 10, 246, 246], fill=(15, 23, 42, 255), outline=(56, 189, 248, 255), width=6)
    draw.text((128, 128), "RZ", fill=(56, 189, 248, 255), anchor="mm")
    img.save(str(path), "PNG")


def _create_badge_template(path: Path):
    if path.exists():
        return
    # Standard CR80 badge template (600 x 950 px portrait)
    img = Image.new("RGB", (600, 950), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Top dark blue header band
    draw.rectangle([0, 0, 600, 140], fill=(20, 35, 65))
    draw.text((300, 70), "STUDENT / STAFF ID CARD", fill=(255, 255, 255), anchor="mm")

    # Photo box placeholder outline
    draw.rectangle([180, 180, 420, 500], outline=(56, 189, 248), width=3)
    draw.text((300, 340), "[ PHOTO ]", fill=(140, 150, 170), anchor="mm")

    # Bottom footer accent band
    draw.rectangle([0, 890, 600, 950], fill=(20, 35, 65))
    draw.rectangle([0, 880, 600, 890], fill=(56, 189, 248))
    img.save(str(path), "PNG")


def _create_sample_csv(path: Path):
    if path.exists():
        return
    import csv
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Name", "ID_Code", "Role", "Photo"])
        writer.writerow(["សុខ ចិន្តា", "STU-001", "Grade 12A", "sok_chenda.png"])
        writer.writerow(["ចាន់ ដារ៉ា", "STU-002", "Grade 12A", "chan_dara.png"])
        writer.writerow(["ហេង វិសាល", "STU-003", "Grade 11B", "heng_visal.png"])
