"""
VeloGrab Media Engine:
- yt-dlp flat channel/playlist scraper
- 50+ platform detection & aspect ratio computation
- PC-Spec aware concurrent download thread pool
- FFmpeg ratio pad/crop converter
- Searchable supported platforms database
"""

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from PyQt5.QtCore import QObject, QThread, pyqtSignal, QRunnable, QThreadPool

# Safe yt-dlp import
_HAS_YTDLP = False
try:
    import yt_dlp
    _HAS_YTDLP = True
except Exception:
    _HAS_YTDLP = False


SUPPORTED_SITES = [
    "YouTube (Videos, Shorts, Playlists, Channels)", "TikTok (Videos, Photos, User Profiles)",
    "Facebook (Reels, Watch, Public Videos)", "Instagram (Reels, Posts, Stories)",
    "X / Twitter (Clips, Media)", "Douyin (抖音 短视频)", "Bilibili (B站 视频, 番剧)",
    "Telegram (Public Channel Media)", "Reddit (v.redd.it)", "Pinterest (Video Pins)",
    "Twitch (Clips, VODs)", "Vimeo (HD, 4K)", "Dailymotion", "SoundCloud (Tracks, Sets)",
    "Kuaishou (快手)", "Weibo (微博视频)", "Snapchat (Spotlight)", "Threads",
    "Bluesky", "Rumble", "Odysee", "BitChute", "LinkedIn Video", "Tumblr",
    "Imgur", "Flickr", "VKontakte (VK)", "OK.ru", "Mixcloud", "Bandcamp",
    "Loom", "Streamable", "TED Talks", "BBC iPlayer", "Arte.tv", "Archive.org",
    "Pornhub", "XHamster", "XNXX", "YouPorn", "RedTube", "SpankBang",
    "ESPN Video", "CNN Video", "IGN Clips", "GameSpot", "TikTok Lite",
    "Likee", "CapCut Templates", "XiaoHongShu (小红书 RED)"
]


class VideoItem:
    """Dataclass representing a video in the download queue."""
    def __init__(
        self,
        video_id: str,
        url: str,
        title: str,
        platform: str,
        duration_sec: int = 0,
        width: int = 1920,
        height: int = 1080,
        thumbnail_url: str = "",
        ratio_tag: str = "16:9",
        type_tag: str = "long",
    ):
        self.video_id = video_id
        self.url = url
        self.title = title
        self.platform = platform
        self.duration_sec = duration_sec
        self.width = width
        self.height = height
        self.thumbnail_url = thumbnail_url
        self.ratio_tag = ratio_tag
        self.type_tag = type_tag

        # Runtime status
        self.progress: float = 0.0
        self.speed: str = "--"
        self.eta: str = "--"
        self.status: str = "pending"  # pending, downloading, finished, error, cancelled
        self.local_filepath: Optional[str] = None


def detect_platform_from_url(url: str) -> str:
    """Identify platform from web URL."""
    u = url.lower()
    if "youtube.com" in u or "youtu.be" in u:
        return "YouTube"
    if "tiktok.com" in u:
        return "TikTok"
    if "facebook.com" in u or "fb.watch" in u:
        return "Facebook"
    if "instagram.com" in u:
        return "Instagram"
    if "twitter.com" in u or "x.com" in u:
        return "X"
    if "douyin.com" in u:
        return "Douyin"
    if "bilibili.com" in u or "b23.tv" in u:
        return "Bilibili"
    if "t.me" in u or "telegram.org" in u:
        return "Telegram"
    if "reddit.com" in u:
        return "Reddit"
    if "pinterest.com" in u:
        return "Pinterest"
    if "twitch.tv" in u:
        return "Twitch"
    if "vimeo.com" in u:
        return "Vimeo"
    return "Web"


def compute_aspect_ratio_tag(w: int, h: int, duration_sec: int = 0) -> str:
    """Determine aspect ratio tag (16:9, 9:16, 1:1, 3:4, 4:3) from dimensions or duration."""
    if w <= 0 or h <= 0:
        return "9:16" if (0 < duration_sec <= 60) else "16:9"

    r = w / float(h)
    if r >= 1.55:
        return "16:9"
    if r <= 0.65:
        return "9:16"
    if 0.90 <= r <= 1.10:
        return "1:1"
    if 1.25 <= r <= 1.45:
        return "4:3"
    if 0.70 <= r <= 0.85:
        return "3:4"
    return "16:9" if r > 1.0 else "9:16"


class ScraperWorker(QThread):
    """Background scraper extracting video/channel metadata via flat extraction."""
    items_scraped = pyqtSignal(list)
    progress_msg = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, url: str, cookie_browser: Optional[str] = None):
        super().__init__()
        self.url = url
        self.cookie_browser = cookie_browser

    def run(self):
        if not _HAS_YTDLP:
            self.failed.emit("yt-dlp is not installed. Please run: pip install yt-dlp")
            return

        self.progress_msg.emit("Scraping URL / Channel / Playlist metadata...")
        ydl_opts = {
            "extract_flat": "in_playlist",
            "skip_download": True,
            "quiet": True,
            "no_warnings": True,
            "ignoreerrors": True,
        }
        if self.cookie_browser and self.cookie_browser != "none":
            ydl_opts["cookiesfrombrowser"] = (self.cookie_browser,)

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=False)
                if not info:
                    self.failed.emit("Could not fetch information from URL.")
                    return

                entries = info.get("entries") or [info]
                items: List[VideoItem] = []

                for entry in entries:
                    if not entry:
                        continue
                    vid = entry.get("id") or str(len(items))
                    v_url = entry.get("url") or entry.get("webpage_url") or self.url
                    title = entry.get("title") or "Untitled Media"
                    dur = entry.get("duration") or 0
                    w = entry.get("width") or 0
                    h = entry.get("height") or 0
                    thumb = entry.get("thumbnail") or ""
                    platform = detect_platform_from_url(v_url)

                    # Ratio calculation
                    ratio_tag = compute_aspect_ratio_tag(w, h, dur)
                    type_tag = "shorts" if ratio_tag == "9:16" or (0 < dur <= 60) else "long"

                    item = VideoItem(
                        video_id=vid,
                        url=v_url,
                        title=title,
                        platform=platform,
                        duration_sec=dur,
                        width=w,
                        height=h,
                        thumbnail_url=thumb,
                        ratio_tag=ratio_tag,
                        type_tag=type_tag,
                    )
                    items.append(item)

                self.items_scraped.emit(items)
        except Exception as e:
            self.failed.emit(str(e))


class DownloadWorker(QThread):
    """Worker handling single video download with progress reporting & ratio conversion."""
    progress_updated = pyqtSignal(str, float, str, str)  # video_id, progress%, speed, eta
    finished = pyqtSignal(str, str)  # video_id, filepath
    failed = pyqtSignal(str, str)    # video_id, error_msg

    def __init__(
        self,
        item: VideoItem,
        output_dir: str,
        is_high_spec: bool = False,
        cookie_browser: Optional[str] = None,
        target_ratio: Optional[str] = None,
    ):
        super().__init__()
        self.item = item
        self.output_dir = output_dir
        self.is_high_spec = is_high_spec
        self.cookie_browser = cookie_browser
        self.target_ratio = target_ratio
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def _progress_hook(self, d: Dict[str, Any]):
        if self._is_cancelled:
            raise Exception("Download cancelled by user.")

        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 1
            downloaded = d.get("downloaded_bytes") or 0
            pct = min(100.0, (downloaded / float(total)) * 100.0)

            speed_val = d.get("speed") or 0
            speed_str = f"{speed_val / (1024 * 1024):.1f} MB/s" if speed_val else "--"

            eta_sec = d.get("eta") or 0
            eta_str = f"{eta_sec // 60:02d}:{eta_sec % 60:02d}" if eta_sec else "--"

            self.progress_updated.emit(self.item.video_id, pct, speed_str, eta_str)

    def run(self):
        if not _HAS_YTDLP:
            self.failed.emit(self.item.video_id, "yt-dlp is missing.")
            return

        out_template = os.path.join(self.output_dir, "%(title).80s-%(id)s.%(ext)s")
        concurrent_frag = 8 if self.is_high_spec else 2

        ydl_opts = {
            "outtmpl": out_template,
            "progress_hooks": [self._progress_hook],
            "concurrent_fragment_downloads": concurrent_frag,
            "quiet": True,
            "no_warnings": True,
            "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best" if self.is_high_spec else "best[height<=1080][ext=mp4]/best",
        }
        if self.cookie_browser and self.cookie_browser != "none":
            ydl_opts["cookiesfrombrowser"] = (self.cookie_browser,)

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.item.url, download=True)
                downloaded_file = ydl.prepare_filename(info)

                # Optional FFmpeg Aspect Ratio Conversion
                if self.target_ratio and self.target_ratio != "keep" and shutil.which("ffmpeg"):
                    converted_file = self._apply_ffmpeg_ratio(downloaded_file, self.target_ratio)
                    self.finished.emit(self.item.video_id, converted_file)
                else:
                    self.finished.emit(self.item.video_id, downloaded_file)
        except Exception as e:
            if not self._is_cancelled:
                self.failed.emit(self.item.video_id, str(e))

    def _apply_ffmpeg_ratio(self, input_file: str, ratio: str) -> str:
        """Use FFmpeg to pad/crop video into 9:16, 16:9, or 1:1 format."""
        stem = Path(input_file).stem
        ext = Path(input_file).suffix
        out_file = str(Path(input_file).parent / f"{stem}_{ratio.replace(':', '_')}{ext}")

        filter_arg = ""
        if ratio == "9:16":
            filter_arg = "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black"
        elif ratio == "16:9":
            filter_arg = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black"
        elif ratio == "1:1":
            filter_arg = "scale=1080:1080:force_original_aspect_ratio=decrease,pad=1080:1080:(ow-iw)/2:(oh-ih)/2:black"

        cmd = [
            "ffmpeg", "-y", "-i", input_file,
            "-vf", filter_arg,
            "-c:a", "copy",
            out_file
        ]
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return out_file
        except Exception:
            return input_file
