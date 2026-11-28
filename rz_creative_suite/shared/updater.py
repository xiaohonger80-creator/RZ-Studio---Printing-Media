"""
RZ Creative & Media Studio — In-App GitHub Auto-Updater
Supports checking latest releases, viewing changelogs, and direct 1-click update downloads.
Designed for 100% offline tolerance (never crashes or hangs if internet is disconnected).
"""

import sys
import os
import json
import re
from pathlib import Path
from typing import Optional, Dict, Any

from PyQt5.QtCore import Qt, QThread, pyqtSignal, QUrl
from PyQt5.QtGui import QIcon, QFont, QDesktopServices
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QProgressBar, QFrame, QSizePolicy
)

from rz_creative_suite.shared.i18n import tr, i18n
from rz_creative_suite.shared.asset_init import get_assets_root

# Target repository details
GITHUB_REPO = "xiaohonger80-creator/RZ-Studio---Printing-Media"
GITHUB_RELEASES_URL = f"https://github.com/{GITHUB_REPO}/releases/latest"
GITHUB_RAW_VERSION_URL = f"https://raw.githubusercontent.com/{GITHUB_REPO}/main/version.json"
GITHUB_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"

CURRENT_VERSION = "2.1.0"


def get_current_app_version() -> str:
    """Read local version.json if available, or return CURRENT_VERSION."""
    root_paths = [
        Path(__file__).resolve().parent.parent.parent / "version.json",
        Path(__file__).resolve().parent.parent / "version.json",
        Path.cwd() / "version.json"
    ]
    for p in root_paths:
        if p.exists():
            try:
                with open(p, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("version", CURRENT_VERSION)
            except Exception:
                pass
    return CURRENT_VERSION


def parse_version_tuple(ver_str: str):
    """Convert version string like '2.1.0' into (2, 1, 0) for safe comparison."""
    nums = re.findall(r"\d+", str(ver_str))
    return tuple(map(int, nums)) if nums else (0,)


class CheckUpdateWorker(QThread):
    """Background worker that queries GitHub for new version info."""
    update_result = pyqtSignal(dict)
    check_error = pyqtSignal(str)

    def run(self):
        current_ver = get_current_app_version()
        remote_data = None
        error_msg = ""

        # Strategy 1: Fetch raw version.json
        try:
            import urllib.request
            req = urllib.request.Request(
                GITHUB_RAW_VERSION_URL,
                headers={"User-Agent": "RZ-Studio-Updater/2.1.0"}
            )
            with urllib.request.urlopen(req, timeout=6) as response:
                if response.status == 200:
                    body = response.read().decode("utf-8")
                    remote_data = json.loads(body)
        except Exception as e1:
            error_msg = str(e1)

        # Strategy 2: If Strategy 1 failed, try GitHub API releases
        if not remote_data:
            try:
                import urllib.request
                req = urllib.request.Request(
                    GITHUB_API_URL,
                    headers={"User-Agent": "RZ-Studio-Updater/2.1.0"}
                )
                with urllib.request.urlopen(req, timeout=6) as response:
                    if response.status == 200:
                        body = response.read().decode("utf-8")
                        api_release = json.loads(body)
                        remote_data = {
                            "version": api_release.get("tag_name", "").lstrip("v"),
                            "changelog": [api_release.get("body", "See GitHub for release notes.")],
                            "download_url": api_release.get("html_url", GITHUB_RELEASES_URL)
                        }
            except Exception as e2:
                error_msg = f"{error_msg} | {str(e2)}"

        if not remote_data or "version" not in remote_data:
            self.check_error.emit(tr("update_offline_msg"))
            return

        latest_ver = remote_data.get("version", current_ver)
        has_update = parse_version_tuple(latest_ver) > parse_version_tuple(current_ver)

        result = {
            "has_update": has_update,
            "current_version": current_ver,
            "latest_version": latest_ver,
            "download_url": remote_data.get("download_url", GITHUB_RELEASES_URL),
            "changelog": remote_data.get("changelog", []),
            "release_date": remote_data.get("release_date", "")
        }
        self.update_result.emit(result)


class UpdateDialog(QDialog):
    """Polished, modern dialog showing update status and download action."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("update_dialog_title"))
        self.setMinimumWidth(560)
        self.setMinimumHeight(440)
        self.setModal(True)

        icon_path = get_assets_root() / "branding" / "rz_logo.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.latest_download_url = GITHUB_RELEASES_URL
        self._build_ui()
        self._start_check()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Header card
        header_card = QFrame()
        header_card.setObjectName("update_header_card")
        header_card.setStyleSheet("""
            QFrame#update_header_card {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1E293B, stop:1 #0F172A);
                border: 1px solid #334155;
                border-radius: 10px;
                padding: 12px;
            }
        """)
        h_layout = QVBoxLayout(header_card)

        self.lbl_title = QLabel("RZ Creative & Media Studio")
        self.lbl_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #38BDF8;")
        h_layout.addWidget(self.lbl_title)

        curr_ver = get_current_app_version()
        self.lbl_version_status = QLabel(f"Current Installed: v{curr_ver}")
        self.lbl_version_status.setStyleSheet("font-size: 13px; color: #94A3B8;")
        h_layout.addWidget(self.lbl_version_status)

        layout.addWidget(header_card)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #1E293B;
                border: none;
                border-radius: 3px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #06B6D4, stop:1 #3B82F6);
                border-radius: 3px;
            }
        """)
        layout.addWidget(self.progress_bar)

        # Status text
        self.lbl_status = QLabel(tr("checking_for_updates"))
        self.lbl_status.setWordWrap(True)
        self.lbl_status.setStyleSheet("font-size: 13px; color: #E2E8F0; font-weight: 500;")
        layout.addWidget(self.lbl_status)

        # Changelog area
        self.lbl_changelog_header = QLabel(tr("update_changelog_header"))
        self.lbl_changelog_header.setStyleSheet("font-size: 13px; font-weight: bold; color: #F1F5F9;")
        self.lbl_changelog_header.hide()
        layout.addWidget(self.lbl_changelog_header)

        self.txt_changelog = QTextEdit()
        self.txt_changelog.setReadOnly(True)
        self.txt_changelog.setStyleSheet("""
            QTextEdit {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-radius: 8px;
                color: #CBD5E1;
                font-size: 12px;
                padding: 10px;
            }
        """)
        self.txt_changelog.hide()
        layout.addWidget(self.txt_changelog, stretch=1)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        self.btn_check_again = QPushButton("🔄 " + tr("btn_check_update"))
        self.btn_check_again.setStyleSheet("""
            QPushButton {
                background-color: #1E293B;
                border: 1px solid #475569;
                color: #E2E8F0;
                padding: 8px 16px;
                border-radius: 6px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #334155; border-color: #64748B; }
        """)
        self.btn_check_again.clicked.connect(self._start_check)
        btn_layout.addWidget(self.btn_check_again)

        btn_layout.addStretch()

        self.btn_download = QPushButton(tr("btn_download_update"))
        self.btn_download.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563EB, stop:1 #06B6D4);
                color: #FFFFFF;
                border: none;
                padding: 8px 20px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1D4ED8, stop:1 #0891B2);
            }
        """)
        self.btn_download.clicked.connect(self._open_download_page)
        self.btn_download.hide()
        btn_layout.addWidget(self.btn_download)

        self.btn_close = QPushButton(tr("btn_close"))
        self.btn_close.setStyleSheet("""
            QPushButton {
                background-color: #334155;
                border: 1px solid #475569;
                color: #F8FAFC;
                padding: 8px 18px;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #475569; }
        """)
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)

    def _start_check(self):
        self.progress_bar.show()
        self.lbl_status.setText(tr("checking_for_updates"))
        self.lbl_status.setStyleSheet("font-size: 13px; color: #38BDF8; font-weight: 500;")
        self.btn_download.hide()
        self.lbl_changelog_header.hide()
        self.txt_changelog.hide()

        self.worker = CheckUpdateWorker()
        self.worker.update_result.connect(self._on_update_result)
        self.worker.check_error.connect(self._on_check_error)
        self.worker.start()

    def _on_update_result(self, data: dict):
        self.progress_bar.hide()
        has_update = data.get("has_update", False)
        latest_ver = data.get("latest_version", "")
        current_ver = data.get("current_version", "")
        self.latest_download_url = data.get("download_url", GITHUB_RELEASES_URL)

        if has_update:
            self.lbl_status.setText(tr("update_available_title", latest_ver, current_ver))
            self.lbl_status.setStyleSheet("font-size: 14px; color: #10B981; font-weight: bold;")
            self.btn_download.show()

            changelog_items = data.get("changelog", [])
            if changelog_items:
                if isinstance(changelog_items, list):
                    text = "\n".join(f"• {item}" for item in changelog_items)
                else:
                    text = str(changelog_items)
                self.txt_changelog.setPlainText(text)
                self.lbl_changelog_header.show()
                self.txt_changelog.show()
        else:
            self.lbl_status.setText(tr("latest_version_installed", current_ver))
            self.lbl_status.setStyleSheet("font-size: 13px; color: #38BDF8; font-weight: bold;")

    def _on_check_error(self, err_msg: str):
        self.progress_bar.hide()
        self.lbl_status.setText(f"⚠️ {err_msg}")
        self.lbl_status.setStyleSheet("font-size: 13px; color: #F59E0B; font-weight: 500;")

    def _open_download_page(self):
        """Open browser to download latest installer or zip."""
        QDesktopServices.openUrl(QUrl(self.latest_download_url))


def show_update_dialog(parent=None):
    """Show the modal update dialog."""
    dialog = UpdateDialog(parent)
    dialog.exec_()
