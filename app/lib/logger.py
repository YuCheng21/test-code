import logging
from pathlib import Path
from datetime import datetime, timedelta
import sys

sys.path.append(str(Path(__file__).parent.parent.parent))
from app.lib.settings import Settings

settings = Settings()


# class LatestHandler(logging.FileHandler):
#     def __init__(self, filename):
#         self.filename = filename
#         super().__init__(filename, mode='w', encoding=None, delay=False)
#         self.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
#         self.setLevel(logging.DEBUG)
#         self.addFilter(logging.Filter())


class UnitRotatingFileHandler(logging.FileHandler):
    MINUTE_FORMAT = '%Y-%m-%d_%H-%M'
    HOUR_FORMAT = '%Y-%m-%d_%H'
    DAY_FORMAT = '%Y-%m-%d'

    def __init__(self, category, folder_path, unit_format=HOUR_FORMAT, retention_days=settings.logger.retention_days):
        self.category = category
        self.folder_path = Path(folder_path)
        self.retention_minutes = retention_days * 24 * 60  # 將保留天數轉換為分鐘數

        self.set_unit_format(unit_format)

        self.unit = datetime.now().strftime(self.unit_format)
        self.unit_group = datetime.now().strftime(self.unit_group_format)

        self.stream = None
        super().__init__(self.file_path, mode='a', encoding='utf-8', delay=False)

        # self.latest_log = self.folder_path.joinpath('latest.log')
        # self.latest_log_handler = LatestHandler(self.latest_log)

    def emit(self, record):
        now = datetime.now()
        if now.strftime(self.unit_format) != self.unit:
            self.unit = now.strftime(self.unit_format)
            self.unit_group = now.strftime(self.unit_group_format)

            self.stream.close()
            self.baseFilename = self.file_path
            self.stream = self._open()

            self.delete_old_logs()  # 切換日誌檔案後刪除過期日誌

        #     self.latest_log_handler.close()
        #     self.latest_log_handler = LatestHandler(self.latest_log)

        # self.latest_log_handler.emit(record)

        super().emit(record)

    def set_unit_format(self, unit_format):
        if unit_format == self.MINUTE_FORMAT:
            self.unit_format = self.MINUTE_FORMAT
            self.unit_group_format = self.HOUR_FORMAT
        elif unit_format == self.HOUR_FORMAT:
            self.unit_format = self.HOUR_FORMAT
            self.unit_group_format = self.DAY_FORMAT
        else:
            raise ValueError('Invalid unit format')

    @property
    def file_path(self) -> Path:
        log_path = self.folder_path.joinpath(self.unit_group, self.category, f'{self.unit}.log')
        log_path.parent.mkdir(parents=True, exist_ok=True)
        return log_path

    def delete_old_logs(self):
        """刪除超過保留天數的日誌檔案"""
        cutoff_date = datetime.now() - timedelta(minutes=self.retention_minutes)
        for log_file in self.folder_path.glob(f'**/{self.category}/**/*.log'):
            try:
                log_date_str = log_file.stem
                log_date = datetime.strptime(log_date_str, self.unit_format)
                if log_date < cutoff_date:
                    log_file.unlink()
            except ValueError:
                # 忽略無法解析的檔名
                continue


class Logger:
    CRITICAL = logging.CRITICAL
    FATAL = CRITICAL
    ERROR = logging.ERROR
    WARNING = logging.WARNING
    WARN = WARNING
    INFO = logging.INFO
    DEBUG = logging.DEBUG
    NOTSET = logging.NOTSET

    def __init__(self, folder_path=settings.logger.folder_path):
        self.folder_path = folder_path

        self.root_logger = logging.getLogger()

    def set_level(self, level):
        self.root_logger.setLevel(level)

    def __call__(self, category='main') -> logging.Logger:
        logger = logging.getLogger(category)
        return logger

    def create_logger(self, category, stdout=False, file=True):
        logger = logging.getLogger(category)
        # logger.setLevel(logging.DEBUG)

        if stdout:
            logger.addHandler(self._console_handler())
        if file:
            logger.addHandler(self._unit_rotating_file_handler(category))

        return logger

    def _console_handler(self):
        handler = logging.StreamHandler(sys.stderr)
        formatter = logging.Formatter(
            fmt='%(asctime)s [%(levelname)s] %(message)s',
        )
        formatter.default_time_format = '%Y-%m-%d %H:%M:%S'
        formatter.default_msec_format = '%s.%03d'
        handler.setFormatter(formatter)
        # handler.setLevel(logging.DEBUG)
        return handler

    def _unit_rotating_file_handler(self, category):
        # handler = UnitRotatingFileHandler(category, self.folder_path, UnitRotatingFileHandler.MINUTE_FORMAT)
        handler = UnitRotatingFileHandler(category, self.folder_path)
        formatter = logging.Formatter(
            fmt='%(asctime)s [%(levelname)s] %(message)s',
        )
        formatter.default_time_format = '%Y-%m-%d %H:%M:%S'
        formatter.default_msec_format = '%s.%03d'
        handler.setFormatter(formatter)
        # handler.setLevel(logging.DEBUG)
        return handler


if __name__ == "__main__":
    import time

    logger = Logger()
    category = 'main'
    main_logger = logger(category=category)
    logger.create_logger(category=category)
    while True:
        main_logger.error(msg="error")
        time.sleep(1)
