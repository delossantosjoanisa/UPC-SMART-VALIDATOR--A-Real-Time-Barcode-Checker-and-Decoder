import sys
import os
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QListWidget, QListWidgetItem,
    QDialog, QComboBox, QFileDialog, QMessageBox, QProgressDialog,
    QGroupBox, QFrame, QSplitter, QScrollArea
)
from PySide6.QtCore import Qt, QTimer, Signal, QThread
from PySide6.QtGui import QIcon, QPixmap, QFont, QImage, QTextCursor
import cv2
from validator import UPCValidator
from generator import UPCGenerator
from history_manager import HistoryManager
from scanner import BarcodeScanner

class ScannerThread(QThread):
    barcode_found = Signal(str)
    frame_ready = Signal(object)

    def __init__(self, scanner):
        super().__init__()
        self.scanner = scanner
        self.running = False

    def run(self):
        self.running = True
        self.scanner.start_camera()

        while self.running:
            frame = self.scanner.get_frame()
            if frame is not None:
                frame_with_boxes = self.scanner.draw_barcode_box(frame.copy())
                self.frame_ready.emit(frame_with_boxes)

                # Checking ng barcode
                barcode_data, _ = self.scanner.scan_barcode(frame)
                if barcode_data:
                    self.barcode_found.emit(barcode_data)
                    self.running = False
                    break

            self.msleep(50)

        self.scanner.stop_camera()

    def stop(self):
        self.running = False


class ScannerDialog(QDialog):
    def __init__(self, scanner, parent=None):
        super().__init__(parent)
        self.scanner = scanner
        self.scanned_upc = None
        self.scanner_thread = None

        self.setWindowTitle("Scan Barcode")
        self.setModal(True)
        self.resize(800, 600)

        self.init_ui()
        self.start_scanning()

    def init_ui(self):
        layout = QVBoxLayout()

        title = QLabel("Position barcode in front of camera")
        title.setStyleSheet("font-size: 16px; font-weight: 600;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        self.camera_label = QLabel()
        self.camera_label.setMinimumSize(640, 480)
        self.camera_label.setAlignment(Qt.AlignCenter)
        self.camera_label.setStyleSheet("background-color: #000000; border-radius: 8px;")
        layout.addWidget(self.camera_label)

        self.status_label = QLabel("Scanning...")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.cancel_scan)
        layout.addWidget(cancel_btn)

        self.setLayout(layout)

    def start_scanning(self):
        self.scanner_thread = ScannerThread(self.scanner)
        self.scanner_thread.barcode_found.connect(self.on_barcode_found)
        self.scanner_thread.frame_ready.connect(self.update_frame)
        self.scanner_thread.start()

    def update_frame(self, frame):
        if frame is not None:
            height, width, channel = frame.shape
            bytes_per_line = 3 * width
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            q_image = QImage(rgb_frame.data, width, height, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(q_image)

            scaled_pixmap = pixmap.scaled(
                self.camera_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.camera_label.setPixmap(scaled_pixmap)

    def on_barcode_found(self, upc):
        self.scanned_upc = upc
        self.status_label.setText(f"Barcode found: {upc}")
        QTimer.singleShot(500, self.accept)

    def cancel_scan(self):
        if self.scanner_thread:
            self.scanner_thread.stop()
            self.scanner_thread.wait()
        self.reject()

    def closeEvent(self, event):
        if self.scanner_thread:
            self.scanner_thread.stop()
            self.scanner_thread.wait()
        event.accept()


class SettingsDialog(QDialog):
    def __init__(self, history_manager, parent=None):
        super().__init__(parent)
        self.history_manager = history_manager

        self.setWindowTitle("Settings")
        self.setModal(True)
        self.resize(500, 400)

        self.init_ui()
        self.load_settings()

    def init_ui(self):
        layout = QVBoxLayout()

        title = QLabel("⚙️ Settings")
        title.setStyleSheet("font-size: 28px; font-weight: 700;")
        layout.addWidget(title)

        theme_group = QGroupBox("🌓 Theme Mode")
        theme_layout = QVBoxLayout()

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Light Mode ☀️", "Dark Mode 🌙"])
        theme_layout.addWidget(self.theme_combo)

        theme_group.setLayout(theme_layout)
        layout.addWidget(theme_group)

        camera_group = QGroupBox("🎥 Camera Selection")
        camera_layout = QVBoxLayout()

        self.camera_combo = QComboBox()
        "detects camera"
        scanner = BarcodeScanner()
        cameras = scanner.get_available_cameras()
        for idx, name in cameras:
            self.camera_combo.addItem(name, idx)

        camera_layout.addWidget(self.camera_combo)
        camera_group.setLayout(camera_layout)
        layout.addWidget(camera_group)

        path_group = QGroupBox("💾 Export Save Path")
        path_layout = QHBoxLayout()

        self.path_edit = QLineEdit()
        path_layout.addWidget(self.path_edit)

        browse_btn = QPushButton("Browse")
        browse_btn.clicked.connect(self.browse_path)
        path_layout.addWidget(browse_btn)

        path_group.setLayout(path_layout)
        layout.addWidget(path_group)

        button_layout = QHBoxLayout()

        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_settings)
        button_layout.addWidget(save_btn)

        cancel_btn = QPushButton("Cancel")
        theme = self.history_manager.get_setting('theme', 'light')
        if theme == 'dark':
            cancel_btn.setStyleSheet("background-color: #2c2c2e; color: #0a84ff; border: 2px solid #0a84ff;")
        else:
            cancel_btn.setStyleSheet("background-color: #f5f5f7; color: #007aff; border: 2px solid #007aff;")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)

        layout.addLayout(button_layout)

        self.setLayout(layout)

    def load_settings(self):
        theme = self.history_manager.get_setting('theme', 'light')
        self.theme_combo.setCurrentIndex(0 if theme == 'light' else 1)

        camera_idx = self.history_manager.get_setting('camera_index', 0)
        for i in range(self.camera_combo.count()):
            if self.camera_combo.itemData(i) == camera_idx:
                self.camera_combo.setCurrentIndex(i)
                break

        save_path = self.history_manager.get_setting('save_path', str(Path.home() / 'Documents'))
        self.path_edit.setText(save_path)

    def browse_path(self):
        path = QFileDialog.getExistingDirectory(self, "Select Save Directory")
        if path:
            self.path_edit.setText(path)

    def save_settings(self):
        theme = 'light' if self.theme_combo.currentIndex() == 0 else 'dark'
        self.history_manager.set_setting('theme', theme)

        camera_idx = self.camera_combo.currentData()
        self.history_manager.set_setting('camera_index', camera_idx)

        save_path = self.path_edit.text()
        self.history_manager.set_setting('save_path', save_path)

        self.accept()


class UPCValidatorApp(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("UPC Validator")
        self.setMinimumSize(1200, 800)

        icon_path = self.get_resource_path('logo.ico')
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.history_manager = HistoryManager()
        self.validator = UPCValidator()
        self.generator = UPCGenerator()
        self.scanner = BarcodeScanner()

        self.current_upc = None

        self.apply_theme()

        self.init_ui()

        self.load_history()

    def apply_button_style(self, button, style_type):
        theme = self.history_manager.get_setting('theme', 'light')

        if style_type == 'secondary':
            if theme == 'dark':
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #2c2c2e;
                        color: #0a84ff;
                        border: 2px solid #0a84ff;
                    }
                    QPushButton:hover {
                        background-color: #38383a;
                    }
                """)
            else:
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #f5f5f7;
                        color: #007aff;
                        border: 2px solid #007aff;
                    }
                    QPushButton:hover {
                        background-color: #e5e5e7;
                    }
                """)
        elif style_type == 'danger':
            if theme == 'dark':
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #ff453a;
                        color: #ffffff;
                    }
                    QPushButton:hover {
                        background-color: #e0371e;
                    }
                """)
            else:
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #ff3b30;
                        color: #ffffff;
                    }
                    QPushButton:hover {
                        background-color: #d32f2f;
                    }
                """)
        elif style_type == 'success':
            if theme == 'dark':
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #32d74b;
                        color: #ffffff;
                    }
                    QPushButton:hover {
                        background-color: #28b83f;
                    }
                """)
            else:
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #34c759;
                        color: #ffffff;
                    }
                    QPushButton:hover {
                        background-color: #28a745;
                    }
                """)
        elif style_type == 'icon':
            if theme == 'dark':
                button.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        border-radius: 16px;
                        padding: 6px;
                        min-width: 32px;
                        min-height: 32px;
                        color: #f5f5f7;
                    }
                    QPushButton:hover {
                        background-color: #38383a;
                    }
                """)
            else:
                button.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        border-radius: 16px;
                        padding: 6px;
                        min-width: 32px;
                        min-height: 32px;
                        color: #1d1d1f;
                    }
                    QPushButton:hover {
                        background-color: #e5e5e7;
                    }
                """)

    def apply_label_style(self, label, style_type):
        theme = self.history_manager.get_setting('theme', 'light')
        base_color = '#f5f5f7' if theme == 'dark' else '#1d1d1f'

        if style_type == 'title':
            label.setStyleSheet(f"""
                QLabel {{
                    font-size: 28px;
                    font-weight: 700;
                    color: {base_color};
                }}
            """)
        elif style_type == 'subtitle':
            label.setStyleSheet(f"""
                QLabel {{
                    font-size: 16px;
                    font-weight: 600;
                    color: {base_color};
                }}
            """)
        elif style_type == 'valid':
            valid_color = '#32d74b' if theme == 'dark' else '#34c759'
            label.setStyleSheet(f"""
                QLabel {{
                    color: {valid_color};
                    font-weight: 600;
                    font-size: 16px;
                }}
            """)
        elif style_type == 'invalid':
            invalid_color = '#ff453a' if theme == 'dark' else '#ff3b30'
            label.setStyleSheet(f"""
                QLabel {{
                    color: {invalid_color};
                    font-weight: 600;
                    font-size: 16px;
                }}
            """)

    def get_resource_path(self, relative_path):
        try:
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")

        return os.path.join(base_path, relative_path)

    def apply_theme(self):
        theme = self.history_manager.get_setting('theme', 'light')

        if theme == 'dark':
            stylesheet_file = 'style_dark.qss'
        else:
            stylesheet_file = 'style.qss'

        qss_path = self.get_resource_path(stylesheet_file)

        if os.path.exists(qss_path):
            with open(qss_path, 'r', encoding='utf-8') as f:
                self.setStyleSheet(f.read())
        else:
            print(f"Warning: Could not find stylesheet at {qss_path}")

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)

        header_layout = QHBoxLayout()

        title = QLabel("UPC Validator")
        self.apply_label_style(title, 'title')
        header_layout.addWidget(title)

        header_layout.addStretch()

        settings_btn = QPushButton("⚙️")
        self.apply_button_style(settings_btn, 'icon')
        settings_btn.setToolTip("Settings")
        settings_btn.clicked.connect(self.open_settings)
        header_layout.addWidget(settings_btn)

        main_layout.addLayout(header_layout)

        splitter = QSplitter(Qt.Horizontal)

        left_widget = QWidget()
        left_layout = QVBoxLayout()
        left_widget.setLayout(left_layout)

        input_group = QGroupBox("📝 UPC Code Input")
        input_layout = QVBoxLayout()

        self.upc_input = QLineEdit()
        self.upc_input.setPlaceholderText("Enter 12-digit UPC code...")
        self.upc_input.setMaxLength(12)
        self.upc_input.returnPressed.connect(self.validate_upc)
        input_layout.addWidget(self.upc_input)

        button_layout = QHBoxLayout()

        validate_btn = QPushButton("✓ Validate")
        validate_btn.clicked.connect(self.validate_upc)
        button_layout.addWidget(validate_btn)

        clear_btn = QPushButton("Clear")
        self.apply_button_style(clear_btn, 'secondary')
        clear_btn.clicked.connect(self.clear_all)
        button_layout.addWidget(clear_btn)

        input_layout.addLayout(button_layout)

        button_layout2 = QHBoxLayout()

        generate_btn = QPushButton("🎲 Generate Random UPC")
        self.apply_button_style(generate_btn, 'success')
        generate_btn.clicked.connect(self.generate_random_upc)
        button_layout2.addWidget(generate_btn)

        scan_btn = QPushButton("📷 Scan Barcode")
        scan_btn.clicked.connect(self.scan_barcode)
        button_layout2.addWidget(scan_btn)

        input_layout.addLayout(button_layout2)

        batch_btn = QPushButton("📂 Batch Validate from CSV")
        self.apply_button_style(batch_btn, 'secondary')
        batch_btn.clicked.connect(self.batch_validate)
        input_layout.addWidget(batch_btn)

        input_group.setLayout(input_layout)
        left_layout.addWidget(input_group)

        results_group = QGroupBox("📊 Validation Results")
        results_layout = QVBoxLayout()

        self.result_label = QLabel("Enter a UPC code to validate")
        self.result_label.setAlignment(Qt.AlignCenter)
        self.apply_label_style(self.result_label, 'subtitle')
        results_layout.addWidget(self.result_label)

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setMinimumHeight(400)
        self.result_text.setLineWrapMode(QTextEdit.WidgetWidth)
        results_layout.addWidget(self.result_text)

        self.show_barcode_btn = QPushButton("📊 Show Barcode")
        self.apply_button_style(self.show_barcode_btn, 'secondary')
        self.show_barcode_btn.clicked.connect(self.show_barcode_manually)
        self.show_barcode_btn.setVisible(False)  # Hidden by default
        results_layout.addWidget(self.show_barcode_btn)

        results_group.setLayout(results_layout)
        left_layout.addWidget(results_group)

        self.barcode_group = QGroupBox("📊 Generated Barcode")
        barcode_layout = QVBoxLayout()

        self.barcode_label = QLabel()
        self.barcode_label.setAlignment(Qt.AlignCenter)
        self.barcode_label.setMinimumHeight(120)
        self.barcode_label.setMaximumHeight(180)
        barcode_layout.addWidget(self.barcode_label)

        barcode_btn_layout = QHBoxLayout()

        self.save_barcode_btn = QPushButton("💾 Save Barcode")
        self.save_barcode_btn.clicked.connect(self.save_barcode)
        barcode_btn_layout.addWidget(self.save_barcode_btn)

        self.remove_barcode_btn = QPushButton("🗑️ Remove Barcode")
        self.apply_button_style(self.remove_barcode_btn, 'danger')
        self.remove_barcode_btn.clicked.connect(self.remove_barcode)
        barcode_btn_layout.addWidget(self.remove_barcode_btn)

        barcode_layout.addLayout(barcode_btn_layout)

        self.barcode_group.setLayout(barcode_layout)
        self.barcode_group.setVisible(False)
        left_layout.addWidget(self.barcode_group)

        splitter.addWidget(left_widget)

        right_widget = QWidget()
        right_layout = QVBoxLayout()
        right_widget.setLayout(right_layout)

        history_group = QGroupBox("📜 Validation History")
        history_layout = QVBoxLayout()

        self.history_list = QListWidget()
        self.history_list.itemClicked.connect(self.on_history_clicked)
        history_layout.addWidget(self.history_list)

        history_btn_layout = QHBoxLayout()

        clear_history_btn = QPushButton("🧹 Clear History")
        self.apply_button_style(clear_history_btn, 'danger')
        clear_history_btn.clicked.connect(self.clear_history)
        history_btn_layout.addWidget(clear_history_btn)

        export_btn = QPushButton("💾 Export to CSV")
        export_btn.clicked.connect(self.export_history)
        history_btn_layout.addWidget(export_btn)

        history_layout.addLayout(history_btn_layout)

        history_group.setLayout(history_layout)
        right_layout.addWidget(history_group)

        splitter.addWidget(right_widget)

        splitter.setSizes([700, 500])

        main_layout.addWidget(splitter)

    def validate_upc(self, show_barcode=True):
        upc_code = self.upc_input.text().strip()

        if not upc_code:
            QMessageBox.warning(self, "Input Required", "Please enter a UPC code.")
            return

        result = self.validator.validate(upc_code)

        if result['valid']:
            self.result_label.setText("✅ VALID UPC")
            self.apply_label_style(self.result_label, 'valid')
        else:
            self.result_label.setText("❌ INVALID UPC")
            self.apply_label_style(self.result_label, 'invalid')

        self.result_text.setPlainText('\n'.join(result['steps']))
        cursor = self.result_text.textCursor()
        cursor.movePosition(QTextCursor.Start)
        self.result_text.setTextCursor(cursor)
        self.result_text.ensureCursorVisible()

        self.history_manager.add_validation(upc_code, result['valid'], result['sum'])
        self.load_history()

        if result['valid'] and show_barcode:
            self.display_barcode(upc_code)
            self.barcode_group.setVisible(True)
            self.show_barcode_btn.setVisible(False)
        elif result['valid'] and not show_barcode:
            self.barcode_group.setVisible(False)
            self.show_barcode_btn.setVisible(True)
        else:
            self.barcode_group.setVisible(False)
            self.show_barcode_btn.setVisible(False)

        self.current_upc = upc_code

    def display_barcode(self, upc_code):
        try:
            barcode_bytes = self.generator.get_barcode_bytes(upc_code)
            pixmap = QPixmap()
            pixmap.loadFromData(barcode_bytes)

            scaled_pixmap = pixmap.scaled(
                400, 150,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.barcode_label.setPixmap(scaled_pixmap)
        except Exception as e:
            print(f"Error displaying barcode: {e}")

    def clear_all(self):
        self.upc_input.clear()
        self.result_label.setText("Enter a UPC code to validate")
        self.apply_label_style(self.result_label, 'subtitle')
        self.result_text.clear()
        self.barcode_group.setVisible(False)
        self.barcode_label.clear()
        self.show_barcode_btn.setVisible(False)
        self.current_upc = None

    def remove_barcode(self):
        self.barcode_group.setVisible(False)
        self.barcode_label.clear()
        if self.current_upc:
            self.show_barcode_btn.setVisible(True)

    def show_barcode_manually(self):
        if self.current_upc:
            result = self.validator.validate(self.current_upc)
            if result['valid']:
                self.display_barcode(self.current_upc)
                self.barcode_group.setVisible(True)
                self.show_barcode_btn.setVisible(False)

    def generate_random_upc(self):
        upc = self.generator.generate_random_upc()
        self.upc_input.setText(upc)
        self.validate_upc()

    def scan_barcode(self):
        camera_idx = self.history_manager.get_setting('camera_index', 0)
        self.scanner.set_camera(camera_idx)

        dialog = ScannerDialog(self.scanner, self)
        if dialog.exec() == QDialog.Accepted and dialog.scanned_upc:
            self.upc_input.setText(dialog.scanned_upc)
            self.validate_upc(show_barcode=False)

    def batch_validate(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Open CSV File", "", "CSV Files (*.csv)"
        )

        if not filename:
            return

        upcs = self.history_manager.import_from_csv(filename)

        if not upcs:
            QMessageBox.warning(self, "No UPCs Found", "No valid UPC codes found in the CSV file.")
            return

        results = []
        progress = QProgressDialog("Validating UPCs...", "Cancel", 0, len(upcs), self)
        progress.setWindowModality(Qt.WindowModal)

        for i, upc in enumerate(upcs):
            if progress.wasCanceled():
                break

            result = self.validator.validate(upc)
            results.append({
                'upc': upc,
                'valid': result['valid'],
                'sum': result['sum'],
                'message': result['message']
            })

            self.history_manager.add_validation(upc, result['valid'], result['sum'])

            progress.setValue(i + 1)

        progress.close()
        self.load_history()

        reply = QMessageBox.question(
            self, "Export Results",
            f"Validated {len(results)} UPCs. Export results to CSV?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            save_path = self.history_manager.get_setting('save_path', str(Path.home() / 'Documents'))
            filename, _ = QFileDialog.getSaveFileName(
                self, "Save Results", save_path, "CSV Files (*.csv)"
            )

            if filename:
                if self.history_manager.export_batch_results(results, filename):
                    QMessageBox.information(self, "Success", "Results exported successfully!")

    def load_history(self):
        self.history_list.clear()

        history = self.history_manager.get_history(50)

        for entry in history:
            status = "✅" if entry['valid'] else "❌"
            item_text = f"{status} {entry['upc']} - {entry['date']} {entry['time']}"

            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, entry)
            self.history_list.addItem(item)

    def on_history_clicked(self, item):
        entry = item.data(Qt.UserRole)
        self.upc_input.setText(entry['upc'])
        self.validate_upc()

    def clear_history(self):
        reply = QMessageBox.question(
            self, "Clear History",
            "Are you sure you want to clear all validation history?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.history_manager.clear_history()
            self.load_history()
            QMessageBox.information(self, "Success", "History cleared successfully!")

    def export_history(self):
        if not self.history_manager.get_history():
            QMessageBox.warning(self, "No History", "No validation history to export.")
            return

        save_path = self.history_manager.get_setting('save_path', str(Path.home() / 'Documents'))
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export History", save_path, "CSV Files (*.csv)"
        )

        if filename:
            if self.history_manager.export_to_csv(filename):
                QMessageBox.information(self, "Success", "History exported successfully!")

    def save_barcode(self):
        if not self.current_upc:
            return

        save_path = self.history_manager.get_setting('save_path', str(Path.home() / 'Documents'))
        filename, _ = QFileDialog.getSaveFileName(
            self, "Save Barcode",
            os.path.join(save_path, f"barcode_{self.current_upc}.png"),
            "PNG Files (*.png);;JPEG Files (*.jpg)"
        )

        if filename:
            try:
                self.generator.save_barcode(self.current_upc, filename)
                QMessageBox.information(self, "Success", "Barcode saved successfully!")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save barcode: {e}")

    def open_settings(self):
        dialog = SettingsDialog(self.history_manager, self)
        if dialog.exec() == QDialog.Accepted:
            # Reapply theme
            self.apply_theme()
            QMessageBox.information(self, "Settings Saved", "Settings have been saved successfully!")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("UPC Validator")
    app.setOrganizationName("UPC Validator")

    def get_resource_path(relative_path):
        try:
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")
        return os.path.join(base_path, relative_path)

    icon_path = get_resource_path('logo.ico')
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    window = UPCValidatorApp()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()