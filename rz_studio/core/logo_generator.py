"""
Brand Logo Generator for RZ Studio.
Generates high-resolution 4x-supersampled transparent PNG logos and multi-size
Windows .ico icon inside `rz_studio/assets/branding/`:
  - rz_logo_full.png    (512x512): Iconic "RZ" emblem with "RZ STUDIO" name below
  - rz_logo_mark.png    (256x256): Square "RZ" monogram badge (for icons & badges)
  - rz_icon.ico         (multi-size 16..256): Windows desktop/taskbar application icon
"""

from pathlib import Path
from typing import Dict
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter


def get_branding_dir() -> Path:
    d = Path(__file__).resolve().parent.parent / "assets" / "branding"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _load_poppins(size: int, italic: bool = False) -> ImageFont.FreeTypeFont:
    fonts_dir = Path(__file__).resolve().parent.parent / "assets" / "fonts"
    candidates = (
        [fonts_dir / "Poppins-BoldItalic.ttf", fonts_dir / "Poppins-Bold.ttf"]
        if italic
        else [fonts_dir / "Poppins-Bold.ttf", fonts_dir / "Poppins-Regular.ttf"]
    )
    for p in candidates:
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size)
            except Exception:
                pass
    for win_font in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if Path(win_font).exists():
            try:
                return ImageFont.truetype(win_font, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _create_gradient_rect(w: int, h: int, c1: tuple, c2: tuple, diagonal: bool = True) -> Image.Image:
    """Create smooth linear RGB/RGBA gradient image."""
    y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    t = (0.55 * x + 0.45 * y) if diagonal else y
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    for ch in range(4):
        v1 = c1[ch] if ch < len(c1) else 255
        v2 = c2[ch] if ch < len(c2) else 255
        arr[:, :, ch] = np.clip(v1 * (1.0 - t) + v2 * t, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


def _draw_rz_badge(badge_size: int) -> Image.Image:
    """
    Render the luxury geometric 'RZ' emblem badge at given high resolution.
    Features:
      - Deep midnight studio rounded-square surface with diagonal sapphire glow
      - Vivid sapphire-to-cyan gradient border (#2563EB -> #22D3EE)
      - Subtle precision viewfinder corner brackets (photography studio motif)
      - Bold gleaming 'RZ' monogram centered with crisp cyan accent slash
    """
    s = badge_size
    pad = int(s * 0.08)
    inner = s - 2 * pad
    radius = int(inner * 0.24)

    canvas = Image.new("RGBA", (s, s), (0, 0, 0, 0))

    # 1. Soft outer sapphire ambient glow
    glow_layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    gd.rounded_rectangle(
        [pad, pad, s - pad, s - pad],
        radius=radius,
        fill=(37, 99, 235, 110),
    )
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=int(s * 0.045)))
    canvas = Image.alpha_composite(canvas, glow_layer)

    # 2. Gradient border frame
    border_w = max(4, int(s * 0.028))
    outer_mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(outer_mask).rounded_rectangle(
        [pad, pad, s - pad, s - pad], radius=radius, fill=255
    )
    border_grad = _create_gradient_rect(s, s, (59, 130, 246, 255), (34, 211, 238, 255), diagonal=True)
    border_layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    border_layer.paste(border_grad, (0, 0), outer_mask)
    canvas = Image.alpha_composite(canvas, border_layer)

    # 3. Inner deep studio glass background
    ip = pad + border_w
    ir = max(8, radius - border_w)
    inner_mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(inner_mask).rounded_rectangle(
        [ip, ip, s - ip, s - ip], radius=ir, fill=255
    )
    bg_grad = _create_gradient_rect(s, s, (15, 23, 42, 255), (23, 37, 84, 255), diagonal=True)
    # Subtle top-left glass specular sheen
    sheen = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheen)
    sd.ellipse(
        [int(s * 0.05), int(-s * 0.18), int(s * 0.95), int(s * 0.48)],
        fill=(96, 165, 250, 38),
    )
    sheen = sheen.filter(ImageFilter.GaussianBlur(radius=int(s * 0.05)))
    bg_grad = Image.alpha_composite(bg_grad, sheen)

    inner_layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    inner_layer.paste(bg_grad, (0, 0), inner_mask)
    canvas = Image.alpha_composite(canvas, inner_layer)

    # 4. Precision camera viewfinder corner ticks inside badge
    draw = ImageDraw.Draw(canvas)
    cm = ip + int(inner * 0.095)
    cl = int(inner * 0.11)
    cw = max(3, int(s * 0.012))
    tick_col = (56, 189, 248, 175)
    # Top-left
    draw.line([(cm, cm + cl), (cm, cm), (cm + cl, cm)], fill=tick_col, width=cw)
    # Top-right
    draw.line([(s - cm - cl, cm), (s - cm, cm), (s - cm, cm + cl)], fill=tick_col, width=cw)
    # Bottom-left
    draw.line([(cm, s - cm - cl), (cm, s - cm), (cm + cl, s - cm)], fill=tick_col, width=cw)
    # Bottom-right
    draw.line([(s - cm - cl, s - cm), (s - cm, s - cm), (s - cm, s - cm - cl)], fill=tick_col, width=cw)

    # 5. Bold Metallic "RZ" Monogram
    font_size = int(inner * 0.56)
    font_rz = _load_poppins(font_size, italic=True)
    text = "RZ"

    # Measure exact glyph bounding box for pixel-perfect optical centering
    tmp_mask = Image.new("L", (s, s), 0)
    td = ImageDraw.Draw(tmp_mask)
    bbox = td.textbbox((0, 0), text, font=font_rz)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (s - tw) / 2.0 - bbox[0] - s * 0.012
    ty = (s - th) / 2.0 - bbox[1] - s * 0.015

    # Subtle drop shadow behind RZ
    shadow_mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(shadow_mask).text(
        (tx + int(s * 0.012), ty + int(s * 0.02)), text, font=font_rz, fill=190
    )
    shadow_mask = shadow_mask.filter(ImageFilter.GaussianBlur(radius=int(s * 0.018)))
    shadow_layer = Image.new("RGBA", (s, s), (2, 6, 23, 255))
    shadow_comp = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    shadow_comp.paste(shadow_layer, (0, 0), shadow_mask)
    canvas = Image.alpha_composite(canvas, shadow_comp)

    # Render 'R' in gleaming crisp white and 'Z' in electric ice-cyan gradient
    # First measure 'R' width so we split cleanly between R and Z
    r_bbox = td.textbbox((0, 0), "R", font=font_rz)
    r_adv = td.textlength("R", font=font_rz)

    mask_r = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask_r).text((tx, ty), "R", font=font_rz, fill=255)
    grad_r = _create_gradient_rect(s, s, (255, 255, 255, 255), (219, 234, 254, 255), diagonal=False)
    layer_r = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    layer_r.paste(grad_r, (0, 0), mask_r)
    canvas = Image.alpha_composite(canvas, layer_r)

    mask_z = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask_z).text((tx + r_adv - s * 0.012, ty), "Z", font=font_rz, fill=255)
    grad_z = _create_gradient_rect(s, s, (125, 211, 252, 255), (37, 99, 235, 255), diagonal=True)
    layer_z = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    layer_z.paste(grad_z, (0, 0), mask_z)
    canvas = Image.alpha_composite(canvas, layer_z)

    # Accent neon bar directly below RZ inside the badge
    bar_w = int(inner * 0.42)
    bar_h = max(4, int(s * 0.018))
    bar_x1 = (s - bar_w) // 2
    bar_y1 = int(ty + bbox[3] + s * 0.045)
    if bar_y1 + bar_h < s - cm - 4:
        bar_mask = Image.new("L", (s, s), 0)
        ImageDraw.Draw(bar_mask).rounded_rectangle(
            [bar_x1, bar_y1, bar_x1 + bar_w, bar_y1 + bar_h], radius=bar_h // 2, fill=255
        )
        bar_grad = _create_gradient_rect(s, s, (59, 130, 246, 255), (34, 211, 238, 255), diagonal=True)
        bar_layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        bar_layer.paste(bar_grad, (0, 0), bar_mask)
        canvas = Image.alpha_composite(canvas, bar_layer)

    return canvas


def _draw_tracked_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    center_x: float,
    top_y: float,
    tracking: float,
    fill: tuple,
):
    """Draw horizontally centered text with custom letter spacing (tracking)."""
    widths = [draw.textlength(ch, font=font) for ch in text]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    x = center_x - total_w / 2.0
    for ch, cw in zip(text, widths):
        draw.text((x, top_y), ch, font=font, fill=fill)
        x += cw + tracking


def ensure_branding_assets(force: bool = False) -> Dict[str, Path]:
    """Generate all RZ Studio logo PNGs & ICO if missing (or when force=True)."""
    bdir = get_branding_dir()
    p_full = bdir / "rz_logo_full.png"
    p_mark = bdir / "rz_logo_mark.png"
    p_ico = bdir / "rz_icon.ico"

    if not force and p_full.exists() and p_mark.exists() and p_ico.exists():
        return {"full": p_full, "mark": p_mark, "ico": p_ico}

    # 1. Render 1024px supersampled RZ badge mark
    badge_hi = _draw_rz_badge(1024)

    # Save 256x256 square monogram mark & multi-size Windows .ico
    mark_256 = badge_hi.resize((256, 256), Image.Resampling.LANCZOS)
    mark_256.save(str(p_mark), format="PNG")
    badge_hi.save(
        str(p_ico),
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )

    # 2. Render Full Logo Lockup (1024x1024 -> 512x512): RZ emblem on top + "RZ STUDIO" name below
    full_hi = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    emblem_sz = 660
    emblem_scaled = badge_hi.resize((emblem_sz, emblem_sz), Image.Resampling.LANCZOS)
    full_hi.alpha_composite(emblem_scaled, ((1024 - emblem_sz) // 2, 48))

    draw = ImageDraw.Draw(full_hi)

    # Primary Brand Name directly below the RZ logo: "RZ STUDIO"
    # Draw subtle dark drop shadow so white/cyan letters pop on both dark & light previews
    font_name = _load_poppins(112, italic=False)
    name_shadow = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    ns_draw = ImageDraw.Draw(name_shadow)
    _draw_tracked_text(
        ns_draw,
        "RZ STUDIO",
        font_name,
        center_x=512,
        top_y=732,
        tracking=14,
        fill=(15, 23, 42, 220),
    )
    name_shadow = name_shadow.filter(ImageFilter.GaussianBlur(radius=6))
    full_hi = Image.alpha_composite(full_hi, name_shadow)
    draw = ImageDraw.Draw(full_hi)

    # Render "RZ" in vivid cyan-blue and "STUDIO" in crisp white, optically centered together
    full_text = "RZ STUDIO"
    widths = [draw.textlength(ch, font=font_name) for ch in full_text]
    tracking = 14
    total_w = sum(widths) + tracking * (len(full_text) - 1)
    x_cur = 512 - total_w / 2.0
    for idx_ch, (ch, cw) in enumerate(zip(full_text, widths)):
        col = (56, 189, 248, 255) if idx_ch < 2 else (248, 250, 252, 255)
        draw.text((x_cur, 728), ch, font=font_name, fill=col)
        x_cur += cw + tracking

    # Subtle cyan accent divider + studio subtitle below name
    line_w = 240
    draw.rounded_rectangle(
        [512 - line_w // 2, 868, 512 + line_w // 2, 876],
        radius=4,
        fill=(56, 189, 248, 210),
    )
    font_sub = _load_poppins(34, italic=False)
    _draw_tracked_text(
        draw,
        "AI PHOTO & PRINT",
        font_sub,
        center_x=512,
        top_y=896,
        tracking=10,
        fill=(148, 163, 184, 235),
    )

    full_512 = full_hi.resize((512, 512), Image.Resampling.LANCZOS)
    full_512.save(str(p_full), format="PNG")

    return {"full": p_full, "mark": p_mark, "ico": p_ico}


if __name__ == "__main__":
    paths = ensure_branding_assets(force=True)
    for k, v in paths.items():
        print(f"Generated {k}: {v}")
