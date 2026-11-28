"""
UI Interface for Module 3: RZ Print & Prepress Pro (100% Offline Print Shop Daily Tools).
Features 4-in-1 Prepress Dashboard:
1. Smart N-Up Paper Imposition (A4, A3, A3+, 4x6" Photo Paper) with Crop Marks & Bleed
2. Bulk ID Badge, Student Card & Certificate mail-merge generator from Excel/CSV
3. Offline QR Code (URL, WiFi, KHQR) & Barcode (Code128, EAN13) generator
4. Prepress DPI quality checker, auto white-balance, and 2x offline upscaling
"""

import os
from pathlib import Path
from typing import Optional, List, Dict, Tuple
from PIL import Image
from PyQt5.QtCore import Qt, QPoint, QRect, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QPixmap, QImage, QFont
from PyQt5.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QTabWidget,
    QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox, QFileDialog, QFrame,
    QScrollArea, QTableWidget, QTableWidgetItem, QHeaderView, QLineEdit,
    QColorDialog, QSplitter
)

from rz_creative_suite.shared.i18n import tr, i18n
from rz_creative_suite.shared.widgets import CheckerboardCanvas, ToastOverlay, PillBadge
from rz_creative_suite.shared.asset_init import get_assets_root
from rz_creative_suite.shared.offline_engines import (
    PrepressQualityInspector, OfflinePhotoEnhancer
)
from rz_creative_suite.modules.print_prepress.prepress_engine import (
    PrepressImpositionEngine, BulkBadgeGenerator, OfflineBarcodeQRStudio,
    PAPER_SIZES_MM, ITEM_PRESETS_MM
)


class PrintShopDashboardWidget(QWidget):
    """Module 3 complete commercial prepress & print shop dashboard."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.current_item_image: Optional[Image.Image] = None
        self.current_template_image: Optional[Image.Image] = None
        self.current_excel_records: List[Dict[str, str]] = []

        self._build_ui()
        i18n.language_changed.connect(self._retranslate_ui)

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        # 4 Sub-Tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabBar::tab {
                background: #1E293B;
                color: #94A3B8;
                font-weight: 700;
                padding: 8px 18px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 4px;
            }
            QTabBar::tab:selected {
                background: #0F172A;
                color: #38BDF8;
                border-bottom: 2px solid #38BDF8;
            }
        """)

        self.tab_imposition = self._build_imposition_tab()
        self.tab_bulk_badges = self._build_bulk_badges_tab()
        self.tab_qr_barcode = self._build_qr_barcode_tab()
        self.tab_prepress_check = self._build_prepress_check_tab()

        self.tabs.addTab(self.tab_imposition, tr("subtab_n_up"))
        self.tabs.addTab(self.tab_bulk_badges, tr("subtab_bulk_badges"))
        self.tabs.addTab(self.tab_qr_barcode, tr("subtab_qr_barcode"))
        self.tabs.addTab(self.tab_prepress_check, tr("subtab_prepress_dpi"))

        main_layout.addWidget(self.tabs)

    # =========================================================================
    # 1. Smart N-Up Imposition Tab
    # =========================================================================
    def _build_imposition_tab(self) -> QWidget:
        w = QWidget()
        layout = QHBoxLayout(w)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        # Left Controls (320px)
        ctrl_frame = QFrame()
        ctrl_frame.setFixedWidth(320)
        ctrl_frame.setProperty("class", "card_panel")
        ctrl_layout = QVBoxLayout(ctrl_frame)
        ctrl_layout.setSpacing(10)

        self.btn_load_imposition_img = QPushButton("📂 Load Portrait / Card Image")
        self.btn_load_imposition_img.setProperty("class", "primary_btn")
        self.btn_load_imposition_img.clicked.connect(self._load_imposition_image)
        ctrl_layout.addWidget(self.btn_load_imposition_img)

        # Paper Size
        ctrl_layout.addWidget(QLabel(tr("paper_size")))
        self.combo_paper = QComboBox()
        for k in PAPER_SIZES_MM.keys():
            self.combo_paper.addItem(k, k)
        self.combo_paper.currentIndexChanged.connect(self._update_imposition_preview)
        ctrl_layout.addWidget(self.combo_paper)

        # Item Preset
        ctrl_layout.addWidget(QLabel(tr("item_size")))
        self.combo_item = QComboBox()
        for k in ITEM_PRESETS_MM.keys():
            self.combo_item.addItem(k, k)
        self.combo_item.currentIndexChanged.connect(self._update_imposition_preview)
        ctrl_layout.addWidget(self.combo_item)

        # Gap & Bleed
        h_gap = QHBoxLayout()
        h_gap.addWidget(QLabel(tr("gap_spacing")))
        self.spin_gap = QDoubleSpinBox()
        self.spin_gap.setRange(0.0, 30.0)
        self.spin_gap.setValue(2.0)
        self.spin_gap.valueChanged.connect(self._update_imposition_preview)
        h_gap.addWidget(self.spin_gap)
        ctrl_layout.addLayout(h_gap)

        # Options: Crop marks & Page border
        self.chk_crop_marks = QCheckBox(tr("crop_marks"))
        self.chk_crop_marks.setChecked(True)
        self.chk_crop_marks.stateChanged.connect(self._update_imposition_preview)
        ctrl_layout.addWidget(self.chk_crop_marks)

        self.chk_border = QCheckBox(tr("page_border"))
        self.chk_border.setChecked(True)
        self.chk_border.stateChanged.connect(self._update_imposition_preview)
        ctrl_layout.addWidget(self.chk_border)

        # Grid stats info pill
        self.lbl_imposition_stats = QLabel("Grid: -- x -- (Total: -- items)")
        self.lbl_imposition_stats.setStyleSheet("color: #38BDF8; font-weight: bold;")
        ctrl_layout.addWidget(self.lbl_imposition_stats)

        ctrl_layout.addStretch()

        # Export Buttons
        self.btn_export_pdf300 = QPushButton(tr("btn_export_pdf_300"))
        self.btn_export_pdf300.setProperty("class", "accent_btn")
        self.btn_export_pdf300.clicked.connect(lambda: self._export_imposition_pdf(300))
        self.btn_export_pdf300.setEnabled(False)
        ctrl_layout.addWidget(self.btn_export_pdf300)

        self.btn_export_pdf600 = QPushButton(tr("btn_export_pdf_600"))
        self.btn_export_pdf600.setProperty("class", "secondary_btn")
        self.btn_export_pdf600.clicked.connect(lambda: self._export_imposition_pdf(600))
        self.btn_export_pdf600.setEnabled(False)
        ctrl_layout.addWidget(self.btn_export_pdf600)

        layout.addWidget(ctrl_frame)

        # Right Live Preview Canvas
        self.imposition_canvas = CheckerboardCanvas()
        layout.addWidget(self.imposition_canvas, stretch=1)

        return w

    def set_imposition_source(self, img: Image.Image):
        """Cross-module handoff method receiving image from Module 1."""
        self.current_item_image = img.copy()
        self.tabs.setCurrentIndex(0)
        self.btn_export_pdf300.setEnabled(True)
        self.btn_export_pdf600.setEnabled(True)
        self._update_imposition_preview()
        ToastOverlay(self, "Transferred photo to Prepress Imposition!")

    def _load_imposition_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Portrait/Card", "", "Images (*.jpg *.png *.webp)")
        if path:
            self.current_item_image = Image.open(path)
            self.btn_export_pdf300.setEnabled(True)
            self.btn_export_pdf600.setEnabled(True)
            self._update_imposition_preview()
            ToastOverlay(self, f"Loaded item: {Path(path).name}")

    def _update_imposition_preview(self):
        if not self.current_item_image:
            return
        paper_key = self.combo_paper.currentData()
        item_key = self.combo_item.currentData()
        pw, ph = PAPER_SIZES_MM[paper_key]
        iw, ih = ITEM_PRESETS_MM[item_key]
        gap = self.spin_gap.value()

        # Calculate grid count
        layout = PrepressImpositionEngine.calculate_grid_layout(pw, ph, iw, ih, gap)
        self.lbl_imposition_stats.setText(f"Grid: {layout['cols']} x {layout['rows']} (Total: {layout['total']} items)")

        # Render preview sheet
        preview = PrepressImpositionEngine.render_preview_image(
            self.current_item_image, pw, ph, iw, ih, gap,
            crop_marks=self.chk_crop_marks.isChecked(),
            page_border=self.chk_border.isChecked(),
            preview_dpi=150,
        )
        self.imposition_canvas.set_pixmap(self._pil_to_qpixmap(preview), reset_view=False)

    def _export_imposition_pdf(self, dpi: int):
        if not self.current_item_image:
            return
        path, _ = QFileDialog.getSaveFileName(self, f"Export Print PDF ({dpi} DPI)", f"RZ_Print_Sheet_{dpi}DPI.pdf", "PDF (*.pdf)")
        if path:
            paper_key = self.combo_paper.currentData()
            item_key = self.combo_item.currentData()
            pw, ph = PAPER_SIZES_MM[paper_key]
            iw, ih = ITEM_PRESETS_MM[item_key]
            gap = self.spin_gap.value()

            PrepressImpositionEngine.export_print_pdf(
                self.current_item_image, path, pw, ph, iw, ih, gap,
                crop_marks=self.chk_crop_marks.isChecked(),
                dpi=dpi,
            )
            ToastOverlay(self, f"Exported {dpi} DPI Print PDF: {Path(path).name}")

    # =========================================================================
    # 2. Bulk Badges & Certificates Generator Tab
    # =========================================================================
    def _build_bulk_badges_tab(self) -> QWidget:
        w = QWidget()
        layout = QHBoxLayout(w)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        # Left Column: Excel Load & Template Mapping
        ctrl_frame = QFrame()
        ctrl_frame.setFixedWidth(340)
        ctrl_frame.setProperty("class", "card_panel")
        ctrl_layout = QVBoxLayout(ctrl_frame)
        ctrl_layout.setSpacing(10)

        self.btn_load_excel = QPushButton(tr("btn_load_excel"))
        self.btn_load_excel.setProperty("class", "primary_btn")
        self.btn_load_excel.clicked.connect(self._load_excel_file)
        ctrl_layout.addWidget(self.btn_load_excel)

        self.btn_load_template = QPushButton(tr("btn_load_template"))
        self.btn_load_template.setProperty("class", "secondary_btn")
        self.btn_load_template.clicked.connect(self._load_template_image)
        ctrl_layout.addWidget(self.btn_load_template)

        self.lbl_excel_stats = QLabel("Loaded: 0 records")
        self.lbl_excel_stats.setStyleSheet("color: #38BDF8; font-weight: bold;")
        ctrl_layout.addWidget(self.lbl_excel_stats)

        # Sample CSV Auto-Generator
        btn_sample = QPushButton("Generate Sample Students CSV")
        btn_sample.setProperty("class", "secondary_btn")
        btn_sample.clicked.connect(self._generate_sample_csv)
        ctrl_layout.addWidget(btn_sample)

        ctrl_layout.addStretch()

        self.btn_batch_run = QPushButton(tr("btn_batch_generate"))
        self.btn_batch_run.setProperty("class", "accent_btn")
        self.btn_batch_run.clicked.connect(self._batch_generate_badges)
        self.btn_batch_run.setEnabled(False)
        ctrl_layout.addWidget(self.btn_batch_run)

        layout.addWidget(ctrl_frame)

        # Right Column: Data Records Table & Single Card Preview
        right_splitter = QSplitter(Qt.Vertical)

        # Records Table
        self.table_records = QTableWidget()
        self.table_records.setColumnCount(4)
        self.table_records.setHorizontalHeaderLabels(["Name (ឈ្មោះ)", "ID Code (លេខកូដ)", "Role (ថ្នាក់/តួនាទី)", "Photo (រូបថត)"])
        self.table_records.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_records.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_records.itemSelectionChanged.connect(self._preview_selected_record)
        right_splitter.addWidget(self.table_records)

        # Card Preview Canvas
        self.badge_preview_canvas = CheckerboardCanvas()
        right_splitter.addWidget(self.badge_preview_canvas)

        layout.addWidget(right_splitter, stretch=1)
        return w

    def _load_excel_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Load Student/Staff List", "", "Spreadsheets (*.xlsx *.csv)")
        if path:
            self.current_excel_records = BulkBadgeGenerator.read_records_from_file(path)
            self.lbl_excel_stats.setText(f"Loaded: {len(self.current_excel_records)} records")
            self._populate_records_table()
            self.btn_batch_run.setEnabled(bool(self.current_excel_records and self.current_template_image))
            ToastOverlay(self, f"Loaded {len(self.current_excel_records)} records from {Path(path).name}")

    def _load_template_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Load Badge Template", "", "Images (*.png *.jpg *.webp)")
        if path:
            self.current_template_image = Image.open(path)
            self.btn_batch_run.setEnabled(bool(self.current_excel_records and self.current_template_image))
            self._preview_selected_record()
            ToastOverlay(self, f"Loaded template: {Path(path).name}")

    def _populate_records_table(self):
        self.table_records.setRowCount(len(self.current_excel_records))
        for r, row in enumerate(self.current_excel_records):
            name = row.get("Name") or row.get("name") or ""
            code = row.get("ID_Code") or row.get("id") or ""
            role = row.get("Role") or row.get("class") or ""
            photo = row.get("Photo") or ""
            self.table_records.setItem(r, 0, QTableWidgetItem(name))
            self.table_records.setItem(r, 1, QTableWidgetItem(code))
            self.table_records.setItem(r, 2, QTableWidgetItem(role))
            self.table_records.setItem(r, 3, QTableWidgetItem(photo))
        if self.table_records.rowCount() > 0:
            self.table_records.selectRow(0)

    def _preview_selected_record(self):
        if not self.current_template_image or not self.current_excel_records:
            return
        row_idx = self.table_records.currentRow()
        if row_idx < 0 or row_idx >= len(self.current_excel_records):
            row_idx = 0
        record = self.current_excel_records[row_idx]

        # Field positions on sample template
        field_pos = {
            "Name": (160, 240),
            "ID_Code": (160, 290),
            "Role": (160, 340),
        }
        card = BulkBadgeGenerator.render_single_badge(
            self.current_template_image, record, field_pos
        )
        self.badge_preview_canvas.set_pixmap(self._pil_to_qpixmap(card))

    def _batch_generate_badges(self):
        if not self.current_template_image or not self.current_excel_records:
            return
        out_dir = QFileDialog.getExistingDirectory(self, "Select Folder to Save Cards")
        if out_dir:
            field_pos = {"Name": (160, 240), "ID_Code": (160, 290), "Role": (160, 340)}
            for idx, record in enumerate(self.current_excel_records):
                card = BulkBadgeGenerator.render_single_badge(self.current_template_image, record, field_pos)
                name_clean = record.get("Name", f"card_{idx}").replace(" ", "_")
                card.save(os.path.join(out_dir, f"{idx+1}_{name_clean}.png"))
            ToastOverlay(self, f"Generated {len(self.current_excel_records)} cards in {Path(out_dir).name}!")

    def _generate_sample_csv(self):
        sample_path = get_assets_root() / "templates" / "sample_students.csv"
        sample_path.parent.mkdir(parents=True, exist_ok=True)
        with open(sample_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Name", "ID_Code", "Role", "Photo"])
            writer.writerow(["សុខ ចិន្តា", "STU-001", "Grade 12A", "sok_chenda.png"])
            writer.writerow(["ចាន់ ដារ៉ា", "STU-002", "Grade 12A", "chan_dara.png"])
            writer.writerow(["ហេង វិសាល", "STU-003", "Grade 11B", "heng_visal.png"])
        ToastOverlay(self, f"Created sample CSV: {sample_path.name}")

    # =========================================================================
    # 3. Offline QR Code & Barcode Studio Tab
    # =========================================================================
    def _build_qr_barcode_tab(self) -> QWidget:
        w = QWidget()
        layout = QHBoxLayout(w)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        # Left Controls
        ctrl_frame = QFrame()
        ctrl_frame.setFixedWidth(330)
        ctrl_frame.setProperty("class", "card_panel")
        ctrl_layout = QVBoxLayout(ctrl_frame)
        ctrl_layout.setSpacing(10)

        # QR Section
        ctrl_layout.addWidget(QLabel("QR Code Content (URL, Wi-Fi, KHQR):"))
        self.input_qr = QLineEdit()
        self.input_qr.setPlaceholderText(tr("qr_text_placeholder"))
        self.input_qr.setText("https://t.me/RZStudioCambodia")
        ctrl_layout.addWidget(self.input_qr)

        self.btn_gen_qr = QPushButton(tr("btn_generate_qr"))
        self.btn_gen_qr.setProperty("class", "primary_btn")
        self.btn_gen_qr.clicked.connect(self._on_generate_qr)
        ctrl_layout.addWidget(self.btn_gen_qr)

        # Barcode Section
        ctrl_layout.addWidget(QLabel("Barcode Digits / SKU Code:"))
        self.input_barcode = QLineEdit()
        self.input_barcode.setPlaceholderText(tr("barcode_text_placeholder"))
        self.input_barcode.setText("885123456789")
        ctrl_layout.addWidget(self.input_barcode)

        self.btn_gen_barcode = QPushButton(tr("btn_generate_barcode"))
        self.btn_gen_barcode.setProperty("class", "secondary_btn")
        self.btn_gen_barcode.clicked.connect(self._on_generate_barcode)
        ctrl_layout.addWidget(self.btn_gen_barcode)

        ctrl_layout.addStretch()

        self.btn_save_code = QPushButton("💾 Save QR / Barcode PNG")
        self.btn_save_code.setProperty("class", "accent_btn")
        self.btn_save_code.clicked.connect(self._save_active_code)
        self.btn_save_code.setEnabled(False)
        ctrl_layout.addWidget(self.btn_save_code)

        layout.addWidget(ctrl_frame)

        # Right Preview Canvas
        self.code_canvas = CheckerboardCanvas()
        layout.addWidget(self.code_canvas, stretch=1)

        self.active_code_img: Optional[Image.Image] = None
        return w

    def _on_generate_qr(self):
        txt = self.input_qr.text().strip()
        if txt:
            self.active_code_img = OfflineBarcodeQRStudio.generate_qr_code(txt)
            self.code_canvas.set_pixmap(self._pil_to_qpixmap(self.active_code_img), reset_view=True)
            self.btn_save_code.setEnabled(True)
            ToastOverlay(self, "Generated crisp vector QR Code!")

    def _on_generate_barcode(self):
        digits = self.input_barcode.text().strip()
        if digits:
            self.active_code_img = OfflineBarcodeQRStudio.generate_barcode(digits)
            self.code_canvas.set_pixmap(self._pil_to_qpixmap(self.active_code_img), reset_view=True)
            self.btn_save_code.setEnabled(True)
            ToastOverlay(self, "Generated Code128 Barcode!")

    def _save_active_code(self):
        if not self.active_code_img:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Code Image", "RZ_Code.png", "PNG (*.png)")
        if path:
            self.active_code_img.save(path, dpi=(300, 300))
            ToastOverlay(self, f"Saved code to {Path(path).name}")

    # =========================================================================
    # 4. Prepress DPI & CMYK Quality Checker Tab
    # =========================================================================
    def _build_prepress_check_tab(self) -> QWidget:
        w = QWidget()
        layout = QHBoxLayout(w)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        ctrl_frame = QFrame()
        ctrl_frame.setFixedWidth(340)
        ctrl_frame.setProperty("class", "card_panel")
        ctrl_layout = QVBoxLayout(ctrl_frame)
        ctrl_layout.setSpacing(10)

        self.btn_load_check_img = QPushButton("📂 Open Customer Photo")
        self.btn_load_check_img.setProperty("class", "primary_btn")
        self.btn_load_check_img.clicked.connect(self._load_check_image)
        ctrl_layout.addWidget(self.btn_load_check_img)

        # Target Print Size
        ctrl_layout.addWidget(QLabel("Target Print Format:"))
        self.combo_check_size = QComboBox()
        for k in ITEM_PRESETS_MM.keys():
            self.combo_check_size.addItem(k, k)
        self.combo_check_size.currentIndexChanged.connect(self._recalc_dpi)
        ctrl_layout.addWidget(self.combo_check_size)

        # DPI Quality Badge Indicator
        self.lbl_dpi_status = QLabel("Resolution: -- DPI")
        self.lbl_dpi_status.setStyleSheet("padding: 8px; border-radius: 6px; font-weight: bold; background: #334155;")
        ctrl_layout.addWidget(self.lbl_dpi_status)

        # 1-Click Offline Tools
        ctrl_layout.addWidget(QLabel("Offline Color & Resolution Enhancers:"))
        self.btn_auto_wb = QPushButton(tr("btn_auto_levels_wb"))
        self.btn_auto_wb.setProperty("class", "secondary_btn")
        self.btn_auto_wb.clicked.connect(self._apply_auto_wb)
        self.btn_auto_wb.setEnabled(False)
        ctrl_layout.addWidget(self.btn_auto_wb)

        self.btn_upscale = QPushButton(tr("btn_upscale_photo"))
        self.btn_upscale.setProperty("class", "accent_btn")
        self.btn_upscale.clicked.connect(self._apply_upscale)
        self.btn_upscale.setEnabled(False)
        ctrl_layout.addWidget(self.btn_upscale)

        ctrl_layout.addStretch()

        self.btn_export_cmyk = QPushButton(tr("btn_export_cmyk_pdf"))
        self.btn_export_cmyk.setProperty("class", "primary_btn")
        self.btn_export_cmyk.clicked.connect(self._export_cmyk_pdf)
        self.btn_export_cmyk.setEnabled(False)
        ctrl_layout.addWidget(self.btn_export_cmyk)

        layout.addWidget(ctrl_frame)

        # Right Canvas
        self.check_canvas = CheckerboardCanvas()
        layout.addWidget(self.check_canvas, stretch=1)

        self.current_check_img: Optional[Image.Image] = None
        return w

    def _load_check_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Photo", "", "Images (*.jpg *.png *.webp)")
        if path:
            self.current_check_img = Image.open(path)
            self.check_canvas.set_pixmap(self._pil_to_qpixmap(self.current_check_img), reset_view=True)
            self.btn_auto_wb.setEnabled(True)
            self.btn_upscale.setEnabled(True)
            self.btn_export_cmyk.setEnabled(True)
            self._recalc_dpi()
            ToastOverlay(self, f"Loaded: {Path(path).name} ({self.current_check_img.width}x{self.current_check_img.height} px)")

    def _recalc_dpi(self):
        if not self.current_check_img:
            return
        preset_key = self.combo_check_size.currentData()
        tw, th = ITEM_PRESETS_MM[preset_key]
        eval_res = PrepressQualityInspector.evaluate_dpi(self.current_check_img.width, self.current_check_img.height, tw, th)

        msg = eval_res["msg_km"] if i18n.current_language == "km" else eval_res["msg_en"]
        self.lbl_dpi_status.setText(msg)
        self.lbl_dpi_status.setStyleSheet(f"background-color: {eval_res['color']}; color: #FFFFFF; padding: 8px; border-radius: 6px; font-weight: bold;")

    def _apply_auto_wb(self):
        if not self.current_check_img:
            return
        corrected = PrepressQualityInspector.auto_white_balance_and_levels(self.current_check_img)
        self.current_check_img = corrected
        self.check_canvas.set_pixmap(self._pil_to_qpixmap(corrected))
        ToastOverlay(self, "Applied Auto White-Balance & Levels!")

    def _apply_upscale(self):
        if not self.current_check_img:
            return
        ToastOverlay(self, "Upscaling photo via Lanczos4 + Denoise + CLAHE...")
        upscaled = OfflinePhotoEnhancer.upscale_and_sharpen(self.current_check_img, scale=2.0)
        self.current_check_img = upscaled
        self.check_canvas.set_pixmap(self._pil_to_qpixmap(upscaled))
        self._recalc_dpi()
        ToastOverlay(self, f"Upscaled 2x to {upscaled.width}x{upscaled.height} px!")

    def _export_cmyk_pdf(self):
        if not self.current_check_img:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export CMYK Print PDF", "RZ_CMYK_Print.pdf", "PDF (*.pdf)")
        if path:
            cmyk_img = self.current_check_img.convert("CMYK")
            cmyk_img.save(path, "PDF", resolution=300)
            ToastOverlay(self, f"Saved CMYK Print PDF: {Path(path).name}")

    def _pil_to_qpixmap(self, pil_img: Image.Image) -> QPixmap:
        img_rgba = pil_img.convert("RGBA")
        data = img_rgba.tobytes("raw", "RGBA")
        qimg = QImage(data, img_rgba.width, img_rgba.height, QImage.Format_RGBA8888)
        return QPixmap.fromImage(qimg)

    def _retranslate_ui(self, lang: str):
        self.tabs.setTabText(0, tr("subtab_n_up"))
        self.tabs.setTabText(1, tr("subtab_bulk_badges"))
        self.tabs.setTabText(2, tr("subtab_qr_barcode"))
        self.tabs.setTabText(3, tr("subtab_prepress_dpi"))
        self.btn_export_pdf300.setText(tr("btn_export_pdf_300"))
        self.btn_export_pdf600.setText(tr("btn_export_pdf_600"))
        self.btn_load_excel.setText(tr("btn_load_excel"))
        self.btn_load_template.setText(tr("btn_load_template"))
        self.btn_batch_run.setText(tr("btn_batch_generate"))
        self.btn_gen_qr.setText(tr("btn_generate_qr"))
        self.btn_gen_barcode.setText(tr("btn_generate_barcode"))
        self.btn_auto_wb.setText(tr("btn_auto_levels_wb"))
        self.btn_upscale.setText(tr("btn_upscale_photo"))
        self.btn_export_cmyk.setText(tr("btn_export_cmyk_pdf"))
        self._recalc_dpi()
