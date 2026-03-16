"""Logging and audit trail for OSINT Tool Enhanced"""

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


class AuditLogger:
    """Audit logger for tracking OSINT operations"""

    def __init__(self, log_dir: str = '.osinttool-audit'):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self.log_file = self.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"

    def log(self, operation: str, target: Optional[str] = None, **kwargs) -> None:
        """Log an audit event"""
        event = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'operation': operation,
            'target': self._redact(target) if target else None,
            **kwargs
        }

        with open(self.log_file, 'a') as f:
            f.write(json.dumps(event) + '\n')

    def _redact(self, value: str) -> str:
        """Redact sensitive parts of values"""
        if '@' in value:  # Email
            local, domain = value.split('@', 1)
            return f"{local[:1]}***@{domain}"
        elif len(value) >= 10 and value.isdigit():  # Phone
            return f"***{value[-4:]}"
        else:
            return value[:8] + '***' if len(value) > 8 else value


_audit_logger: Optional[AuditLogger] = None


def get_audit_logger() -> AuditLogger:
    """Get singleton audit logger instance"""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger


def setup_logging(level: str = 'INFO', log_file: Optional[str] = None) -> None:
    """Setup application logging"""
    log_level = getattr(logging, level.upper(), logging.INFO)

    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    simple_formatter = logging.Formatter('%(levelname)s: %(message)s')

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(simple_formatter)

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.addHandler(console_handler)

    # File handler (optional)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(file_handler)

    # Suppress verbose third-party loggers
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('PIL').setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance"""
    return logging.getLogger(name)


class StructuredLogger:
    """Logger with structured data support"""

    def __init__(self, name: str):
        self.logger = logging.getLogger(name)

    def log(self, level: str, message: str, **kwargs) -> None:
        """Log with structured data"""
        if kwargs:
            message = f"{message} | {json.dumps(kwargs)}"

        log_method = getattr(self.logger, level.lower(), self.logger.info)
        log_method(message)

    def info(self, message: str, **kwargs) -> None:
        self.log('info', message, **kwargs)

    def warning(self, message: str, **kwargs) -> None:
        self.log('warning', message, **kwargs)

    def error(self, message: str, **kwargs) -> None:
        self.log('error', message, **kwargs)

    def debug(self, message: str, **kwargs) -> None:
        self.log('debug', message, **kwargs)
