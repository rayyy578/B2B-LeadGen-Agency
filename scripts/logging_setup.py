"""
Centralized Logging System
Structured logging for all scripts with file rotation, levels, and context.

Usage:
    from logging_setup import get_logger
    logger = get_logger('scrape_apollo')
    logger.info('Starting scrape', extra={'limit': 100})
"""

import os
import sys
import json
import logging
import logging.handlers
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS_DIR = os.path.join(BASE_DIR, "logs")

LOG_LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}

DEFAULT_LEVEL = "INFO"


class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        if hasattr(record, "extra"):
            log_entry["extra"] = record.extra

        if record.exc_info and record.exc_info[0]:
            log_entry["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_entry)


class ConsoleFormatter(logging.Formatter):
    LEVEL_COLORS = {
        "DEBUG": "\033[36m",
        "INFO": "\033[32m",
        "WARNING": "\033[33m",
        "ERROR": "\033[31m",
        "CRITICAL": "\033[41m",
    }
    RESET = "\033[0m"
    BOLD = "\033[1m"

    def format(self, record):
        color = self.LEVEL_COLORS.get(record.levelname, "")
        level_padded = f"[{record.levelname:<8}]"
        msg = f"{color}{level_padded}{self.RESET} {record.getMessage()}"

        if hasattr(record, "extra"):
            extra = record.extra
            extra_str = " ".join(f"{k}={v}" for k, v in extra.items() if not k.startswith("_"))
            if extra_str:
                msg += f" {self.BOLD}({extra_str}){self.RESET}"

        return msg


def setup_logging(level: str = None, log_to_file: bool = True, log_to_console: bool = True):
    level = level or os.environ.get("LOG_LEVEL", DEFAULT_LEVEL)
    log_level = LOG_LEVELS.get(level.upper(), logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Clear existing handlers
    root_logger.handlers.clear()

    if log_to_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_handler.setFormatter(ConsoleFormatter())
        root_logger.addHandler(console_handler)

    if log_to_file:
        os.makedirs(LOGS_DIR, exist_ok=True)
        file_handler = logging.handlers.RotatingFileHandler(
            os.path.join(LOGS_DIR, "leadgen.log"),
            maxBytes=10 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(JSONFormatter())
        root_logger.addHandler(file_handler)

    return root_logger


def get_logger(name: str, level: str = None):
    logger = logging.getLogger(name)

    if level:
        logger.setLevel(LOG_LEVELS.get(level.upper(), logging.INFO))

    return logger


class LoggerMixin:
    """Mixin to add logging to any class."""
    @property
    def logger(self):
        if not hasattr(self, "_logger"):
            self._logger = get_logger(self.__class__.__name__)
        return self._logger

    def log_info(self, msg, **extra):
        self.logger.info(msg, extra={"extra": extra})

    def log_error(self, msg, **extra):
        self.logger.error(msg, extra={"extra": extra})

    def log_warning(self, msg, **extra):
        self.logger.warning(msg, extra={"extra": extra})

    def log_debug(self, msg, **extra):
        self.logger.debug(msg, extra={"extra": extra})


def get_recent_logs(lines: int = 50, level: str = None) -> list:
    log_path = os.path.join(LOGS_DIR, "leadgen.log")
    if not os.path.exists(log_path):
        return []

    entries = []
    with open(log_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entry = json.loads(line)
                    if level and entry.get("level", "").upper() != level.upper():
                        continue
                    entries.append(entry)
                except json.JSONDecodeError:
                    pass

    return entries[-lines:]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Logging System")
    parser.add_argument("--view", type=int, default=20, help="Show recent log entries")
    parser.add_argument("--level", help="Filter by level (INFO, WARNING, ERROR)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    setup_logging()

    entries = get_recent_logs(args.view, args.level)
    if args.json:
        print(json.dumps(entries, indent=2))
    else:
        if entries:
            print(f"\nRecent Logs ({len(entries)} entries):")
            for e in entries:
                print(f"  [{e.get('timestamp','')[:19]}] [{e.get('level',''):<8}] {e.get('message','')}")
        else:
            print("No log entries found")
