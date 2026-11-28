"""
Live Real-Outfit Try-On Catalog Dialog for RZ Studio.
Displays ONLY real high-definition transparent photographic outfits (NO vectors!):
  - Single-click ANY outfit card to try it LIVE directly on the active portrait!
  - Double-click or click 'Apply' to confirm selection.
  - Supports 'Keep Original' reset, search filter, and importing custom transparent PNGs.
"""

import shutil
from pathlib import Path
from typing import Optional, Dict, List, Any
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QScrollArea,
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QGridLayout,
    QFrame,
    QFileDialog,
)
from rz_studio.core.asset_generator import build_catalog_definitions, get_outfits_dir


class OutfitCard(QFrame):
    """Clickable photographic outfit card with active highlight & single/double click support."""

    clicked = pyqtSignal(str, str, str)        # (outfit_id, path, title_km)
    double_clicked = pyqtSignal(str, str, str) # (outfit_id, path, title_km)

    def __init__(self, item_info: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.item_info = item_info
        self.outfit_id = item_info["id"]
        self.outfit_path = item_info.get("path", "")
        self.title_km = item_info["title_km"]
        self.title_en = item_info["title_en"]
        self._selected = False

        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(156, 188)
        self.setObjectName("OutfitCard")
        self._apply_style()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(5)

        # Thumbnail container with subtle studio checkerboard-dark backdrop
        self.lbl_thumb = QLabel()
        self.lbl_thumb.setAlignment(Qt.AlignCenter)
        self.lbl_thumb.setFixedHeight(124)
        self.lbl_thumb.setStyleSheet("background-color: #161A22; border-radius: 6px; border: none;")

        if self.outfit_id == "original":
            self.lbl_thumb.setText("🚫\nអាវដើម")
            self.lbl_thumb.setStyleSheet(
                "background-color: #161A22; border-radius: 6px; border: none; "
                "color: #9CA3AF; font-size: 13px; font-weight: bold;"
            )
        elif self.outfit_path and Path(self.outfit_path).exists():
            pix = QPixmap(self.outfit_path).scaled(136, 118, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.lbl_thumb.setPixmap(pix)
        layout.addWidget(self.lbl_thumb)

        # Title Label
        self.lbl_title = QLabel(self.title_km)
        self.lbl_title.setAlignment(Qt.AlignCenter)
        self.lbl_title.setWordWrap(True)
        self.lbl_title.setStyleSheet("font-size: 10px; font-weight: bold; color: #E5E7EB; border: none; background: transparent;")
        layout.addWidget(self.lbl_title)

    def set_selected(self, selected: bool):
        self._selected = selected
        self._apply_style()

    def _apply_style(self):
        if self._selected:
            self.setStyleSheet("""
                QFrame#OutfitCard {
                    background-color: #1E3A5F;
                    border: 2px solid #38BDF8;
                    border-radius: 8px;
                }
            """)
        else:
            self.setStyleSheet("""
                QFrame#OutfitCard {
                    background-color: #21262F;
                    border: 1px solid #2F3643;
                    border-radius: 8px;
                }
                QFrame#OutfitCard:hover {
                    background-color: #2B323F;
                    border: 2px solid #3B82F6;
                }
            """)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.outfit_id, self.outfit_path, self.title_km)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit(self.outfit_id, self.outfit_path, self.title_km)


class OutfitCatalogDialog(QDialog):
    """Interactive Live Try-On Catalog Dialog for Real Photographic Studio Outfits."""

    outfit_preview_requested = pyqtSignal(str, str, str)  # (outfit_id, file_path, display_name) — live try-on!
    outfit_selected = pyqtSignal(str, str)                # (file_path, display_name) — backwards-compat apply

    def __init__(self, current_outfit_id: str = "original", parent=None):
        super().__init__(parent)
        self.setWindowTitle("👔 សាកអាវពិតលើរូបភាព — RZ Studio Real Outfit Try-On Gallery")
        self.resize(860, 620)
        self.setModal(False)  # Non-blocking so user can clearly see live photo updates on canvas!
        self.catalog = build_catalog_definitions()
        self.current_outfit_id = current_outfit_id
        self.current_outfit_path = ""
        self.current_outfit_title = "អាវដើម (Keep Original)"
        self.all_cards: List[OutfitCard] = []

        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Top Bar: Instruction & Search
        top_bar = QHBoxLayout()
        top_bar.setSpacing(8)

        lbl_info = QLabel(
            "<b>ចុចលើអាវណាមួយដើម្បីសាកលើរូបភាពផ្ទាល់ភ្លាមៗ (Click any outfit to Try On Live):</b>"
        )
        top_bar.addWidget(lbl_info)
        top_bar.addStretch()

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 ស្វែងរកអាវ (Search)...")
        self.txt_search.setFixedWidth(220)
        self.txt_search.textChanged.connect(self._filter_cards)
        top_bar.addWidget(self.txt_search)

        main_layout.addLayout(top_bar)

        # Category Tabs
        self.tabs = QTabWidget(self)
        self._populate_tabs()
        main_layout.addWidget(self.tabs, 1)

        # Bottom Action Bar
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(8)

        self.lbl_selected_status = QLabel("💡 ចុច ១ ដង = សាកអាវផ្ទាល់ • ចុច ២ ដង = ប្រើអាវនេះ")
        self.lbl_selected_status.setStyleSheet("color: #38BDF8; font-size: 11px; font-weight: bold;")
        bottom_bar.addWidget(self.lbl_selected_status)
        bottom_bar.addStretch()

        btn_add_custom = QPushButton("+ បន្ថែមអាវ PNG")
        btn_add_custom.setObjectName("SecondaryCTA")
        btn_add_custom.clicked.connect(self._import_custom_png)
        bottom_bar.addWidget(btn_add_custom)

        btn_orig = QPushButton("🚫 អាវដើម (Original)")
        btn_orig.setObjectName("SecondaryCTA")
        btn_orig.clicked.connect(lambda: self._on_card_clicked("original", "", "អាវដើម (Keep Original)"))
        bottom_bar.addWidget(btn_orig)

        btn_apply = QPushButton("✅ ប្រើអាវនេះ (Done)")
        btn_apply.setObjectName("PrimaryCTA")
        btn_apply.clicked.connect(self._on_confirm_apply)
        bottom_bar.addWidget(btn_apply)

        main_layout.addLayout(bottom_bar)

    def _populate_tabs(self):
        self.tabs.clear()
        self.all_cards.clear()
        self.catalog = build_catalog_definitions()

        counts = {}
        for item in self.catalog:
            counts[item["category"]] = counts.get(item["category"], 0) + 1

        categories = [
            ("all", f"✨ ទាំងអស់ ({len(self.catalog)})"),
            ("mens_suits", f"👔 អាវធំបុរស ({counts.get('mens_suits', 0)})"),
            ("mens_shirts", f"👕 អាវសឺមីបុរស ({counts.get('mens_shirts', 0)})"),
            ("womens_blazers", f"👗 អាវធំស្ត្រី ({counts.get('womens_blazers', 0)})"),
            ("womens_khmer", f"🌸 អាវប៉ាក់ & នារី ({counts.get('womens_khmer', 0)})"),
        ]
        if counts.get("custom", 0) > 0:
            categories.append(("custom", f"⭐ អាវផ្ទាល់ខ្លួន ({counts['custom']})"))

        for cat_id, cat_title in categories:
            tab_widget = self._build_category_grid(cat_id)
            self.tabs.addTab(tab_widget, cat_title)

    def _build_category_grid(self, category_id: str) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content = QWidget()
        grid = QGridLayout(content)
        grid.setSpacing(10)
        grid.setContentsMargins(10, 10, 10, 10)

        items = list(self.catalog) if category_id == "all" else [i for i in self.catalog if i["category"] == category_id]

        # Prepend "Keep Original" card on the All tab
        if category_id == "all":
            items = [{
                "id": "original",
                "category": "all",
                "path": "",
                "title_km": "រក្សាអាវដើម (Original)",
                "title_en": "Keep Original Outfit",
            }] + items

        cols = 5
        for idx, item in enumerate(items):
            card = OutfitCard(item)
            card.set_selected(item["id"] == self.current_outfit_id)
            card.clicked.connect(self._on_card_clicked)
            card.double_clicked.connect(self._on_card_double_clicked)
            grid.addWidget(card, idx // cols, idx % cols)
            self.all_cards.append(card)

        grid.setRowStretch((len(items) // cols) + 1, 1)
        scroll.setWidget(content)
        return scroll

    def _filter_cards(self, query: str):
        q = query.strip().lower()
        for card in self.all_cards:
            matched = (q == "") or (q in card.title_km.lower()) or (q in card.title_en.lower())
            card.setVisible(matched)

    def _on_card_clicked(self, outfit_id: str, outfit_path: str, title: str):
        """Instant live try-on on the main photo canvas without closing the dialog!"""
        self.current_outfit_id = outfit_id
        self.current_outfit_path = outfit_path
        self.current_outfit_title = title
        for card in self.all_cards:
            card.set_selected(card.outfit_id == outfit_id)
        self.lbl_selected_status.setText(f"👔 កំពុងសាកលើរូប: {title}")
        self.outfit_preview_requested.emit(outfit_id, outfit_path, title)

    def _on_card_double_clicked(self, outfit_id: str, outfit_path: str, title: str):
        self._on_card_clicked(outfit_id, outfit_path, title)
        self._on_confirm_apply()

    def _on_confirm_apply(self):
        if self.current_outfit_path:
            self.outfit_selected.emit(self.current_outfit_path, self.current_outfit_title)
        self.accept()

    def _import_custom_png(self):
        """Import a custom transparent PNG permanently into `assets/outfits/custom/`."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Add Custom Transparent Outfit (PNG)",
            "",
            "Transparent PNG (*.png)",
        )
        if not path:
            return
        src = Path(path)
        custom_dir = get_outfits_dir() / "custom"
        custom_dir.mkdir(parents=True, exist_ok=True)
        dst = custom_dir / src.name
        if src.resolve() != dst.resolve():
            shutil.copy2(src, dst)
        self._populate_tabs()
        self._on_card_clicked(f"custom_{dst.stem}", str(dst), f"អាវផ្ទាល់ខ្លួន: {dst.stem}")
