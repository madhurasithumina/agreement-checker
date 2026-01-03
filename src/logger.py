"""
Centralized Logging Module
Provides structured logging with rotation and retention policies
"""

import sys
from pathlib import Path
from loguru import logger
from src.config import config


def setup_logger():
    """Configure application logger with file and console outputs"""
    
    # Remove default logger
    logger.remove()
    
    # Console logger with color
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="DEBUG" if config.debug else "INFO",
        colorize=True
    )
    
    # File logger with rotation
    log_file = config.logs_dir / "app.log"
    logger.add(
        log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="INFO",
        rotation="10 MB",
        retention="30 days",
        compression="zip"
    )
    
    # Error-specific logger
    error_log_file = config.logs_dir / "errors.log"
    logger.add(
        error_log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="ERROR",
        rotation="5 MB",
        retention="60 days"
    )
    
    logger.info("Logger initialized successfully")
    return logger


# Initialize logger
log = setup_logger()


def get_logger():
    """Get configured logger instance"""
    return log
