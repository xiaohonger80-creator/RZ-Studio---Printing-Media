"""
Shared 100% Offline Computational Engines:
- Chroma-Key & Magic Wand Color Range Segmenter (OpenCV)
- Offline Photo Super-Resolution, Denoising & Passport Sharpening (Lanczos4 + CLAHE + Unsharp)
- Auto Levels & Gray-World White Balance Corrector
- Prepress DPI & Color Quality Evaluator
"""

import math
from typing import Tuple, Optional, Dict, Any
import numpy as np
import cv2
from PIL import Image, ImageOps, ImageEnhance


class OfflineChromaMagicWand:
    """100% Offline color-key and magic-wand background remover."""

    @staticmethod
    def remove_by_chroma_key(
        pil_img: Image.Image,
        target_color: Tuple[int, int, int] = (45, 95, 175),  # Studio Blue
        tolerance: int = 40,
        softness: int = 15,
    ) -> Image.Image:
        """
        Extract subject by chroma-keying out target background color.
        Works 100% offline without any neural network or internet connection.
        """
        rgba = pil_img.convert("RGBA")
        rgb = np.array(rgba.convert("RGB")).astype(np.float32)

        tr, tg, tb = target_color
        # Color distance in RGB Euclidean space
        dist = np.sqrt(
            (rgb[:, :, 0] - tr) ** 2 +
            (rgb[:, :, 1] - tg) ** 2 +
            (rgb[:, :, 2] - tb) ** 2
        )

        # Smooth alpha feathering
        low_t = max(0.0, float(tolerance - softness))
        high_t = float(tolerance + softness)

        alpha = np.clip((dist - low_t) / max(1.0, high_t - low_t), 0.0, 1.0)
        # Apply morphological anti-aliasing
        alpha_u8 = (alpha * 255).astype(np.uint8)
        alpha_u8 = cv2.GaussianBlur(alpha_u8, (5, 5), 0)

        res = np.array(rgba)
        res[:, :, 3] = alpha_u8
        return Image.fromarray(res)

    @staticmethod
    def magic_wand_cutout(
        pil_img: Image.Image,
        seed_point: Tuple[int, int],
        tolerance: int = 35,
    ) -> Image.Image:
        """Flood-fill segmentation starting from clicked background seed coordinate."""
        rgba = pil_img.convert("RGBA")
        bgr = cv2.cvtColor(np.array(rgba), cv2.COLOR_RGBA2BGR)
        h, w = bgr.shape[:2]

        mask = np.zeros((h + 2, w + 2), np.uint8)
        flags = 4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY
        cv2.floodFill(bgr, mask, seed_point, 0, (tolerance, tolerance, tolerance), (tolerance, tolerance, tolerance), flags)

        flood_mask = mask[1 : h + 1, 1 : w + 1]
        fg_mask = cv2.bitwise_not(flood_mask)
        fg_mask = cv2.GaussianBlur(fg_mask, (5, 5), 0)

        res = np.array(rgba)
        res[:, :, 3] = fg_mask
        return Image.fromarray(res)


class OfflinePhotoEnhancer:
    """100% Offline image super-resolution, denoiser, and crisp passport sharpening."""

    @staticmethod
    def upscale_and_sharpen(
        pil_img: Image.Image,
        scale: float = 2.0,
        denoise_strength: int = 10,
        unsharp_strength: float = 1.4,
    ) -> Image.Image:
        """
        High-fidelity offline upscaling for blurry Telegram/Messenger photos.
        Combines Lanczos-4 subpixel interpolation, Bilateral/FastNlMeans edge-preserving
        denoising, CLAHE local contrast, and Unsharp Masking.
        """
        w, h = pil_img.size
        nw, nh = int(w * scale), int(h * scale)

        # 1. High-order Lanczos4 interpolation
        upscaled = pil_img.resize((nw, nh), Image.Resampling.LANCZOS)
        bgr = cv2.cvtColor(np.array(upscaled.convert("RGB")), cv2.COLOR_RGB2BGR)

        # 2. Edge-preserving Denoising
        if denoise_strength > 0:
            bgr = cv2.fastNlMeansDenoisingColored(bgr, None, denoise_strength, denoise_strength, 7, 21)

        # 3. CLAHE Local Contrast Enhancement on Luminance
        lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        lab = cv2.merge((l, a, b))
        bgr = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

        # 4. Unsharp Masking for razor-sharp eyes and hairline
        if unsharp_strength > 0:
            gaussian = cv2.GaussianBlur(bgr, (0, 0), 2.0)
            bgr = cv2.addWeighted(bgr, 1.0 + unsharp_strength, gaussian, -unsharp_strength, 0)

        res_rgb = cv2.cvtColor(np.clip(bgr, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)
        if pil_img.mode == "RGBA":
            alpha = pil_img.split()[3].resize((nw, nh), Image.Resampling.LANCZOS)
            res = Image.fromarray(res_rgb).convert("RGBA")
            res.putalpha(alpha)
            return res
        return Image.fromarray(res_rgb)


class PrepressQualityInspector:
    """Prepress color correction and print resolution analyzer."""

    @staticmethod
    def auto_white_balance_and_levels(pil_img: Image.Image) -> Image.Image:
        """
        Gray-World assumption auto white-balance and auto histogram stretching.
        Corrects yellowish indoor lighting common in client phone photos.
        """
        bgr = cv2.cvtColor(np.array(pil_img.convert("RGB")), cv2.COLOR_RGB2BGR).astype(np.float32)
        # Gray world average
        avg_b = np.mean(bgr[:, :, 0])
        avg_g = np.mean(bgr[:, :, 1])
        avg_r = np.mean(bgr[:, :, 2])
        avg_gray = (avg_b + avg_g + avg_r) / 3.0

        if avg_b > 0 and avg_g > 0 and avg_r > 0:
            bgr[:, :, 0] = np.clip(bgr[:, :, 0] * (avg_gray / avg_b), 0, 255)
            bgr[:, :, 1] = np.clip(bgr[:, :, 1] * (avg_gray / avg_g), 0, 255)
            bgr[:, :, 2] = np.clip(bgr[:, :, 2] * (avg_gray / avg_r), 0, 255)

        out_rgb = cv2.cvtColor(bgr.astype(np.uint8), cv2.COLOR_BGR2RGB)
        # Auto contrast/levels
        corrected = ImageOps.autocontrast(Image.fromarray(out_rgb), cutoff=1)
        if pil_img.mode == "RGBA":
            res = corrected.convert("RGBA")
            res.putalpha(pil_img.split()[3])
            return res
        return corrected

    @staticmethod
    def evaluate_dpi(
        img_px_w: int,
        img_px_h: int,
        target_w_mm: float,
        target_h_mm: float,
    ) -> Dict[str, Any]:
        """
        Compute effective print DPI at target physical size (mm).
        Returns status: optimal (>=300 DPI), acceptable (200-299 DPI), or poor (<200 DPI).
        """
        if target_w_mm <= 0 or target_h_mm <= 0:
            return {"dpi_x": 300, "dpi_y": 300, "status": "optimal", "color": "#10B981"}

        target_w_in = target_w_mm / 25.4
        target_h_in = target_h_mm / 25.4

        dpi_x = int(round(img_px_w / target_w_in))
        dpi_y = int(round(img_px_h / target_h_in))
        effective_dpi = min(dpi_x, dpi_y)

        if effective_dpi >= 300:
            status = "optimal"
            color = "#10B981"  # Emerald green
            msg_en = f"Optimal Print Quality: {effective_dpi} DPI"
            msg_km = f"គុណភាពបោះពុម្ពច្បាស់ល្អ: {effective_dpi} DPI"
        elif effective_dpi >= 200:
            status = "acceptable"
            color = "#F59E0B"  # Amber
            msg_en = f"Acceptable Quality: {effective_dpi} DPI (Standard)"
            msg_km = f"គុណភាពមធ្យម: {effective_dpi} DPI"
        else:
            status = "poor"
            color = "#EF4444"  # Red
            msg_en = f"Low Quality: {effective_dpi} DPI (Upscaling recommended)"
            msg_km = f"កម្រិតព្រាលទាប: {effective_dpi} DPI (គួរប្រើពង្រីករូប)"

        return {
            "effective_dpi": effective_dpi,
            "dpi_x": dpi_x,
            "dpi_y": dpi_y,
            "status": status,
            "color": color,
            "msg_en": msg_en,
            "msg_km": msg_km,
        }
