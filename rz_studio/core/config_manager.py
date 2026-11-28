"""
Configuration & API Key Manager for RZ Studio.
Stores settings, Local AI model choices, and Cloud API keys locally in config.json.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any

CONFIG_FILE = Path(__file__).resolve().parent.parent / "config.json"

DEFAULT_CONFIG: Dict[str, Any] = {
    # Active AI Remove BG Provider:
    # "auto_hybrid" | "local" | "remove_bg" | "photoroom" | "clipdrop" |
    # "gemini" | "withoutbg" | "huggingface" | "custom"
    "active_ai_provider": "local",
    # Local AI Engine Mode:
    # "smart_ensemble" | "birefnet_lite" | "birefnet_portrait" |
    # "rmbg_1_4" | "hivision_modnet" | "u2net_human_seg" | "u2netp"
    "local_ai_model": "smart_ensemble",
    "hair_matting_enabled": True,
    "shirt_protect_enabled": True,
    "online_fallback_to_local": True,
    # Online Cloud AI API Credentials
    "gemini_api_key": "",
    "remove_bg_api_key": "",
    "photoroom_api_key": "",
    "clipdrop_api_key": "",
    "withoutbg_api_key": "",
    "huggingface_api_key": "",
    "huggingface_model": "briaai/RMBG-1.4",
    "custom_api_endpoint": "",
    "custom_api_key": "",
    # Print Defaults
    "default_dpi": 300,
    "cut_lines_enabled": True,
    "white_border_enabled": True,
    # Adaptive Performance Mode: "auto" | "low" | "balanced" | "high"
    "performance_mode": "auto",
}

PROVIDER_KEY_MAP: Dict[str, str] = {
    "gemini": "gemini_api_key",
    "remove_bg": "remove_bg_api_key",
    "photoroom": "photoroom_api_key",
    "clipdrop": "clipdrop_api_key",
    "withoutbg": "withoutbg_api_key",
    "huggingface": "huggingface_api_key",
    "custom": "custom_api_key",
}

PROVIDER_ENV_MAP: Dict[str, tuple] = {
    "gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    "remove_bg": ("REMOVE_BG_API_KEY",),
    "photoroom": ("PHOTOROOM_API_KEY",),
    "clipdrop": ("CLIPDROP_API_KEY",),
    "withoutbg": ("WITHOUTBG_API_KEY",),
    "huggingface": ("HUGGINGFACE_API_KEY", "HF_TOKEN"),
    "custom": ("CUSTOM_AI_API_KEY",),
}


class ConfigManager:
    """Manages application persistent configuration and API credentials."""

    def __init__(self):
        self.config_path = CONFIG_FILE
        self._config = self._load()

    def _load(self) -> Dict[str, Any]:
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    cfg = DEFAULT_CONFIG.copy()
                    cfg.update(loaded)
                    return cfg
            except Exception as e:
                print(f"[ConfigManager] Could not read config.json: {e}")
        return DEFAULT_CONFIG.copy()

    def save(self):
        """Save current configuration to JSON file."""
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self._config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"[ConfigManager] Could not write config.json: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        return self._config.get(key, default)

    def set(self, key: str, value: Any):
        self._config[key] = value
        self.save()

    def get_api_key(self, provider: str) -> str:
        """Retrieve API key for given provider or check environment variables."""
        cfg_key = PROVIDER_KEY_MAP.get(provider, "")
        val = self._config.get(cfg_key, "")
        if val:
            return str(val).strip()

        for env_key in PROVIDER_ENV_MAP.get(provider, ()):
            env_val = os.environ.get(env_key, "")
            if env_val:
                return env_val.strip()
        return ""

    def set_api_key(self, provider: str, key_val: str):
        cfg_key = PROVIDER_KEY_MAP.get(provider)
        if cfg_key:
            self._config[cfg_key] = key_val.strip()
            self.save()

    @property
    def active_ai_provider(self) -> str:
        return self._config.get("active_ai_provider", "local")

    @active_ai_provider.setter
    def active_ai_provider(self, val: str):
        self._config["active_ai_provider"] = val
        self.save()

    @property
    def local_ai_model(self) -> str:
        return self._config.get("local_ai_model", "smart_ensemble")

    @local_ai_model.setter
    def local_ai_model(self, val: str):
        self._config["local_ai_model"] = val
        self.save()

    @property
    def hair_matting_enabled(self) -> bool:
        return bool(self._config.get("hair_matting_enabled", True))

    @hair_matting_enabled.setter
    def hair_matting_enabled(self, val: bool):
        self._config["hair_matting_enabled"] = bool(val)
        self.save()

    @property
    def shirt_protect_enabled(self) -> bool:
        return bool(self._config.get("shirt_protect_enabled", True))

    @shirt_protect_enabled.setter
    def shirt_protect_enabled(self, val: bool):
        self._config["shirt_protect_enabled"] = bool(val)
        self.save()

    @property
    def online_fallback_to_local(self) -> bool:
        return bool(self._config.get("online_fallback_to_local", True))

    @online_fallback_to_local.setter
    def online_fallback_to_local(self, val: bool):
        self._config["online_fallback_to_local"] = bool(val)
        self.save()

    @property
    def performance_mode(self) -> str:
        mode = str(self._config.get("performance_mode", "auto")).strip().lower()
        return mode if mode in ("auto", "low", "balanced", "high") else "auto"

    @performance_mode.setter
    def performance_mode(self, val: str):
        mode = str(val or "auto").strip().lower()
        if mode not in ("auto", "low", "balanced", "high"):
            mode = "auto"
        self._config["performance_mode"] = mode
        self.save()


# Singleton instance
config_manager = ConfigManager()
