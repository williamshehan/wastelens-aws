# src/logger_setup.py

import logging
import os
from datetime import datetime


def setup_logger(log_folder: str = "logs") -> logging.Logger:
    """
    Creates and configures the application logger.

    Outputs to:
      - Console (INFO level and above)
      - Log file in the logs folder (DEBUG level and above)

    Args:
        log_folder: Path to folder where log files are saved.

    Returns:
        Configured Logger instance.
    """

    # Create logs folder if it does not exist
    os.makedirs(log_folder, exist_ok=True)

    # Build log filename using current timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = os.path.join(log_folder, f"scan_{timestamp}.log")

    # Create logger
    logger = logging.getLogger("aws_waste_finder")
    logger.setLevel(logging.DEBUG)

    # Prevent duplicate handlers if setup_logger is called more than once
    if logger.handlers:
        return logger

    # --- Console Handler ---
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        fmt="%(asctime)s  %(levelname)-8s  %(message)s",
        datefmt="%H:%M:%S"
    )
    console_handler.setFormatter(console_format)

    # --- File Handler ---
    file_handler = logging.FileHandler(log_filename, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_format = logging.Formatter(
        fmt="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    file_handler.setFormatter(file_format)

    # Attach handlers
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    logger.debug(f"Logger initialized. Log file: {log_filename}")

    return logger