"""
Real Studio Attire Catalog Registry for RZ Studio.
Contains ONLY real high-definition transparent photographic outfits (NO vector drawings!):
  1. Men's Suits (អាវធំបុរស) — 8 real photographic suits
  2. Men's Dress Shirts (អាវសឺមីបុរស) — 6 real photographic shirts
  3. Women's Blazers (អាវធំស្ត្រី) — 3 real photographic blazers
  4. Khmer Lace & Women's Shirts (អាវប៉ាក់ខ្មែរ & អាវស្ត្រី) — 4 real photographic blouses/shirts
Plus automatic scanning of user-added custom PNGs in `rz_studio/assets/outfits/custom/`.
"""

from pathlib import Path
from typing import Dict, List, Any, Optional


def get_assets_dir() -> Path:
    """Return the absolute path to the assets directory."""
    base_dir = Path(__file__).resolve().parent.parent
    assets_dir = base_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    return assets_dir


def get_outfits_dir() -> Path:
    """Return path to real photographic outfits directory."""
    p = get_assets_dir() / "outfits"
    p.mkdir(parents=True, exist_ok=True)
    return p


OUTFIT_CATEGORIES: List[Dict[str, str]] = [
    {"id": "all", "title_km": "ទាំងអស់", "title_en": "All Outfits"},
    {"id": "mens_suits", "title_km": "👔 អាវធំបុរស", "title_en": "👔 Men's Suits"},
    {"id": "mens_shirts", "title_km": "👕 អាវសឺមីបុរស", "title_en": "👕 Men's Shirts"},
    {"id": "womens_blazers", "title_km": "👗 អាវធំស្ត្រី", "title_en": "👗 Women's Blazers"},
    {"id": "womens_khmer", "title_km": "🌸 អាវប៉ាក់ & នារី", "title_en": "🌸 Khmer & Women"},
]


# Real Studio Photographic Outfit Definitions (21 unique real outfits — zero vector drawings)
REAL_OUTFIT_DEFINITIONS: List[Dict[str, Any]] = [
    # Category 1: Men's Suits (8)
    {
        "category": "mens_suits",
        "id": "suit_navy_blue_tie",
        "filename": "suit_navy_blue_tie.png",
        "title_km": "អាវធំខៀវចាស់ ក្រវាត់ខៀវ",
        "title_en": "Navy Formal Suit (Blue Tie)",
        "neck_ratio": 0.24,
    },
    {
        "category": "mens_suits",
        "id": "suit_black_gold_stripe",
        "filename": "suit_black_gold_stripe.png",
        "title_km": "អាវធំខ្មៅ ក្រវាត់មាសឆ្នូត",
        "title_en": "Black Suit (Gold Striped Tie)",
        "neck_ratio": 0.14,
    },
    {
        "category": "mens_suits",
        "id": "suit_black_navy_gold_tie",
        "filename": "suit_black_navy_gold_tie.png",
        "title_km": "អាវធំខ្មៅ ក្រវាត់ឆ្នូតខៀវ-មាស",
        "title_en": "Black Suit (Navy-Gold Striped Tie)",
        "neck_ratio": 0.14,
    },
    {
        "category": "mens_suits",
        "id": "suit_black_silver_tie",
        "filename": "suit_black_silver_tie.png",
        "title_km": "អាវធំខ្មៅ ក្រវាត់ប្រាក់",
        "title_en": "Black Suit (Silver Tie)",
        "neck_ratio": 0.14,
    },
    {
        "category": "mens_suits",
        "id": "suit_dark_navy_blue_tie",
        "filename": "suit_dark_navy_blue_tie.png",
        "title_km": "អាវធំខៀវដិត ក្រវាត់ខៀវ",
        "title_en": "Dark Navy Suit (Royal Blue Tie)",
        "neck_ratio": 0.14,
    },
    {
        "category": "mens_suits",
        "id": "suit_black_classic_tie",
        "filename": "suit_black_classic_tie.png",
        "title_km": "អាវធំខ្មៅ ក្រវាត់ខ្មៅបុរាណ",
        "title_en": "Classic Black Suit (Black Tie)",
        "neck_ratio": 0.14,
    },
    {
        "category": "mens_suits",
        "id": "suit_navy_blue_white_stripe",
        "filename": "suit_navy_blue_white_stripe.png",
        "title_km": "អាវធំខៀវចាស់ ក្រវាត់ឆ្នូតខៀវ-ស",
        "title_en": "Navy Suit (Blue-White Striped Tie)",
        "neck_ratio": 0.14,
    },
    {
        "category": "mens_suits",
        "id": "suit_royal_navy_exec_tie",
        "filename": "suit_royal_navy_exec_tie.png",
        "title_km": "អាវធំខៀវរាជ ក្រវាត់ឆ្នូតប្រណិត",
        "title_en": "Royal Navy Suit (Executive Striped Tie)",
        "neck_ratio": 0.24,
    },
    # Category 2: Men's Dress Shirts (6)
    {
        "category": "mens_shirts",
        "id": "shirt_skyblue_dark_tie",
        "filename": "shirt_skyblue_dark_tie.png",
        "title_km": "អាវសឺមីខៀវស្រាល ក្រវាត់ខ្មៅ",
        "title_en": "Sky Blue Dress Shirt (Dark Tie)",
        "neck_ratio": 0.14,
    },
    {
        "category": "mens_shirts",
        "id": "shirt_white_blue_stripe_tie",
        "filename": "shirt_white_blue_stripe_tie.png",
        "title_km": "អាវសឺមីស ក្រវាត់ឆ្នូតខៀវ",
        "title_en": "White Dress Shirt (Blue Striped Tie)",
        "neck_ratio": 0.14,
    },
    {
        "category": "mens_shirts",
        "id": "shirt_white_pattern_tie",
        "filename": "shirt_white_pattern_tie.png",
        "title_km": "អាវសឺមីស ក្រវាត់ក្រឡាប្រណិត",
        "title_en": "White Dress Shirt (Patterned Tie)",
        "neck_ratio": 0.14,
    },
    {
        "category": "mens_shirts",
        "id": "shirt_white_slim_navy_tie",
        "filename": "shirt_white_slim_navy_tie.png",
        "title_km": "អាវសឺមីស ក្រវាត់ខៀវស្លីម",
        "title_en": "White Dress Shirt (Slim Navy Tie)",
        "neck_ratio": 0.14,
    },
    {
        "category": "mens_shirts",
        "id": "shirt_white_navy_clip_tie",
        "filename": "shirt_white_navy_clip_tie.png",
        "title_km": "អាវសឺមីស ក្រវាត់ខៀវមានដង្កៀប",
        "title_en": "White Dress Shirt (Navy Tie & Clip)",
        "neck_ratio": 0.14,
    },
    {
        "category": "mens_shirts",
        "id": "shirt_white_open_collar",
        "filename": "shirt_white_open_collar.png",
        "title_km": "អាវសឺមីសបុរស កបើកធម្មតា",
        "title_en": "Classic White Shirt (Open Collar)",
        "neck_ratio": 0.14,
    },
    # Category 3: Women's Blazers (3)
    {
        "category": "womens_blazers",
        "id": "blazer_black_skyblue_shirt",
        "filename": "blazer_black_skyblue_shirt.png",
        "title_km": "អាវធំស្ត្រីខ្មៅ អាវក្នុងខៀវស្រាល",
        "title_en": "Women's Black Blazer (Sky Blue Shirt)",
        "neck_ratio": 0.16,
    },
    {
        "category": "womens_blazers",
        "id": "blazer_navy_white_collar",
        "filename": "blazer_navy_white_collar.png",
        "title_km": "អាវធំស្ត្រីខៀវចាស់ កអាវស",
        "title_en": "Women's Navy Blazer (White Collar)",
        "neck_ratio": 0.16,
    },
    {
        "category": "womens_blazers",
        "id": "blazer_black_white_collar",
        "filename": "blazer_black_white_collar.png",
        "title_km": "អាវធំស្ត្រីខ្មៅ អាវក្នុងស-ខៀវ",
        "title_en": "Women's Black Blazer (White-Blue Collar)",
        "neck_ratio": 0.16,
    },
    # Category 4: Khmer Lace & Women's Shirts (4)
    {
        "category": "womens_khmer",
        "id": "khmer_white_lace_long",
        "filename": "khmer_white_lace_long.png",
        "title_km": "អាវប៉ាក់ខ្មែរនារី ដៃវែងពណ៌ស",
        "title_en": "Khmer White Lace Blouse (Long Sleeve)",
        "neck_ratio": 0.15,
    },
    {
        "category": "womens_khmer",
        "id": "khmer_white_floral_lace",
        "filename": "khmer_white_floral_lace.png",
        "title_km": "អាវប៉ាក់ខ្មែរនារី ដៃខ្លីផ្កាប្រណិត",
        "title_en": "Khmer White Floral Lace Blouse (Short Sleeve)",
        "neck_ratio": 0.15,
    },
    {
        "category": "womens_khmer",
        "id": "womens_white_collar_shirt",
        "filename": "womens_white_collar_shirt.png",
        "title_km": "អាវសឺមីស្ត្រី / សិស្សសាលា ពណ៌ស",
        "title_en": "Women's / Student White Collar Shirt",
        "neck_ratio": 0.15,
    },
    {
        "category": "womens_khmer",
        "id": "womens_white_pocket_shirt",
        "filename": "womens_white_pocket_shirt.png",
        "title_km": "អាវសឺមីស្ត្រី / សិស្សសាលា ហោប៉ៅពីរ",
        "title_en": "Women's / Student Twin-Pocket Shirt",
        "neck_ratio": 0.15,
    },
]


def build_catalog_definitions() -> List[Dict[str, Any]]:
    """Return registry of all existing real photographic outfits (+ any custom user PNGs)."""
    outfits_dir = get_outfits_dir()
    items: List[Dict[str, Any]] = []

    for entry in REAL_OUTFIT_DEFINITIONS:
        fpath = outfits_dir / entry["category"] / entry["filename"]
        if fpath.exists():
            item = dict(entry)
            item["path"] = str(fpath)
            items.append(item)

    # Also auto-discover any custom transparent PNGs saved in `outfits/custom/`
    custom_dir = outfits_dir / "custom"
    if custom_dir.exists():
        for png in sorted(custom_dir.glob("*.png")):
            stem = png.stem.replace("_", " ").title()
            items.append({
                "category": "custom",
                "id": f"custom_{png.stem}",
                "filename": png.name,
                "path": str(png),
                "title_km": f"អាវផ្ទាល់ខ្លួន: {stem}",
                "title_en": f"Custom: {stem}",
                "neck_ratio": 0.15,
            })

    return items


def resolve_outfit_path(outfit_id: str, custom_path: Optional[str] = None) -> Optional[Path]:
    """Resolve an outfit ID or custom path to a real PNG file on disk."""
    if custom_path and Path(custom_path).exists():
        return Path(custom_path)
    if not outfit_id or outfit_id == "original":
        return None
    for item in build_catalog_definitions():
        if item["id"] == outfit_id:
            return Path(item["path"])
    # Backwards-compatible mapping for old preset IDs
    compat = {
        "mens_suit": "suit_black_classic_tie",
        "womens_blazer": "blazer_black_white_collar",
        "school_uniform": "womens_white_collar_shirt",
    }
    mapped = compat.get(outfit_id)
    if mapped:
        for item in build_catalog_definitions():
            if item["id"] == mapped:
                return Path(item["path"])
    return None


def ensure_all_attires():
    """Ensure outfits folder exists (NO vector outfits are ever generated)."""
    get_outfits_dir()


def ensure_fallback_assets():
    """Backwards-compatible startup hook — keeps only real photographic outfits."""
    ensure_all_attires()
