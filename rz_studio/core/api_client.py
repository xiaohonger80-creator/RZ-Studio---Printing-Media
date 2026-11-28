"""
Universal Cloud AI & Online Background Removal API Client for RZ Studio.
Supports ALL major Online AI Remove-BG providers with portrait/people/hair/shirt accuracy:
  1. Remove.bg API (type=person, type_level=2, semitransparency=true)
  2. PhotoRoom API (Pro portrait/hair/shirt segmentation)
  3. Clipdrop API (Stability AI background removal)
  4. Google Gemini API (Image editing chroma-key portrait isolation + optical spill removal)
  5. withoutBG API (High-precision alpha channel matting)
  6. HuggingFace Inference API (Cloud BRIA RMBG-1.4 / BiRefNet-Portrait)
  7. Custom Endpoint API (Self-hosted / FastAPI / OpenAI-compatible)
  8. Auto Hybrid Mode (Online First -> Automatic Local AI Fallback when offline)
"""

import io
import base64
from typing import Optional, Tuple, Dict, Any
import numpy as np
import cv2
from PIL import Image
import requests

from rz_studio.core.config_manager import config_manager
from rz_studio.core.ai_bg_engine import localized_guided_filter, decontaminate_foreground_fast


# Track last online status/error for clear UI feedback
LAST_AI_STATUS: Dict[str, Any] = {
    "provider": "local",
    "success": True,
    "message": "Local AI Ready",
}


def _set_status(provider: str, success: bool, message: str):
    LAST_AI_STATUS["provider"] = provider
    LAST_AI_STATUS["success"] = success
    LAST_AI_STATUS["message"] = message


def _pil_to_png_bytes(pil_img: Image.Image) -> bytes:
    buf = io.BytesIO()
    pil_img.convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


def _align_cutout_size(cutout: Image.Image, target_size: Tuple[int, int]) -> Image.Image:
    cutout = cutout.convert("RGBA")
    if cutout.size != target_size:
        cutout = cutout.resize(target_size, Image.Resampling.LANCZOS)
    return cutout


# =============================================================================
# 1. Remove.bg API (People, Hair & Shirt Specialized)
# =============================================================================
def remove_bg_cloud_api(pil_img: Image.Image, api_key: str) -> Optional[Image.Image]:
    """Call official Remove.bg API optimized for human portraits, hair & clothing."""
    if not api_key:
        return None
    try:
        png_bytes = _pil_to_png_bytes(pil_img)
        response = requests.post(
            "https://api.remove.bg/v1.0/removebg",
            files={"image_file": ("portrait.png", io.BytesIO(png_bytes), "image/png")},
            data={
                "size": "auto",
                "type": "person",
                "type_level": "2",
                "format": "png",
                "semitransparency": "true",
            },
            headers={"X-Api-Key": api_key},
            timeout=30,
        )
        if response.status_code == 200:
            res = _align_cutout_size(Image.open(io.BytesIO(response.content)), pil_img.size)
            _set_status("remove_bg", True, "☁️ Remove.bg API (Person + Hair + Shirt)")
            return res
        err_msg = f"Remove.bg HTTP {response.status_code}: {response.text[:160]}"
        print(f"[Remove.bg API Error] {err_msg}")
        _set_status("remove_bg", False, err_msg)
        return None
    except Exception as e:
        print(f"[Remove.bg API Exception] {e}")
        _set_status("remove_bg", False, f"Remove.bg offline/error: {e}")
        return None


# =============================================================================
# 2. PhotoRoom API (Pro Studio Subject, Hair & Clothing Segment)
# =============================================================================
def photoroom_cloud_api(pil_img: Image.Image, api_key: str) -> Optional[Image.Image]:
    """Call PhotoRoom Segment API (industry-leading portrait hair & shirt matting)."""
    if not api_key:
        return None
    try:
        png_bytes = _pil_to_png_bytes(pil_img)
        response = requests.post(
            "https://sdk.photoroom.com/v1/segment",
            files={"image_file": ("portrait.png", io.BytesIO(png_bytes), "image/png")},
            data={"format": "png", "channels": "rgba"},
            headers={"x-api-key": api_key},
            timeout=30,
        )
        if response.status_code == 200:
            res = _align_cutout_size(Image.open(io.BytesIO(response.content)), pil_img.size)
            _set_status("photoroom", True, "☁️ PhotoRoom API (Pro Studio Portrait)")
            return res
        err_msg = f"PhotoRoom HTTP {response.status_code}: {response.text[:160]}"
        print(f"[PhotoRoom API Error] {err_msg}")
        _set_status("photoroom", False, err_msg)
        return None
    except Exception as e:
        print(f"[PhotoRoom API Exception] {e}")
        _set_status("photoroom", False, f"PhotoRoom offline/error: {e}")
        return None


# =============================================================================
# 3. Clipdrop API (Stability AI)
# =============================================================================
def clipdrop_cloud_api(pil_img: Image.Image, api_key: str) -> Optional[Image.Image]:
    """Call Clipdrop remove-background API."""
    if not api_key:
        return None
    try:
        png_bytes = _pil_to_png_bytes(pil_img)
        response = requests.post(
            "https://clipdrop-api.co/remove-background/v1",
            files={"image_file": ("portrait.png", io.BytesIO(png_bytes), "image/png")},
            headers={"x-api-key": api_key},
            timeout=30,
        )
        if response.status_code == 200:
            res = _align_cutout_size(Image.open(io.BytesIO(response.content)), pil_img.size)
            _set_status("clipdrop", True, "☁️ Clipdrop API (Portrait Cutout)")
            return res
        err_msg = f"Clipdrop HTTP {response.status_code}: {response.text[:160]}"
        print(f"[Clipdrop API Error] {err_msg}")
        _set_status("clipdrop", False, err_msg)
        return None
    except Exception as e:
        print(f"[Clipdrop API Exception] {e}")
        _set_status("clipdrop", False, f"Clipdrop offline/error: {e}")
        return None


# =============================================================================
# 4. withoutBG API (High-Precision Alpha Channel Matting)
# =============================================================================
def withoutbg_cloud_api(pil_img: Image.Image, api_key: str) -> Optional[Image.Image]:
    """Call withoutBG alpha-channel API and apply optical foreground color decontamination."""
    if not api_key:
        return None
    try:
        png_bytes = _pil_to_png_bytes(pil_img)
        response = requests.post(
            "https://api.withoutbg.com/v1.0/alpha-channel",
            files={"file": ("portrait.png", io.BytesIO(png_bytes), "image/png")},
            headers={"X-API-Key": api_key},
            timeout=35,
        )
        if response.status_code == 200:
            mask = Image.open(io.BytesIO(response.content)).convert("L")
            if mask.size != pil_img.size:
                mask = mask.resize(pil_img.size, Image.Resampling.LANCZOS)
            alpha = np.asarray(mask, dtype=np.float32) / 255.0
            rgb = np.asarray(pil_img.convert("RGB"), dtype=np.uint8)
            clean_fg = decontaminate_foreground_fast(rgb, alpha)
            out_rgba = np.dstack([clean_fg, (alpha * 255.0).astype(np.uint8)])
            _set_status("withoutbg", True, "☁️ withoutBG API (Alpha Matting)")
            return Image.fromarray(out_rgba)
        err_msg = f"withoutBG HTTP {response.status_code}: {response.text[:160]}"
        print(f"[withoutBG API Error] {err_msg}")
        _set_status("withoutbg", False, err_msg)
        return None
    except Exception as e:
        print(f"[withoutBG API Exception] {e}")
        _set_status("withoutbg", False, f"withoutBG offline/error: {e}")
        return None


# =============================================================================
# 5. HuggingFace Inference API (Cloud BRIA RMBG-1.4 / BiRefNet-Portrait)
# =============================================================================
def huggingface_cloud_api(
    pil_img: Image.Image,
    api_key: str,
    model_id: str = "briaai/RMBG-1.4",
) -> Optional[Image.Image]:
    """Call HuggingFace Inference API for cloud RMBG / BiRefNet background removal."""
    if not api_key:
        return None
    model_id = (model_id or "briaai/RMBG-1.4").strip()
    urls = [
        f"https://router.huggingface.co/hf-inference/models/{model_id}",
        f"https://api-inference.huggingface.co/models/{model_id}",
    ]
    png_bytes = _pil_to_png_bytes(pil_img)
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "image/png",
    }
    last_err = ""
    for url in urls:
        try:
            response = requests.post(url, data=png_bytes, headers=headers, timeout=45)
            if response.status_code == 200 and response.headers.get("content-type", "").startswith("image/"):
                out_img = Image.open(io.BytesIO(response.content))
                if out_img.mode == "L":
                    # Mask-only response -> combine cleanly with original RGB + decontamination
                    if out_img.size != pil_img.size:
                        out_img = out_img.resize(pil_img.size, Image.Resampling.LANCZOS)
                    alpha = np.asarray(out_img, dtype=np.float32) / 255.0
                    rgb = np.asarray(pil_img.convert("RGB"), dtype=np.uint8)
                    clean_fg = decontaminate_foreground_fast(rgb, alpha)
                    out_rgba = np.dstack([clean_fg, (alpha * 255.0).astype(np.uint8)])
                    _set_status("huggingface", True, f"☁️ HuggingFace ({model_id})")
                    return Image.fromarray(out_rgba)
                res = _align_cutout_size(out_img, pil_img.size)
                _set_status("huggingface", True, f"☁️ HuggingFace ({model_id})")
                return res
            last_err = f"HF HTTP {response.status_code}: {response.text[:140]}"
        except Exception as e:
            last_err = str(e)
    print(f"[HuggingFace API Error] {last_err}")
    _set_status("huggingface", False, f"HuggingFace error: {last_err}")
    return None


# =============================================================================
# 6. Google Gemini API (Portrait Subject/Hair/Shirt Isolation via Chroma Extraction)
# =============================================================================
def _extract_alpha_from_chroma_green(
    orig_rgb: np.ndarray,
    chroma_rgb: np.ndarray,
) -> np.ndarray:
    """
    Extract crisp alpha matte from Gemini's neon-green (#00FF00) isolated portrait,
    then refine hair boundaries using the ORIGINAL photo's luminance guide so the
    person's real identity, fine hair, and shirt texture stay 100% authentic.
    """
    hsv = cv2.cvtColor(chroma_rgb, cv2.COLOR_RGB2HSV)
    h_ch, s_ch, v_ch = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

    # Detect neon chroma green backdrop (H around 40-85 in OpenCV 0-179 scale, high S & V)
    r = chroma_rgb[:, :, 0].astype(np.float32)
    g = chroma_rgb[:, :, 1].astype(np.float32)
    b = chroma_rgb[:, :, 2].astype(np.float32)

    green_excess = g - np.maximum(r, b)
    is_green_hsv = (h_ch >= 38) & (h_ch <= 86) & (s_ch >= 75) & (v_ch >= 75)

    # Continuous greenness score -> inverted to foreground alpha
    green_prob = np.clip((green_excess - 25.0) / 110.0, 0.0, 1.0)
    green_prob = np.where(is_green_hsv, np.maximum(green_prob, 0.75), green_prob * 0.5)
    alpha = np.clip(1.0 - green_prob, 0.0, 1.0).astype(np.float32)

    # Snap hair/shirt boundaries to original image edges via Localized Guided Filter
    gray_orig = cv2.cvtColor(orig_rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    alpha = localized_guided_filter(gray_orig, alpha, radius=3, eps=1e-4)
    return alpha


def gemini_cloud_api(pil_img: Image.Image, api_key: str, prompt: str = "") -> Optional[Image.Image]:
    """
    Call Google Gemini Image Editing API to isolate the human subject (people, hair, shirt)
    onto a solid pure chroma-key green background, then extract a razor-sharp alpha matte
    composited with the ORIGINAL portrait's authentic RGB pixels.
    """
    if not api_key:
        return None

    buf = io.BytesIO()
    pil_img.convert("RGB").save(buf, format="JPEG", quality=92)
    img_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")

    edit_prompt = prompt or (
        "Segment the person in this portrait accurately: preserve the entire human subject, "
        "face, ears, every single fine hair strand, neck, and full shirt/collar/suit/clothing "
        "100% intact and unchanged. Replace ONLY the background with a flat, uniform, solid "
        "pure bright neon green (#00FF00) with zero shadows or gradients. Do not alter the person."
    )

    candidate_models = [
        "gemini-2.5-flash-image",
        "gemini-2.0-flash-exp-image-generation",
    ]
    last_err = ""

    for model_name in candidate_models:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": edit_prompt},
                            {"inline_data": {"mime_type": "image/jpeg", "data": img_b64}},
                        ]
                    }
                ],
                "generationConfig": {
                    "responseModalities": ["IMAGE", "TEXT"],
                },
            }
            response = requests.post(url, json=payload, timeout=45)
            if response.status_code != 200:
                last_err = f"Gemini ({model_name}) HTTP {response.status_code}: {response.text[:140]}"
                continue

            data = response.json()
            candidates = data.get("candidates", [])
            for cand in candidates:
                parts = cand.get("content", {}).get("parts", [])
                for part in parts:
                    inline = part.get("inlineData") or part.get("inline_data")
                    if inline and inline.get("data"):
                        raw_bytes = base64.b64decode(inline["data"])
                        gen_img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
                        if gen_img.size != pil_img.size:
                            gen_img = gen_img.resize(pil_img.size, Image.Resampling.LANCZOS)

                        orig_rgb = np.asarray(pil_img.convert("RGB"), dtype=np.uint8)
                        chroma_rgb = np.asarray(gen_img, dtype=np.uint8)
                        alpha = _extract_alpha_from_chroma_green(orig_rgb, chroma_rgb)

                        # Sanity check: ensure valid foreground/background separation (5%..95% fg)
                        fg_ratio = float(np.mean(alpha > 0.5))
                        if 0.05 < fg_ratio < 0.96:
                            clean_fg = decontaminate_foreground_fast(orig_rgb, alpha)
                            out_rgba = np.dstack([clean_fg, (alpha * 255.0).astype(np.uint8)])
                            _set_status("gemini", True, f"☁️ Google Gemini API ({model_name})")
                            return Image.fromarray(out_rgba)
            last_err = f"Gemini ({model_name}) returned no usable segmented image."
        except Exception as e:
            last_err = str(e)

    print(f"[Gemini API Warning] {last_err}")
    _set_status("gemini", False, f"Gemini error: {last_err}")
    return None


# =============================================================================
# 7. Custom Cloud / Self-Hosted Endpoint API
# =============================================================================
def custom_cloud_api(pil_img: Image.Image, endpoint: str, api_key: str) -> Optional[Image.Image]:
    """Call user-configured custom AI cutout endpoint (handles PNG bytes or JSON base64)."""
    if not endpoint:
        return None
    try:
        png_bytes = _pil_to_png_bytes(pil_img)
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
            headers["X-Api-Key"] = api_key

        # Try standard multipart field 'image_file' first, fallback to 'file'
        for field_name in ("image_file", "file"):
            response = requests.post(
                endpoint,
                files={field_name: ("portrait.png", io.BytesIO(png_bytes), "image/png")},
                headers=headers,
                timeout=35,
            )
            if response.status_code == 200:
                ctype = response.headers.get("content-type", "").lower()
                if "json" in ctype:
                    js = response.json()
                    b64_img = js.get("image") or js.get("data") or js.get("result_b64")
                    if isinstance(b64_img, str):
                        if "," in b64_img:
                            b64_img = b64_img.split(",", 1)[1]
                        res = _align_cutout_size(Image.open(io.BytesIO(base64.b64decode(b64_img))), pil_img.size)
                        _set_status("custom", True, "☁️ Custom AI Endpoint")
                        return res
                else:
                    res = _align_cutout_size(Image.open(io.BytesIO(response.content)), pil_img.size)
                    _set_status("custom", True, "☁️ Custom AI Endpoint")
                    return res
            elif response.status_code not in (400, 422):
                break
        _set_status("custom", False, f"Custom endpoint HTTP {response.status_code}")
        return None
    except Exception as e:
        print(f"[Custom API Exception] {e}")
        _set_status("custom", False, f"Custom API error: {e}")
        return None


# =============================================================================
# Universal Dispatcher (Online + Auto Hybrid + Local Fallback)
# =============================================================================
def _run_specific_provider(provider: str, pil_img: Image.Image) -> Optional[Image.Image]:
    if provider == "remove_bg":
        key = config_manager.get_api_key("remove_bg")
        return remove_bg_cloud_api(pil_img, key) if key else None

    if provider == "photoroom":
        key = config_manager.get_api_key("photoroom")
        return photoroom_cloud_api(pil_img, key) if key else None

    if provider == "clipdrop":
        key = config_manager.get_api_key("clipdrop")
        return clipdrop_cloud_api(pil_img, key) if key else None

    if provider == "withoutbg":
        key = config_manager.get_api_key("withoutbg")
        return withoutbg_cloud_api(pil_img, key) if key else None

    if provider == "huggingface":
        key = config_manager.get_api_key("huggingface")
        model_id = config_manager.get("huggingface_model", "briaai/RMBG-1.4")
        return huggingface_cloud_api(pil_img, key, model_id=model_id) if key else None

    if provider == "gemini":
        key = config_manager.get_api_key("gemini")
        return gemini_cloud_api(pil_img, key) if key else None

    if provider == "custom":
        endpoint = config_manager.get("custom_api_endpoint", "")
        key = config_manager.get_api_key("custom")
        return custom_cloud_api(pil_img, endpoint, key) if endpoint else None

    return None


def run_ai_background_cut(pil_img: Image.Image) -> Optional[Image.Image]:
    """
    Dispatcher: checks configured AI provider and executes the appropriate online engine.
    - If provider == "local": immediately returns None so local pure-ONNX engine runs offline.
    - If provider == "auto_hybrid": tries configured online providers in quality order;
      falls back gracefully to Local AI when offline or no key is valid.
    - Otherwise calls the selected online provider and falls back to Local AI on error
      if `online_fallback_to_local` is enabled.
    """
    provider = config_manager.active_ai_provider

    if provider == "local":
        _set_status("local", True, "⚡ Local AI Engine (Offline)")
        return None

    if provider == "auto_hybrid":
        online_order = ("remove_bg", "photoroom", "clipdrop", "withoutbg", "huggingface", "gemini", "custom")
        for prov in online_order:
            has_cred = (
                bool(config_manager.get("custom_api_endpoint", ""))
                if prov == "custom"
                else bool(config_manager.get_api_key(prov))
            )
            if has_cred:
                res = _run_specific_provider(prov, pil_img)
                if res is not None:
                    return res
        _set_status("local", True, "⚡ Auto Hybrid → Local AI Fallback")
        return None

    # Specific online provider selected
    res = _run_specific_provider(provider, pil_img)
    if res is not None:
        return res

    # If failed and fallback is enabled, returning None cleanly triggers Local AI engine
    if config_manager.online_fallback_to_local:
        print(f"[AI API] Provider '{provider}' unavailable ({LAST_AI_STATUS['message']}). Falling back to Local AI.")
    return None


# =============================================================================
# Connection Testing Helpers for UI Dialog
# =============================================================================
def test_provider_connection(provider: str, api_key: str = "", extra: str = "") -> Tuple[bool, str]:
    """Verify API key validity / account status for any supported online provider."""
    try:
        if provider == "remove_bg":
            if not api_key:
                return False, "សូមបញ្ចូល Remove.bg API Key សិន!"
            r = requests.get("https://api.remove.bg/v1.0/account", headers={"X-Api-Key": api_key}, timeout=10)
            if r.status_code == 200:
                credits = r.json().get("data", {}).get("attributes", {}).get("credits", {}).get("total", 0)
                return True, f"✅ Remove.bg API ដំណើរការជោគជ័យ!\nCredits គណនី: {credits}"
            return False, f"❌ Remove.bg API Key មិនត្រឹមត្រូវ (HTTP {r.status_code})"

        if provider == "photoroom":
            if not api_key:
                return False, "សូមបញ្ចូល PhotoRoom API Key សិន!"
            r = requests.get("https://sdk.photoroom.com/v1/account", headers={"x-api-key": api_key}, timeout=10)
            if r.status_code in (200, 405):
                return True, "✅ PhotoRoom API Key ដំណើរការជោគជ័យ!"
            if r.status_code in (401, 403):
                return False, f"❌ PhotoRoom API Key មិនត្រឹមត្រូវ (HTTP {r.status_code})"
            return True, f"✅ តភ្ជាប់ PhotoRoom បានជោគជ័យ (HTTP {r.status_code})"

        if provider == "clipdrop":
            if not api_key:
                return False, "សូមបញ្ចូល Clipdrop API Key សិន!"
            # Clipdrop validates API key header on POST without image (400 = key accepted, 401/403 = bad key)
            r = requests.post("https://clipdrop-api.co/remove-background/v1", headers={"x-api-key": api_key}, timeout=10)
            if r.status_code in (400, 422):
                return True, "✅ Clipdrop API Key ត្រឹមត្រូវ និងរួចរាល់សម្រាប់ប្រើប្រាស់!"
            if r.status_code in (401, 403):
                return False, f"❌ Clipdrop API Key មិនត្រឹមត្រូវ (HTTP {r.status_code})"
            return False, f"Clipdrop status HTTP {r.status_code}: {r.text[:100]}"

        if provider == "gemini":
            if not api_key:
                return False, "សូមបញ្ចូល Google Gemini API Key សិន!"
            r = requests.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}", timeout=10)
            if r.status_code == 200:
                return True, "✅ Google Gemini API Key ដំណើរការជោគជ័យ!"
            return False, f"❌ Gemini API Key មិនត្រឹមត្រូវ (HTTP {r.status_code})"

        if provider == "withoutbg":
            if not api_key:
                return False, "សូមបញ្ចូល withoutBG API Key សិន!"
            r = requests.post("https://api.withoutbg.com/v1.0/alpha-channel", headers={"X-API-Key": api_key}, timeout=10)
            if r.status_code in (400, 422):
                return True, "✅ withoutBG API Key ត្រឹមត្រូវ!"
            if r.status_code in (401, 403):
                return False, f"❌ withoutBG API Key មិនត្រឹមត្រូវ (HTTP {r.status_code})"
            return False, f"withoutBG HTTP {r.status_code}"

        if provider == "huggingface":
            if not api_key:
                return False, "សូមបញ្ចូល HuggingFace Token (hf_...) សិន!"
            r = requests.get("https://huggingface.co/api/whoami-v2", headers={"Authorization": f"Bearer {api_key}"}, timeout=10)
            if r.status_code == 200:
                user = r.json().get("name", "User")
                return True, f"✅ HuggingFace Token ដំណើរការជោគជ័យ! Account: {user}"
            return False, f"❌ HuggingFace Token មិនត្រឹមត្រូវ (HTTP {r.status_code})"

        if provider == "custom":
            if not extra:
                return False, "សូមបញ្ចូល Custom Endpoint URL សិន!"
            r = requests.head(extra, timeout=10, allow_redirects=True)
            return True, f"✅ តភ្ជាប់ Custom Endpoint បានជោគជ័យ (HTTP {r.status_code})"

        return True, "✅ Local AI Engine ដំណើរការ Offline 100% ដោយឥតគិតថ្លៃ!"
    except Exception as e:
        return False, f"❌ កំហុសក្នុងការតភ្ជាប់ (Offline ឬគ្មានអ៊ីនធឺណិត): {e}"
