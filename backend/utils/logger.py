"""
Application Logging Setup Utility
"""
import os
import logging
from logging.handlers import RotatingFileHandler


def setup_logger(app):
    """
    Configures the application logger with a rotating file handler.
    Log files are capped at MAX_BYTES and keep BACKUP_COUNT backups.
    """
    log_dir = app.config.get('LOG_DIR', os.path.join(app.root_path, '..', 'logs'))
    os.makedirs(log_dir, exist_ok=True)
    
    log_file = os.path.join(log_dir, 'vaanipariksha.log')

    # Handler: 5MB per file, 3 backups max
    max_bytes = app.config.get('LOG_MAX_BYTES', 5 * 1024 * 1024)
    backup_count = app.config.get('LOG_BACKUP_COUNT', 3)
    
    file_handler = RotatingFileHandler(log_file, maxBytes=max_bytes, backupCount=backup_count)
    
    # Format: [2026-02-26 22:15:30] [INFO] [werkzeug] Message...
    formatter = logging.Formatter(
        '[%(asctime)s] [%(levelname)s] [%(name)s] - %(message)s'
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(getattr(logging, app.config.get('LOG_LEVEL', 'INFO').upper()))

    # Apply to root Flask app logger
    app.logger.addHandler(file_handler)
    app.logger.setLevel(file_handler.level)

    # Optional: Also capture Werkzeug server logs
    werkzeug_logger = logging.getLogger('werkzeug')
    werkzeug_logger.addHandler(file_handler)
    werkzeug_logger.setLevel(file_handler.level)

    app.logger.info("VaaniPariksha Logger Initialized successfully.")
