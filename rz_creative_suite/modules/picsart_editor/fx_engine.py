"""
RZ FX Engine — PicsArt-inspired creative effects, written from scratch with OpenCV/Pillow.
100% offline. No third-party proprietary assets or shaders are used.

Features:
- 16 creative FX (Pop Art, Cartoon, Pencil Sketch, Color Splash, Orton Glow, Cross Process,
  Lomo, HDR Detail, Oil Paint, Pixelate, Neon Edges, Duotone, Film Grain, Mirror, Bokeh, Halftone)
- Square Fit (blur / solid / gradient fill) for social media ratios
- Original shape & callout generator (speech bubble, cloud, heart, star, arrow, ribbon, burst)
"""

from typing import Tuple, List, Optional
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageOps


# (fx_id, english name, khmer name)
FX_CATALOG: List[Tuple[str, str, str]] = [
    ("fx_none", "Original", "ដើម"),
    ("fx_pop_art", "Pop Art", "ប៉ុបអាត"),
    ("fx_cartoon", "Cartoonizer", "តុក្កតា"),
    ("fx_sketch", "Pencil Sketch", "គំនូរខ្មៅដៃ"),
    ("fx_color_splash", "Color Splash", "រក្សាពណ៌តែមួយ"),
    ("fx_orton", "Orton Glow", "ពន្លឺស្រទន់"),
    ("fx_cross_process", "Cross Process", "ក្រូសប្រូសេស"),
    ("fx_lomo", "Lomo", "ឡូម៉ូ"),
    ("fx_hdr_detail", "HDR Detail", "HDR លម្អិត"),
    ("fx_oil_paint", "Oil Paint", "គំនូរប្រេង"),
    ("fx_pixelate", "Pixelate", "ភីកសែល"),
    ("fx_neon_edges", "Neon Edges", "គែមនីអុង"),
    ("fx_duotone", "Duotone", "ពីរពណ៌"),
    ("fx_film_grain", "Film Grain", "គ្រាប់ហ្វីល"),
    ("fx_mirror", "Mirror", "កញ្ចក់ឆ្លុះ"),
    ("fx_bokeh", "Bokeh Background", "ព្រាលផ្ទៃក្រោយ"),
    ("fx_halftone", "Halftone Dots", "ចំណុចហាហ្វតូន"),
]


def _split_alpha(pil_img: Image.Image) -> Tuple[np.ndarray, Optional[Image.Image]]:
    alpha = pil_img.split()[3] if pil_img.mode == "RGBA" else None
    bgr = cv2.cvtColor(np.array(pil_img.convert("RGB")), cv2.COLOR_RGB2BGR)
    return bgr, alpha


def _merge_alpha(bgr: np.ndarray, alpha: Optional[Image.Image]) -> Image.Image:
    out = Image.fromarray(cv2.cvtColor(np.clip(bgr, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB))
    if alpha is not None:
        out = out.convert("RGBA")
        if alpha.size != out.size:
            alpha = alpha.resize(out.size, Image.Resampling.LANCZOS)
        out.putalpha(alpha)
    return out


class FXEngine:
    """Stateless collection of creative effects."""

    @staticmethod
    def apply(pil_img: Image.Image, fx_id: str, intensity: float = 1.0) -> Image.Image:
        if fx_id == "fx_none" or intensity <= 0.01 or pil_img is None:
            return pil_img

        fn = getattr(FXEngine, "_" + fx_id, None)
        if fn is None:
            return pil_img

        base_bgr, alpha = _split_alpha(pil_img)
        try:
            fx_bgr = fn(base_bgr.copy(), alpha)
        except Exception:
            return pil_img

        if fx_bgr.shape[:2] != base_bgr.shape[:2]:
            fx_bgr = cv2.resize(fx_bgr, (base_bgr.shape[1], base_bgr.shape[0]))

        blended = cv2.addWeighted(fx_bgr.astype(np.float32), float(intensity),
                                  base_bgr.astype(np.float32), 1.0 - float(intensity), 0)
        return _merge_alpha(blended, alpha)

    # ---------------- Individual effects (BGR uint8 in -> BGR out) ----------------

    @staticmethod
    def _fx_pop_art(bgr, alpha):
        # Posterize + high saturation + bold outlines
        small = cv2.bilateralFilter(bgr, 9, 80, 80)
        poster = (small // 64) * 64 + 32
        hsv = cv2.cvtColor(poster.astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.8, 0, 255)
        poster = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        edges = cv2.adaptiveThreshold(cv2.medianBlur(gray, 7), 255,
                                      cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 9, 4)
        return cv2.bitwise_and(poster, poster, mask=edges)

    @staticmethod
    def _fx_cartoon(bgr, alpha):
        color = bgr
        for _ in range(3):
            color = cv2.bilateralFilter(color, 9, 60, 60)
        # k-means style quantization using simple binning per channel
        color = (color // 32) * 32 + 16
        gray = cv2.medianBlur(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), 5)
        edges = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                                      cv2.THRESH_BINARY, 9, 5)
        return cv2.bitwise_and(color.astype(np.uint8), color.astype(np.uint8), mask=edges)

    @staticmethod
    def _fx_sketch(bgr, alpha):
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        inv = 255 - gray
        blur = cv2.GaussianBlur(inv, (21, 21), 0)
        sketch = cv2.divide(gray, 255 - blur, scale=256)
        return cv2.cvtColor(sketch, cv2.COLOR_GRAY2BGR)

    @staticmethod
    def _fx_color_splash(bgr, alpha):
        # Keep the most saturated dominant hue, desaturate the rest
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        sat_mask = hsv[:, :, 1] > 70
        hues = hsv[:, :, 0][sat_mask]
        if hues.size == 0:
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        hist = np.bincount(hues.flatten(), minlength=180)
        dom = int(np.argmax(cv2.GaussianBlur(hist.astype(np.float32).reshape(1, -1), (1, 9), 0)))
        diff = np.abs(hsv[:, :, 0].astype(np.int16) - dom)
        diff = np.minimum(diff, 180 - diff)
        keep = ((diff < 12) & sat_mask).astype(np.uint8) * 255
        keep = cv2.GaussianBlur(keep, (7, 7), 0).astype(np.float32)[:, :, None] / 255.0
        gray = cv2.cvtColor(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
        return (bgr * keep + gray * (1 - keep)).astype(np.uint8)

    @staticmethod
    def _fx_orton(bgr, alpha):
        f = bgr.astype(np.float32) / 255.0
        screen = 1 - (1 - f) * (1 - f)
        blur = cv2.GaussianBlur(screen, (0, 0), 12)
        out = 1 - (1 - f) * (1 - blur)  # screen blend
        out = out * 0.9 + f * 0.1
        return (np.clip(out, 0, 1) * 255).astype(np.uint8)

    @staticmethod
    def _fx_cross_process(bgr, alpha):
        x = np.arange(256, dtype=np.float32) / 255.0
        r = np.clip(255 * (x + 0.15 * np.sin(math.pi * x)), 0, 255)
        g = np.clip(255 * (x ** 0.9 + 0.08 * np.sin(math.pi * x)), 0, 255)
        b = np.clip(255 * (0.15 + 0.7 * x), 0, 255)
        lut = np.dstack([b, g, r]).astype(np.uint8)
        return cv2.LUT(bgr, lut)

    @staticmethod
    def _fx_lomo(bgr, alpha):
        h, w = bgr.shape[:2]
        f = bgr.astype(np.float32)
        f = np.clip((f - 128) * 1.25 + 128, 0, 255)
        kx = cv2.getGaussianKernel(w, w * 0.55)
        ky = cv2.getGaussianKernel(h, h * 0.55)
        vign = (ky @ kx.T)
        vign = vign / vign.max()
        f *= vign[:, :, None] ** 0.8
        f[:, :, 2] = np.clip(f[:, :, 2] * 1.06, 0, 255)
        return f.astype(np.uint8)

    @staticmethod
    def _fx_hdr_detail(bgr, alpha):
        try:
            return cv2.detailEnhance(bgr, sigma_s=12, sigma_r=0.18)
        except Exception:
            blur = cv2.GaussianBlur(bgr, (0, 0), 3)
            return cv2.addWeighted(bgr, 1.8, blur, -0.8, 0)

    @staticmethod
    def _fx_oil_paint(bgr, alpha):
        try:
            return cv2.stylization(bgr, sigma_s=50, sigma_r=0.35)
        except Exception:
            return cv2.edgePreservingFilter(bgr, flags=1, sigma_s=60, sigma_r=0.4)

    @staticmethod
    def _fx_pixelate(bgr, alpha):
        h, w = bgr.shape[:2]
        block = max(6, min(h, w) // 60)
        small = cv2.resize(bgr, (max(1, w // block), max(1, h // block)), interpolation=cv2.INTER_LINEAR)
        return cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)

    @staticmethod
    def _fx_neon_edges(bgr, alpha):
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 40, 120)
        edges = cv2.dilate(edges, np.ones((2, 2), np.uint8))
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        hsv[:, :, 1] = 255
        hsv[:, :, 2] = 255
        vivid = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        neon = cv2.bitwise_and(vivid, vivid, mask=edges)
        glow = cv2.GaussianBlur(neon, (0, 0), 4)
        dark = (bgr * 0.15).astype(np.uint8)
        return cv2.add(cv2.add(dark, glow), neon)

    @staticmethod
    def _fx_duotone(bgr, alpha, dark=(90, 20, 60), light=(80, 220, 255)):
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
        d = np.array(dark, dtype=np.float32)
        l = np.array(light, dtype=np.float32)
        return (d * (1 - gray[:, :, None]) + l * gray[:, :, None]).astype(np.uint8)

    @staticmethod
    def _fx_film_grain(bgr, alpha):
        rng = np.random.default_rng(42)
        noise = rng.normal(0, 18, bgr.shape[:2]).astype(np.float32)
        f = bgr.astype(np.float32) * 0.95 + 8
        f += noise[:, :, None]
        return np.clip(f, 0, 255).astype(np.uint8)

    @staticmethod
    def _fx_mirror(bgr, alpha):
        h, w = bgr.shape[:2]
        left = bgr[:, : w // 2]
        out = bgr.copy()
        out[:, w - left.shape[1]:] = cv2.flip(left, 1)
        return out

    @staticmethod
    def _fx_bokeh(bgr, alpha):
        h, w = bgr.shape[:2]
        k = max(15, (min(h, w) // 25) | 1)
        blurred = cv2.GaussianBlur(bgr, (k, k), 0)
        if alpha is not None:
            m = np.array(alpha.resize((w, h))).astype(np.float32) / 255.0
        else:
            # Radial focus mask centered on subject when no cutout mask exists
            yy, xx = np.mgrid[0:h, 0:w]
            d = np.sqrt(((xx - w / 2) / (w * 0.35)) ** 2 + ((yy - h * 0.45) / (h * 0.4)) ** 2)
            m = np.clip(1.4 - d, 0, 1).astype(np.float32)
        m = cv2.GaussianBlur(m, (0, 0), 6)[:, :, None]
        return (bgr * m + blurred * (1 - m)).astype(np.uint8)

    @staticmethod
    def _fx_halftone(bgr, alpha):
        h, w = bgr.shape[:2]
        cell = max(6, min(h, w) // 90)
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        out = np.full((h, w, 3), 245, np.uint8)
        small = cv2.resize(bgr, (max(1, w // cell), max(1, h // cell)), interpolation=cv2.INTER_AREA)
        gsmall = cv2.resize(gray, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_AREA)
        for y in range(small.shape[0]):
            for x in range(small.shape[1]):
                r = int((1 - gsmall[y, x] / 255.0) * cell * 0.75)
                if r > 0:
                    c = tuple(int(v) for v in small[y, x])
                    cv2.circle(out, (x * cell + cell // 2, y * cell + cell // 2), r, c, -1, cv2.LINE_AA)
        return out


class SquareFitEngine:
    """Fit any photo onto a social-media canvas without cropping (blur/solid/gradient fill)."""

    RATIOS = [
        ("1:1 Instagram", 1, 1),
        ("4:5 Portrait Post", 4, 5),
        ("9:16 Story / TikTok", 9, 16),
        ("16:9 YouTube", 16, 9),
        ("3:4 Photo", 3, 4),
    ]

    @staticmethod
    def fit(pil_img: Image.Image, rx: int, ry: int, mode: str = "blur",
            color: Tuple[int, int, int] = (255, 255, 255), padding: float = 0.04) -> Image.Image:
        src = pil_img.convert("RGBA")
        w, h = src.size
        long_side = max(w, h)
        if rx / ry >= 1:
            cw, ch = long_side, int(long_side * ry / rx)
        else:
            cw, ch = int(long_side * rx / ry), long_side
        # Ensure canvas holds image
        scale_up = max(w / cw, h / ch, 1.0)
        cw, ch = int(cw * scale_up), int(ch * scale_up)

        if mode == "blur":
            bg = ImageOps.fit(src.convert("RGB"), (cw, ch), Image.Resampling.LANCZOS)
            bg = bg.filter(ImageFilter.GaussianBlur(radius=max(cw, ch) // 30))
            bg = Image.blend(bg, Image.new("RGB", (cw, ch), (0, 0, 0)), 0.15).convert("RGBA")
        elif mode == "gradient":
            top = np.array(color, dtype=np.float32)
            bottom = top * 0.35
            t = np.linspace(0, 1, ch, dtype=np.float32)[:, None, None]
            grad = (top * (1 - t) + bottom * t).astype(np.uint8)
            bg = Image.fromarray(np.repeat(grad, cw, axis=1)).convert("RGBA")
        else:
            bg = Image.new("RGBA", (cw, ch), color + (255,))

        inner_w, inner_h = int(cw * (1 - 2 * padding)), int(ch * (1 - 2 * padding))
        s = min(inner_w / w, inner_h / h)
        fg = src.resize((max(1, int(w * s)), max(1, int(h * s))), Image.Resampling.LANCZOS)
        bg.alpha_composite(fg, ((cw - fg.width) // 2, (ch - fg.height) // 2))
        return bg


class ShapeGenerator:
    """Original vector-style shapes & callouts rendered with Pillow (RZ-owned artwork)."""

    SHAPES = [
        ("speech_bubble", "💬 Speech Bubble", "💬 ពពុះនិយាយ"),
        ("thought_cloud", "💭 Thought Cloud", "💭 ពពកគិត"),
        ("burst", "💥 Comic Burst", "💥 ផ្ទុះកំប្លែង"),
        ("heart", "❤️ Heart", "❤️ បេះដូង"),
        ("star", "⭐ Star", "⭐ ផ្កាយ"),
        ("arrow", "➡️ Arrow", "➡️ ព្រួញ"),
        ("ribbon", "🎀 Ribbon Banner", "🎀 បដាខ្សែបូ"),
        ("sale_tag", "🏷️ Sale Tag", "🏷️ ស្លាកបញ្ចុះតម្លៃ"),
    ]

    @staticmethod
    def render(shape_id: str, size: int = 320, fill=(255, 255, 255, 255),
               outline=(15, 23, 42, 255), width: int = 8) -> Image.Image:
        S = size * 2  # supersample for smooth edges
        img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        lw = width * 2
        c = S / 2

        if shape_id == "speech_bubble":
            d.rounded_rectangle([S * .06, S * .08, S * .94, S * .68], radius=S * .14, fill=fill, outline=outline, width=lw)
            tail = [(S * .26, S * .64), (S * .18, S * .90), (S * .44, S * .66)]
            d.polygon(tail, fill=fill)
            d.line([tail[0], tail[1], tail[2]], fill=outline, width=lw, joint="curve")
        elif shape_id == "thought_cloud":
            for (x, y, r) in [(.30, .38, .18), (.50, .30, .21), (.70, .38, .18), (.40, .52, .17), (.62, .52, .17)]:
                d.ellipse([S * (x - r), S * (y - r), S * (x + r), S * (y + r)], fill=fill, outline=outline, width=lw)
            for (x, y, r) in [(.30, .38, .16), (.50, .30, .19), (.70, .38, .16), (.40, .52, .15), (.62, .52, .15)]:
                d.ellipse([S * (x - r), S * (y - r), S * (x + r), S * (y + r)], fill=fill)
            for (x, y, r) in [(.26, .76, .05), (.17, .88, .03)]:
                d.ellipse([S * (x - r), S * (y - r), S * (x + r), S * (y + r)], fill=fill, outline=outline, width=lw)
        elif shape_id == "burst":
            pts = []
            for i in range(28):
                ang = math.pi * 2 * i / 28
                r = S * (0.46 if i % 2 == 0 else 0.30)
                pts.append((c + r * math.cos(ang), c + r * math.sin(ang)))
            d.polygon(pts, fill=fill, outline=outline, width=lw)
        elif shape_id == "heart":
            pts = []
            for i in range(200):
                t = math.pi * 2 * i / 200
                x = 16 * math.sin(t) ** 3
                y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
                pts.append((c + x * S / 38, c - y * S / 38 - S * .04))
            d.polygon(pts, fill=fill, outline=outline, width=lw)
        elif shape_id == "star":
            pts = []
            for i in range(10):
                ang = -math.pi / 2 + math.pi * i / 5
                r = S * (0.46 if i % 2 == 0 else 0.19)
                pts.append((c + r * math.cos(ang), c + r * math.sin(ang)))
            d.polygon(pts, fill=fill, outline=outline, width=lw)
        elif shape_id == "arrow":
            pts = [(S * .06, S * .40), (S * .58, S * .40), (S * .58, S * .22), (S * .94, S * .50),
                   (S * .58, S * .78), (S * .58, S * .60), (S * .06, S * .60)]
            d.polygon(pts, fill=fill, outline=outline, width=lw)
        elif shape_id == "ribbon":
            d.polygon([(S * .02, S * .40), (S * .16, S * .40), (S * .16, S * .64), (S * .02, S * .64), (S * .08, S * .52)], fill=outline)
            d.polygon([(S * .98, S * .40), (S * .84, S * .40), (S * .84, S * .64), (S * .98, S * .64), (S * .92, S * .52)], fill=outline)
            d.rectangle([S * .12, S * .34, S * .88, S * .60], fill=fill, outline=outline, width=lw)
        elif shape_id == "sale_tag":
            pts = [(S * .30, S * .22), (S * .92, S * .22), (S * .92, S * .78), (S * .30, S * .78), (S * .08, S * .50)]
            d.polygon(pts, fill=fill, outline=outline, width=lw)
            d.ellipse([S * .22, S * .45, S * .30, S * .55], fill=(0, 0, 0, 0), outline=outline, width=lw)
        else:
            d.ellipse([S * .1, S * .1, S * .9, S * .9], fill=fill, outline=outline, width=lw)

        return img.resize((size, size), Image.Resampling.LANCZOS)
