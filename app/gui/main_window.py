import logging
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFileDialog, QSpinBox, QProgressBar, QPlainTextEdit,
    QMessageBox, QFormLayout
)

from app.core.config import DEFAULT_BATCH_SIZE, MAX_BATCH_SIZE
from app.gui.worker import ProcessWorker
from app.services.csv_service import validate_csv, count_csv_data_rows
from app.services.api_service import ApiService


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CSV API Client")
        self.resize(760, 600)
        self.worker = None
        self.logger = logging.getLogger("csv_api_client")
        self._build_ui()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        title = QLabel("CSV API Client")
        title.setStyleSheet("font-size: 22px; font-weight: 600;")
        layout.addWidget(title)

        form = QFormLayout()

        file_row = QHBoxLayout()
        self.file_input = QLineEdit()
        self.file_input.setPlaceholderText("Select a CSV file...")
        browse_button = QPushButton("Browse")
        browse_button.clicked.connect(self.browse_file)
        file_row.addWidget(self.file_input)
        file_row.addWidget(browse_button)
        form.addRow("CSV file:", file_row)

        self.endpoint_input = QLineEdit()
        self.endpoint_input.setPlaceholderText("https://api.example.com/records")
        form.addRow("HTTPS endpoint:", self.endpoint_input)

        self.username_input = QLineEdit()
        form.addRow("Basic Auth username:", self.username_input)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Basic Auth password:", self.password_input)

        self.batch_input = QSpinBox()
        self.batch_input.setRange(1, MAX_BATCH_SIZE)
        self.batch_input.setValue(DEFAULT_BATCH_SIZE)
        form.addRow("Batch size:", self.batch_input)

        layout.addLayout(form)

        button_row = QHBoxLayout()
        self.start_button = QPushButton("Start upload")
        self.start_button.clicked.connect(self.start_processing)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_processing)
        button_row.addWidget(self.start_button)
        button_row.addWidget(self.cancel_button)
        layout.addLayout(button_row)

        self.progress_label = QLabel("Ready")
        layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        layout.addWidget(QLabel("Activity log:"))
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        layout.addWidget(self.log_view)

        note = QLabel(
            "Credentials are used for this session only and are not saved."
        )
        note.setStyleSheet("color: gray;")
        layout.addWidget(note)

    def browse_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select CSV file", "", "CSV files (*.csv);;All files (*)"
        )
        if path:
            self.file_input.setText(path)

    def append_log(self, message):
        self.log_view.appendPlainText(message)
        self.logger.info(message)

    def start_processing(self):
        file_path = self.file_input.text().strip()
        endpoint = self.endpoint_input.text().strip()
        username = self.username_input.text()
        password = self.password_input.text()
        batch_size = self.batch_input.value()

        if not file_path or not Path(file_path).is_file():
            QMessageBox.warning(self, "CSV required", "Select an existing CSV file.")
            return
        if not endpoint.lower().startswith("https://"):
            QMessageBox.warning(
                self, "HTTPS required", "Enter an API endpoint beginning with https://."
            )
            return
        if not username or not password:
            QMessageBox.warning(
                self, "Credentials required", "Enter the Basic Auth username and password."
            )
            return

        try:
            validate_csv(file_path)
            rows = count_csv_data_rows(file_path)
        except Exception as exc:
            QMessageBox.critical(self, "Invalid CSV", str(exc))
            return

        if rows == 0:
            QMessageBox.information(self, "Empty CSV", "The CSV contains no data rows.")
            return

        api_service = ApiService(endpoint, username, password)
        self.worker = ProcessWorker(file_path, api_service, batch_size, self)
        self.worker.progress.connect(self.update_progress)
        self.worker.status.connect(self.append_log)
        self.worker.completed.connect(self.processing_completed)
        self.worker.fatal_error.connect(self.processing_failed)
        self.worker.finished.connect(self.worker_finished)

        self.start_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.progress_bar.setValue(0)
        self.progress_label.setText(f"Starting: {rows} row(s)")
        self.append_log(f"Starting upload: {rows} row(s), batch size {batch_size}.")
        self.worker.start()

    def update_progress(self, current, total):
        percent = int(current * 100 / total) if total else 0
        self.progress_bar.setValue(percent)
        self.progress_label.setText(f"Processed {current} / {total} rows ({percent}%)")

    def cancel_processing(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.cancel_button.setEnabled(False)
            self.append_log("Cancellation requested; current request will finish first.")

    def processing_completed(self, result):
        self.append_log(
            "Finished: "
            f"{result['successful_batches']} successful batch(es), "
            f"{result['failed_batches']} failed batch(es), "
            f"{result['processed_rows']} processed row(s)."
        )
        if result["cancelled"]:
            self.progress_label.setText("Cancelled")
        else:
            self.progress_label.setText("Completed")
        QMessageBox.information(
            self,
            "Upload summary",
            "Rows: {processed_rows}/{total_rows}\n"
            "Successful batches: {successful_batches}\n"
            "Failed batches: {failed_batches}\n"
            "Cancelled: {cancelled}".format(**result),
        )

    def processing_failed(self, message):
        self.append_log(f"Processing error: {message}")
        QMessageBox.critical(self, "Processing error", message)

    def worker_finished(self):
        self.start_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.worker = None

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(
                self,
                "Upload running",
                "Wait for the current upload to finish or cancel it before closing.",
            )
            event.ignore()
            return
        event.accept()
