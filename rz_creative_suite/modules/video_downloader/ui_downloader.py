"""
UI Interface for Module 3: VeloGrab by RZ — 50+ Social Video Downloader & Channel Scraper.
Features:
- yt-dlp flat URL / Profile / Channel / Playlist scraper bar
- Searchable "Supported 50+ Sites" modal dialog
- Browser Cookie authentication selector (None, Chrome, Edge, Firefox)
- Media Type and Aspect Ratio filters (16:9, 9:16, 1:1, etc.)
- Colorful progress queue table with platform pills and gradient progress bars
- Low-Spec vs. High-Spec PC concurrent download manager
- FFmpeg ratio pad/crop converter
"""

import os
from pathlib import Path
from typing import Optional, List, Dict
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox, QFileDialog,
    QProgressBar, QDialog, QFrame, QCheckBox
)

from rz_creative_suite.shared.i18n import tr, i18n
from rz_creative_suite.shared.widgets import PillBadge, ToastOverlay
from rz_creative_suite.modules.video_downloader.media_engine import (
    SUPPORTED_SITES, VideoItem, ScraperWorker, DownloadWorker
)


class SupportedSitesDialog(QDialog):
    """Searchable dialog listing all 50+ supported platforms."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("🌐 Supported 50+ Video & Social Sites")
        self.setFixedSize(500, 480)
        self.setStyleSheet("background-color: #0F172A; color: #F8FAFC;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # Search Bar
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search supported platform (e.g. TikTok, YouTube, Bilibili)...")
        self.search_input.textChanged.connect(self._filter_list)
        layout.addWidget(self.search_input)

        # Sites Table
        self.table = QTableWidget()
        self.table.setColumnCount(1)
        self.table.horizontalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setShowGrid(False)
        layout.addWidget(self.table)

        self._populate(SUPPORTED_SITES)

        btn_close = QPushButton("Close")
        btn_close.setProperty("class", "primary_btn")
        btn_close.clicked.connect(self.close)
        layout.addWidget(btn_close)

    def _populate(self, sites: List[str]):
        self.table.setRowCount(len(sites))
        for r, site in enumerate(sites):
            item = QTableWidgetItem(f"  ✓  {site}")
            item.setFlags(Qt.ItemIsEnabled)
            self.table.setItem(r, 0, item)

    def _filter_list(self, query: str):
        q = query.lower()
        filtered = [s for s in SUPPORTED_SITES if q in s.lower()]
        self._populate(filtered)


class VideoDownloaderWidget(QWidget):
    """Module 3 complete VeloGrab Video Downloader interface."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.items: List[VideoItem] = []
        self.active_workers: Dict[str, DownloadWorker] = {}
        try:
            dl_path = Path.home() / "Downloads" / "RZ_Media"
            dl_path.mkdir(parents=True, exist_ok=True)
            self.output_directory: str = str(dl_path)
        except Exception:
            local_dl = Path(__file__).resolve().parent.parent.parent / "downloads"
            local_dl.mkdir(parents=True, exist_ok=True)
            self.output_directory: str = str(local_dl)
        self.is_high_spec: bool = False

        self._build_ui()
        i18n.language_changed.connect(self._retranslate_ui)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # 1. Top URL / Channel Scraper Bar
        url_frame = QFrame()
        url_frame.setProperty("class", "card_panel")
        url_layout = QHBoxLayout(url_frame)
        url_layout.setContentsMargins(8, 8, 8, 8)
        url_layout.setSpacing(8)

        self.input_url = QLineEdit()
        self.input_url.setPlaceholderText(tr("url_placeholder"))
        self.input_url.returnPressed.connect(self._start_scrape)
        url_layout.addWidget(self.input_url, stretch=1)

        self.btn_scrape = QPushButton(tr("btn_scrape"))
        self.btn_scrape.setProperty("class", "primary_btn")
        self.btn_scrape.clicked.connect(self._start_scrape)
        url_layout.addWidget(self.btn_scrape)

        self.btn_sites = QPushButton(tr("btn_view_sites"))
        self.btn_sites.setProperty("class", "secondary_btn")
        self.btn_sites.clicked.connect(self._show_sites_dialog)
        url_layout.addWidget(self.btn_sites)

        layout.addWidget(url_frame)

        # 2. Filter & Options Bar
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(10)

        # Cookie Selector
        lbl_cookie = QLabel(tr("cookie_browser"))
        self.combo_cookies = QComboBox()
        self.combo_cookies.addItem(tr("cookie_none"), "none")
        self.combo_cookies.addItem("Chrome", "chrome")
        self.combo_cookies.addItem("Edge", "edge")
        self.combo_cookies.addItem("Firefox", "firefox")
        filter_bar.addWidget(lbl_cookie)
        filter_bar.addWidget(self.combo_cookies)

        # Media Type Filter
        lbl_type = QLabel(tr("filter_type"))
        self.combo_type = QComboBox()
        self.combo_type.addItem(tr("type_all"), "all")
        self.combo_type.addItem(tr("type_shorts"), "shorts")
        self.combo_type.addItem(tr("type_long"), "long")
        self.combo_type.currentIndexChanged.connect(self._filter_table_rows)
        filter_bar.addWidget(lbl_type)
        filter_bar.addWidget(self.combo_type)

        # Aspect Ratio Filter
        lbl_ratio = QLabel(tr("filter_ratio"))
        self.combo_ratio = QComboBox()
        self.combo_ratio.addItem(tr("ratio_all"), "all")
        self.combo_ratio.addItem("16:9", "16:9")
        self.combo_ratio.addItem("9:16", "9:16")
        self.combo_ratio.addItem("1:1", "1:1")
        self.combo_ratio.currentIndexChanged.connect(self._filter_table_rows)
        filter_bar.addWidget(lbl_ratio)
        filter_bar.addWidget(self.combo_ratio)

        # Ratio Converter Post-Process
        lbl_conv = QLabel("Target Ratio:")
        self.combo_target_ratio = QComboBox()
        self.combo_target_ratio.addItem(tr("ratio_keep_original"), "keep")
        self.combo_target_ratio.addItem(tr("ratio_pad_9_16"), "9:16")
        self.combo_target_ratio.addItem(tr("ratio_pad_16_9"), "16:9")
        self.combo_target_ratio.addItem(tr("ratio_pad_1_1"), "1:1")
        filter_bar.addWidget(lbl_conv)
        filter_bar.addWidget(self.combo_target_ratio)

        filter_bar.addStretch()
        layout.addLayout(filter_bar)

        # 3. Colorful Video Queue Table
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            tr("table_col_thumb"),
            tr("table_col_title"),
            tr("table_col_platform"),
            tr("table_col_ratio"),
            tr("table_col_duration"),
            tr("table_col_progress"),
            tr("table_col_speed"),
            tr("table_col_status"),
        ])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 40)
        self.table.setColumnWidth(2, 90)
        self.table.setColumnWidth(3, 70)
        self.table.setColumnWidth(4, 75)
        self.table.setColumnWidth(5, 140)
        self.table.setColumnWidth(6, 85)
        self.table.setColumnWidth(7, 95)
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.table, stretch=1)

        # 4. Bottom Action Bar
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(10)

        self.btn_download_selected = QPushButton(tr("btn_download_selected"))
        self.btn_download_selected.setProperty("class", "primary_btn")
        self.btn_download_selected.clicked.connect(self._download_selected)
        bottom_bar.addWidget(self.btn_download_selected)

        self.btn_download_all = QPushButton(tr("btn_download_all", 0))
        self.btn_download_all.setProperty("class", "accent_btn")
        self.btn_download_all.clicked.connect(self._download_all)
        bottom_bar.addWidget(self.btn_download_all)

        self.btn_pause_all = QPushButton(tr("btn_pause_all"))
        self.btn_pause_all.setProperty("class", "secondary_btn")
        self.btn_pause_all.clicked.connect(self._cancel_all)
        bottom_bar.addWidget(self.btn_pause_all)

        self.btn_cancel_all = QPushButton(tr("btn_cancel_all"))
        self.btn_cancel_all.setProperty("class", "danger_btn")
        self.btn_cancel_all.clicked.connect(self._cancel_all)
        bottom_bar.addWidget(self.btn_cancel_all)

        bottom_bar.addStretch()

        self.lbl_folder = QLabel(f"📁 {Path(self.output_directory).name}")
        self.btn_choose_folder = QPushButton(tr("btn_choose_folder"))
        self.btn_choose_folder.setProperty("class", "secondary_btn")
        self.btn_choose_folder.clicked.connect(self._choose_output_folder)
        bottom_bar.addWidget(self.lbl_folder)
        bottom_bar.addWidget(self.btn_choose_folder)

        layout.addLayout(bottom_bar)

    def set_hardware_profile(self, is_high_spec: bool):
        self.is_high_spec = is_high_spec

    def _show_sites_dialog(self):
        dlg = SupportedSitesDialog(self)
        dlg.exec_()

    def _choose_output_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose Download Directory", self.output_directory)
        if folder:
            self.output_directory = folder
            self.lbl_folder.setText(f"📁 {Path(folder).name}")
            ToastOverlay(self, f"Saved folder set to: {folder}")

    def _start_scrape(self):
        url = self.input_url.text().strip()
        if not url:
            ToastOverlay(self, "Please paste a video or channel URL first.", is_success=False)
            return

        self.btn_scrape.setEnabled(False)
        ToastOverlay(self, "Scraping media items...")

        worker = ScraperWorker(url=url, cookie_browser=self.combo_cookies.currentData())
        worker.items_scraped.connect(self._on_scrape_finished)
        worker.failed.connect(self._on_scrape_failed)
        worker.start()

    def _on_scrape_finished(self, new_items: List[VideoItem]):
        self.btn_scrape.setEnabled(True)
        self.items.extend(new_items)
        self._refresh_table()
        ToastOverlay(self, f"Scraped {len(new_items)} items into download queue!")

    def _on_scrape_failed(self, err: str):
        self.btn_scrape.setEnabled(True)
        ToastOverlay(self, f"Scrape failed: {err}", is_success=False)

    def _refresh_table(self):
        self.table.setRowCount(0)
        selected_type = self.combo_type.currentData()
        selected_ratio = self.combo_ratio.currentData()

        visible_count = 0
        for item in self.items:
            # Filtering
            if selected_type != "all" and item.type_tag != selected_type:
                continue
            if selected_ratio != "all" and item.ratio_tag != selected_ratio:
                continue

            r = self.table.rowCount()
            self.table.insertRow(r)

            # Col 0: Checkbox
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            chk.setCheckState(Qt.Checked)
            self.table.setItem(r, 0, chk)

            # Col 1: Title
            title_item = QTableWidgetItem(item.title)
            title_item.setToolTip(item.url)
            self.table.setItem(r, 1, title_item)

            # Col 2: Platform Badge
            badge_plat = PillBadge(item.platform, item.platform.lower())
            self.table.setCellWidget(r, 2, badge_plat)

            # Col 3: Ratio Badge
            badge_ratio = PillBadge(item.ratio_tag, item.ratio_tag)
            self.table.setCellWidget(r, 3, badge_ratio)

            # Col 4: Duration
            min_sec = f"{item.duration_sec // 60:02d}:{item.duration_sec % 60:02d}"
            dur_item = QTableWidgetItem(min_sec)
            dur_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r, 4, dur_item)

            # Col 5: Progress Bar
            pbar = QProgressBar()
            pbar.setValue(int(item.progress))
            pbar.setFixedHeight(12)
            self.table.setCellWidget(r, 5, pbar)

            # Col 6: Speed
            speed_item = QTableWidgetItem(item.speed)
            speed_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r, 6, speed_item)

            # Col 7: Status
            status_item = QTableWidgetItem(item.status)
            status_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(r, 7, status_item)

            visible_count += 1

        self.btn_download_all.setText(tr("btn_download_all", visible_count))

    def _filter_table_rows(self):
        self._refresh_table()

    def _download_selected(self):
        items_to_dl = []
        for r in range(self.table.rowCount()):
            chk = self.table.item(r, 0)
            if chk and chk.checkState() == Qt.Checked:
                if r < len(self.items):
                    items_to_dl.append(self.items[r])
        self._dispatch_downloads(items_to_dl)

    def _download_all(self):
        self._dispatch_downloads(self.items)

    def _dispatch_downloads(self, items: List[VideoItem]):
        if not items:
            ToastOverlay(self, "No videos selected to download.", is_success=False)
            return

        ToastOverlay(self, f"Starting download of {len(items)} items...")
        target_ratio = self.combo_target_ratio.currentData()
        cookie = self.combo_cookies.currentData()

        for item in items:
            if item.video_id in self.active_workers:
                continue
            worker = DownloadWorker(
                item=item,
                output_dir=self.output_directory,
                is_high_spec=self.is_high_spec,
                cookie_browser=cookie,
                target_ratio=target_ratio,
            )
            worker.progress_updated.connect(self._on_item_progress)
            worker.finished.connect(self._on_item_finished)
            worker.failed.connect(self._on_item_failed)
            self.active_workers[item.video_id] = worker
            worker.start()

    def _on_item_progress(self, vid_id: str, pct: float, speed: str, eta: str):
        for r, item in enumerate(self.items):
            if item.video_id == vid_id:
                item.progress = pct
                item.speed = speed
                item.eta = eta
                item.status = "downloading"
                if r < self.table.rowCount():
                    pbar = self.table.cellWidget(r, 5)
                    if pbar:
                        pbar.setValue(int(pct))
                    self.table.setItem(r, 6, QTableWidgetItem(speed))
                    self.table.setItem(r, 7, QTableWidgetItem("Downloading"))
                break

    def _on_item_finished(self, vid_id: str, filepath: str):
        if vid_id in self.active_workers:
            del self.active_workers[vid_id]
        for r, item in enumerate(self.items):
            if item.video_id == vid_id:
                item.progress = 100.0
                item.status = "finished"
                item.local_filepath = filepath
                if r < self.table.rowCount():
                    pbar = self.table.cellWidget(r, 5)
                    if pbar:
                        pbar.setValue(100)
                    self.table.setItem(r, 7, QTableWidgetItem("Completed ✅"))
                break
        ToastOverlay(self, f"Finished download: {Path(filepath).name}")

    def _on_item_failed(self, vid_id: str, err: str):
        if vid_id in self.active_workers:
            del self.active_workers[vid_id]
        for r, item in enumerate(self.items):
            if item.video_id == vid_id:
                item.status = "error"
                if r < self.table.rowCount():
                    self.table.setItem(r, 7, QTableWidgetItem("Error ❌"))
                break
        ToastOverlay(self, f"Download failed: {err}", is_success=False)

    def _cancel_all(self):
        for vid, worker in list(self.active_workers.items()):
            worker.cancel()
        self.active_workers.clear()
        ToastOverlay(self, "Cancelled all active downloads.")

    def _retranslate_ui(self, lang: str):
        self.btn_scrape.setText(tr("btn_scrape"))
        self.btn_sites.setText(tr("btn_view_sites"))
        self.btn_download_selected.setText(tr("btn_download_selected"))
        self.btn_pause_all.setText(tr("btn_pause_all"))
        self.btn_cancel_all.setText(tr("btn_cancel_all"))
        self.btn_choose_folder.setText(tr("btn_choose_folder"))
        self._refresh_table()
