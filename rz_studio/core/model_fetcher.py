"""
Local AI Background Removal Model Catalog & Fetcher for RZ Studio.
Stores portable ONNX models inside `rz_studio/assets/models/` so local offline
background removal works reliably on any machine without external cache issues.
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional, Callable, List
import requests


def get_models_dir() -> Path:
    """Return absolute path to `rz_studio/assets/models`, creating it if needed."""
    models_dir = Path(__file__).resolve().parent.parent / "assets" / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    return models_dir


# Verified ONNX model catalog specifically selected for subject, people, hair & shirt clarity
LOCAL_AI_MODELS: Dict[str, Dict[str, Any]] = {
    "hivision_modnet": {
        "filename": "hivision_modnet.onnx",
        "size_mb": 25,
        "title_km": "Hivision MODNet — កាត់មនុស្ស & សក់លម្អិត (25 MB • លឿនសម្រាប់ Low-Spec)",
        "title_en": "Hivision MODNet — ID Portrait & Fine Hair Matting (25 MB • Fast Low-Spec)",
        "url": "https://huggingface.co/TheEeeeLin/HivisionIDPhotos_matting/resolve/main/hivision_modnet.onnx",
        "fallback_urls": [
            "https://huggingface.co/TheEeeeLin/HivisionIDPhotos_matting/resolve/main/modnet_photographic_portrait_matting.onnx",
        ],
        "legacy_names": ["hivision_modnet.onnx", "modnet_photographic_portrait_matting.onnx"],
        "recommended": True,
        "tier": "core",
    },
    "rmbg_1_4": {
        "filename": "rmbg_1_4_quantized.onnx",
        "size_mb": 44,
        "title_km": "BRIA RMBG-1.4 (1024px) — ស្គាល់មនុស្ស អាវ និងផ្ទៃច្បាស់ (44 MB • ល្អបំផុត)",
        "title_en": "BRIA RMBG-1.4 (1024px) — Subject, People & Shirt Expert (44 MB • Best Balance)",
        "url": "https://huggingface.co/briaai/RMBG-1.4/resolve/main/onnx/model_quantized.onnx",
        "fallback_urls": [
            "https://huggingface.co/briaai/RMBG-1.4/resolve/main/onnx/model.onnx",
        ],
        "legacy_names": ["rmbg_1_4_quantized.onnx", "model_quantized.onnx"],
        "recommended": True,
        "tier": "core",
    },
    "birefnet_lite": {
        "filename": "birefnet_general_lite.onnx",
        "size_mb": 214,
        "title_km": "BiRefNet-Lite (1024px) — កាត់សរសៃសក់ និងអាវកម្រិតស្ទូឌីយោ (214 MB)",
        "title_en": "BiRefNet-Lite (1024px) — Studio Hair Strands & Clothing (214 MB)",
        "url": "https://github.com/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx",
        "fallback_urls": [],
        "legacy_names": ["birefnet-general-lite.onnx", "BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx"],
        "recommended": True,
        "tier": "pro",
    },
    "u2net_human_seg": {
        "filename": "u2net_human_seg.onnx",
        "size_mb": 168,
        "title_km": "U2Net Human Seg — ឯកទេសកាត់រូបមនុស្ស (168 MB)",
        "title_en": "U2Net Human Seg — Dedicated Human Subject Segmentation (168 MB)",
        "url": "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx",
        "fallback_urls": [],
        "legacy_names": ["u2net_human_seg.onnx"],
        "recommended": False,
        "tier": "optional",
    },
    "u2net_cloth_seg": {
        "filename": "u2net_cloth_seg.onnx",
        "size_mb": 168,
        "title_km": "U2Net Cloth Seg — ឯកទេសស្គាល់អាវ និងសម្លៀកបំពាក់ (168 MB)",
        "title_en": "U2Net Cloth Seg — Dedicated Shirt & Attire Protection (168 MB)",
        "url": "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_cloth_seg.onnx",
        "fallback_urls": [],
        "legacy_names": ["u2net_cloth_seg.onnx"],
        "recommended": False,
        "tier": "optional",
    },
    "birefnet_portrait": {
        "filename": "birefnet_portrait.onnx",
        "size_mb": 973,
        "title_km": "BiRefNet-Portrait Pro — កំពូល AI កាត់សក់មនុស្ស (973 MB • កុំព្យូទ័រខ្លាំង)",
        "title_en": "BiRefNet-Portrait Pro — Ultimate Hair & Portrait AI (973 MB • High-Spec PC)",
        "url": "https://github.com/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-portrait-epoch_150.onnx",
        "fallback_urls": [],
        "legacy_names": ["birefnet-portrait.onnx", "BiRefNet-portrait-epoch_150.onnx"],
        "recommended": False,
        "tier": "ultra",
    },
    "u2netp": {
        "filename": "u2netp.onnx",
        "size_mb": 5,
        "title_km": "U2NetP Mini — ស្រាលបំផុត (4.7 MB • កុំព្យូទ័រចាស់ខ្លាំង)",
        "title_en": "U2NetP Mini — Ultra-Lightweight Fallback (4.7 MB • Very Old PC)",
        "url": "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx",
        "fallback_urls": [],
        "legacy_names": ["u2netp.onnx"],
        "recommended": False,
        "tier": "legacy",
    },
}


# Selectable Local Engine Modes shown in UI
LOCAL_ENGINE_MODES: List[Dict[str, str]] = [
    {
        "id": "smart_ensemble",
        "title_km": "✨ Auto Smart Portrait (ស្គាល់មនុស្ស + សក់ + អាវ ច្បាស់ល្អបំផុត)",
        "title_en": "✨ Auto Smart Portrait (People + Hair + Shirt Fusion — Recommended)",
    },
    {
        "id": "birefnet_portrait",
        "title_km": "👑 BiRefNet-Portrait Pro (កំពូលសរសៃសក់ • កុំព្យូទ័រខ្លាំង)",
        "title_en": "👑 BiRefNet-Portrait Pro (Ultimate Hair Detail • High-Spec)",
    },
    {
        "id": "birefnet_lite",
        "title_km": "💎 BiRefNet-Lite (1024px • សក់ & អាវកម្រិតស្ទូឌីយោ)",
        "title_en": "💎 BiRefNet-Lite (1024px • Studio Hair & Shirt)",
    },
    {
        "id": "rmbg_1_4",
        "title_km": "🎯 BRIA RMBG-1.4 (1024px • ស្គាល់មនុស្ស & អាវច្បាស់ លឿន)",
        "title_en": "🎯 BRIA RMBG-1.4 (1024px • Crisp Subject & Shirt, Fast)",
    },
    {
        "id": "hivision_modnet",
        "title_km": "⚡ Hivision MODNet (លឿនបំផុតសម្រាប់ Low-Spec • កាត់សក់ស្អាត)",
        "title_en": "⚡ Hivision MODNet (Fastest for Low-Spec • Soft Hair Matting)",
    },
    {
        "id": "u2net_human_seg",
        "title_km": "👤 U2Net Human Seg (ឯកទេសកាត់រូបមនុស្ស)",
        "title_en": "👤 U2Net Human Seg (Human Portrait Specialist)",
    },
    {
        "id": "u2netp",
        "title_km": "🪶 U2NetP Mini (ស្រាលបំផុត 4.7MB)",
        "title_en": "🪶 U2NetP Mini (Ultra-Light 4.7MB)",
    },
]


def resolve_model_path(model_id: str) -> Optional[Path]:
    """
    Find an already-downloaded ONNX model file in:
    1. `rz_studio/assets/models/` (primary portable store)
    2. `~/.rembg/models/<name>/` (rembg v2 store)
    3. `~/.u2net/` (legacy rembg store)
    """
    spec = LOCAL_AI_MODELS.get(model_id)
    if not spec:
        return None

    # 1. Check project assets/models first
    primary = get_models_dir() / spec["filename"]
    if primary.exists() and primary.stat().st_size > 1024 * 100:
        return primary

    # 2. Check legacy rembg/u2net folders safely (ignore permission errors)
    candidate_dirs = []
    try:
        home = Path.home()
        candidate_dirs.extend([
            home / ".rembg" / "models" / model_id.replace("_", "-"),
            home / ".rembg" / "models" / model_id,
            home / ".u2net",
        ])
    except Exception:
        pass

    env_home = os.environ.get("U2NET_HOME") or os.environ.get("REMBG_HOME")
    if env_home:
        candidate_dirs.append(Path(env_home))

    names = [spec["filename"]] + spec.get("legacy_names", [])
    for d in candidate_dirs:
        for fname in names:
            try:
                p = d / fname
                if p.exists() and p.stat().st_size > 1024 * 100:
                    return p
            except Exception:
                continue

    return None


def is_model_downloaded(model_id: str) -> bool:
    """Return True if the model's ONNX file is present locally."""
    return resolve_model_path(model_id) is not None


def get_downloaded_models() -> List[str]:
    """Return list of model IDs currently installed locally."""
    return [mid for mid in LOCAL_AI_MODELS if is_model_downloaded(mid)]


def download_model(
    model_id: str,
    progress_callback: Optional[Callable[[int, float, float], None]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
    timeout: int = 60,
) -> Path:
    """
    Download an ONNX model into `rz_studio/assets/models/` with atomic temp file write.
    progress_callback(percent: int, downloaded_mb: float, total_mb: float)
    """
    spec = LOCAL_AI_MODELS.get(model_id)
    if not spec:
        raise ValueError(f"Unknown AI model id: {model_id}")

    existing = resolve_model_path(model_id)
    if existing is not None:
        if progress_callback:
            mb = existing.stat().st_size / (1024 * 1024)
            progress_callback(100, mb, mb)
        return existing

    target_path = get_models_dir() / spec["filename"]
    tmp_path = target_path.with_suffix(".onnx.tmp")

    urls = [spec["url"]] + spec.get("fallback_urls", [])
    last_error = None

    for url in urls:
        try:
            headers = {"User-Agent": "RZStudio-PhotoEngine/2.0"}
            with requests.get(url, stream=True, timeout=timeout, headers=headers, allow_redirects=True) as resp:
                resp.raise_for_status()
                total_bytes = int(resp.headers.get("content-length", 0))
                total_mb = total_bytes / (1024 * 1024) if total_bytes > 0 else float(spec["size_mb"])

                downloaded = 0
                with open(tmp_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=256 * 1024):
                        if cancel_check and cancel_check():
                            f.close()
                            if tmp_path.exists():
                                tmp_path.unlink(missing_ok=True)
                            raise RuntimeError("Download cancelled by user")
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            if progress_callback:
                                dl_mb = downloaded / (1024 * 1024)
                                pct = int(min(99, (downloaded / total_bytes) * 100)) if total_bytes > 0 else min(99, int((dl_mb / max(1.0, total_mb)) * 100))
                                progress_callback(pct, dl_mb, total_mb)

            if tmp_path.exists() and tmp_path.stat().st_size > 1024 * 100:
                os.replace(str(tmp_path), str(target_path))
                if progress_callback:
                    mb = target_path.stat().st_size / (1024 * 1024)
                    progress_callback(100, mb, mb)
                return target_path
            else:
                raise RuntimeError(f"Downloaded file too small from {url}")
        except Exception as e:
            last_error = e
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except Exception:
                    pass
            if "cancelled" in str(e).lower():
                raise

    raise RuntimeError(f"Failed to download {model_id}: {last_error}")


if __name__ == "__main__":
    import sys

    targets = sys.argv[1:] if len(sys.argv) > 1 else ["hivision_modnet", "rmbg_1_4"]
    for mid in targets:
        print(f"[ModelFetcher] Fetching {mid}...", flush=True)

        def _cb(pct, dl, tot, name=mid):
            if pct in (0, 25, 50, 75, 100) or pct % 20 == 0:
                print(f"  {name}: {pct}% ({dl:.1f}/{tot:.1f} MB)", flush=True)

        p = download_model(mid, progress_callback=_cb)
        print(f"[ModelFetcher] Saved {mid} -> {p} ({p.stat().st_size / (1024*1024):.2f} MB)", flush=True)
