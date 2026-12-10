import logging
from PySide6.QtCore import QThread, Signal

from app.core.processor import process_csv


class ProcessWorker(QThread):
    progress = Signal(int, int)
    status = Signal(str)
    completed = Signal(dict)
    fatal_error = Signal(str)

    def __init__(self, file_path, api_service, batch_size, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.api_service = api_service
        self.batch_size = batch_size
        self._cancel_requested = False
        self.logger = logging.getLogger("csv_api_client")

    def cancel(self):
        self._cancel_requested = True

    def is_cancelled(self):
        return self._cancel_requested

    def run(self):
        try:
            result = process_csv(
                self.file_path,
                self.api_service,
                self.batch_size,
                self.progress.emit,
                self.status.emit,
                self.is_cancelled,
            )
            self.completed.emit(result)
        except Exception as exc:
            self.logger.exception("Processing stopped by an unexpected error")
            self.fatal_error.emit(str(exc))
        finally:
            self.api_service.close()
