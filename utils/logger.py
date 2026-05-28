"""
Logging setup for DaNang Food Search.
Provides consistent logging across all modules.
"""

import logging
import sys
from pathlib import Path


def setup_logger(name="danang_food_search", level=logging.INFO, log_file=None):
    """
    Setup and return a configured logger.
    
    Args:
        name: Logger name
        level: Logging level (default: INFO)
        log_file: Optional file path to write logs
    
    Returns:
        logging.Logger: Configured logger instance
    """
    logger = logging.getLogger(name)
    
    # Avoid adding handlers multiple times
    if logger.handlers:
        return logger
    
    logger.setLevel(level)
    
    # Console handler with colored output
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    
    # Format: [TIME] LEVEL - module - message
    formatter = logging.Formatter(
        fmt="[%(asctime)s] %(levelname)-8s - %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Optional file handler
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(module_name):
    """
    Get a child logger for a specific module.
    
    Args:
        module_name: Name of the module (e.g., 'crawler', 'embedding')
    
    Returns:
        logging.Logger: Logger for the module
    """
    return logging.getLogger(f"danang_food_search.{module_name}")
