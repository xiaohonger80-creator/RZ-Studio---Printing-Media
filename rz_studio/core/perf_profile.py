"""
Adaptive Hardware Performance Profiler for RZ Studio.
Automatically detects CPU cores and physical RAM to tune RZ Studio smoothly
for BOTH Low-Spec PCs (2-4 cores / 4 GB RAM) and High-Spec PCs (10+ cores / 16+ GB RAM),
while supporting instant live switching between Auto / Low / Balanced / High modes.
"""

from dataclasses import dataclass
import ctypes
import json
import os
from pathlib import Path
from typing import Tuple


VALID_PERF_MODES = ("auto", "low", "balanced", "high")


@dataclass(frozen=True)
class PerfProfile:
    """Concrete runtime tuning parameters for a hardware performance tier."""

    requested_mode: str          # "auto" | "low" | "balanced" | "high"
    effective_tier: str          # "low" | "balanced" | "high"
    cpu_cores: int
    ram_gb: float
    ort_intra_threads: int
    ort_inter_threads: int
    omp_threads: int
    max_cached_sessions: int
    evict_after_cut: bool
    ensemble_dual_model: bool
    preview_size: Tuple[int, int]
    live_debounce_ms: int
    align_debounce_ms: int
    bilateral_scale: float
    outfit_cache_size: int
    fast_drag_resample: bool

    def badge_text(self, lang: str = "km") -> str:
        tier_icons = {"low": "⚡", "balanced": "⚖️", "high": "🚀"}
        icon = tier_icons.get(self.effective_tier, "⚖️")
        if lang == "km":
            tier_names = {
                "low": "Low-Spec (សន្សំ RAM)",
                "balanced": "Balanced (មធ្យម)",
                "high": "High-Spec (លឿនខ្ពស់)",
            }
        else:
            tier_names = {
                "low": "Low-Spec",
                "balanced": "Balanced",
                "high": "High-Spec",
            }
        label = tier_names.get(self.effective_tier, self.effective_tier.title())
        prefix = "Auto: " if self.requested_mode == "auto" else ""
        return f"{icon} {prefix}{label}"

    def tooltip_text(self, lang: str = "km") -> str:
        pw, ph = self.preview_size
        if lang == "km":
            return (
                f"ម៉ូដដំណើរការ: {self.badge_text('km')}\n"
                f"ម៉ាស៊ីន: {self.cpu_cores} CPU Threads • {self.ram_gb:.1f} GB RAM\n"
                f"ONNX Threads: {self.ort_intra_threads} • Preview: {pw}x{ph} px • Debounce: {self.live_debounce_ms}ms\n"
                f"ចុចដើម្បីប្ដូរម៉ូដ (Auto → Low-Spec → Balanced → High-Spec)"
            )
        return (
            f"Performance Mode: {self.badge_text('en')}\n"
            f"Hardware: {self.cpu_cores} CPU Threads • {self.ram_gb:.1f} GB RAM\n"
            f"ONNX Threads: {self.ort_intra_threads} • Preview: {pw}x{ph} px • Debounce: {self.live_debounce_ms}ms\n"
            f"Click to cycle (Auto → Low-Spec → Balanced → High-Spec)"
        )


def detect_hardware_specs() -> Tuple[int, float]:
    """Return (logical_cpu_cores, total_ram_gb) with safe cross-platform fallbacks."""
    cores = max(1, int(os.cpu_count() or 2))
    ram_gb = 8.0

    # Fast zero-dependency Windows physical RAM query
    if os.name == "nt":
        try:
            class _MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = _MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                ram_gb = round(stat.ullTotalPhys / (1024.0 ** 3), 2)
                return cores, ram_gb
        except Exception:
            pass

    # Optional psutil fallback on non-Windows or if ctypes failed
    try:
        import psutil
        ram_gb = round(psutil.virtual_memory().total / (1024.0 ** 3), 2)
    except Exception:
        pass

    return cores, ram_gb


def _resolve_effective_tier(mode: str, cpu_cores: int, ram_gb: float) -> str:
    m = (mode or "auto").strip().lower()
    if m in ("low", "balanced", "high"):
        return m
    # Auto hardware classification
    if cpu_cores <= 4 or ram_gb <= 6.5:
        return "low"
    if cpu_cores >= 10 and ram_gb >= 14.0:
        return "high"
    return "balanced"


def build_perf_profile(requested_mode: str = "auto") -> PerfProfile:
    """Build tuned PerfProfile for requested_mode ('auto' | 'low' | 'balanced' | 'high')."""
    req = (requested_mode or "auto").strip().lower()
    if req not in VALID_PERF_MODES:
        req = "auto"

    cores, ram_gb = detect_hardware_specs()
    tier = _resolve_effective_tier(req, cores, ram_gb)

    if tier == "low":
        threads = min(2, cores)
        return PerfProfile(
            requested_mode=req,
            effective_tier="low",
            cpu_cores=cores,
            ram_gb=ram_gb,
            ort_intra_threads=threads,
            ort_inter_threads=1,
            omp_threads=threads,
            max_cached_sessions=1,
            evict_after_cut=True,
            ensemble_dual_model=False,
            preview_size=(480, 640),
            live_debounce_ms=48,
            align_debounce_ms=220,
            bilateral_scale=0.45,
            outfit_cache_size=4,
            fast_drag_resample=True,
        )

    if tier == "high":
        threads = min(8, max(4, cores // 2))
        return PerfProfile(
            requested_mode=req,
            effective_tier="high",
            cpu_cores=cores,
            ram_gb=ram_gb,
            ort_intra_threads=threads,
            ort_inter_threads=2,
            omp_threads=threads,
            max_cached_sessions=3,
            evict_after_cut=False,
            ensemble_dual_model=True,
            preview_size=(600, 800),
            live_debounce_ms=16,
            align_debounce_ms=95,
            bilateral_scale=0.60,
            outfit_cache_size=16,
            fast_drag_resample=True,
        )

    # Balanced tier (default for mid-range 6-8 core / 8-12GB PCs)
    threads = min(4, max(2, cores // 2))
    return PerfProfile(
        requested_mode=req,
        effective_tier="balanced",
        cpu_cores=cores,
        ram_gb=ram_gb,
        ort_intra_threads=threads,
        ort_inter_threads=1,
        omp_threads=threads,
        max_cached_sessions=2,
        evict_after_cut=False,
        ensemble_dual_model=True,
        preview_size=(600, 800),
        live_debounce_ms=26,
        align_debounce_ms=140,
        bilateral_scale=0.50,
        outfit_cache_size=8,
        fast_drag_resample=True,
    )


def _read_saved_perf_mode_fast() -> str:
    """Lightweight stdlib-only read of config.json before numpy/onnxruntime/PyQt5 load."""
    cfg_path = Path(__file__).resolve().parent.parent / "config.json"
    if cfg_path.exists():
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                mode = str(data.get("performance_mode", "auto")).strip().lower()
                if mode in VALID_PERF_MODES:
                    return mode
        except Exception:
            pass
    return "auto"


_ACTIVE_PROFILE: PerfProfile = build_perf_profile(_read_saved_perf_mode_fast())


def configure_runtime_env() -> PerfProfile:
    """
    Call at the very top of run.py / rz_studio/main.py BEFORE importing numpy/onnxruntime/cv2.
    Dynamically configures thread pool environment variables for Low, Balanced, or High PCs.
    """
    global _ACTIVE_PROFILE
    _ACTIVE_PROFILE = build_perf_profile(_read_saved_perf_mode_fast())
    t_str = str(_ACTIVE_PROFILE.omp_threads)
    os.environ["OMP_NUM_THREADS"] = t_str
    os.environ["OPENBLAS_NUM_THREADS"] = t_str
    os.environ["MKL_NUM_THREADS"] = t_str
    os.environ["VECLIB_MAXIMUM_THREADS"] = t_str
    os.environ["NUMEXPR_NUM_THREADS"] = t_str
    os.environ["ORT_LOG_LEVEL"] = "3"
    return _ACTIVE_PROFILE


def get_active_perf_profile() -> PerfProfile:
    """Return the active runtime PerfProfile."""
    return _ACTIVE_PROFILE


def set_active_perf_mode(mode: str) -> PerfProfile:
    """Switch active runtime PerfProfile live and tune OpenCV thread pool."""
    global _ACTIVE_PROFILE
    _ACTIVE_PROFILE = build_perf_profile(mode)
    try:
        import cv2
        cv2.setNumThreads(_ACTIVE_PROFILE.omp_threads)
    except Exception:
        pass
    return _ACTIVE_PROFILE


def next_perf_mode(current_mode: str) -> str:
    """Cycle performance modes: auto -> low -> balanced -> high -> auto."""
    cur = (current_mode or "auto").strip().lower()
    try:
        idx = VALID_PERF_MODES.index(cur)
        return VALID_PERF_MODES[(idx + 1) % len(VALID_PERF_MODES)]
    except ValueError:
        return "auto"
