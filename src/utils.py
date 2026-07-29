"""
Utility functions for the data pipeline
"""

import logging
import os
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def setup_logger(name: str, log_file: Optional[str] = None) -> logging.Logger:
    """
    Configure and return a logger instance.

    Args:
        name: Logger name
        log_file: Path to log file (optional)

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler
    if log_file:
        os.makedirs(os.path.dirname(log_file) or '.', exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def get_env(key: str, default: str = None) -> str:
    """
    Get environment variable with optional default.

    Args:
        key: Environment variable name
        default: Default value if not found

    Returns:
        Environment variable value or default
    """
    return os.getenv(key, default)


def ensure_directory(path: str) -> Path:
    """
    Create directory if it doesn't exist.

    Args:
        path: Directory path

    Returns:
        Path object
    """
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_json(data: Dict[str, Any], file_path: str) -> None:
    """
    Save data to JSON file.

    Args:
        data: Dictionary to save
        file_path: Path to JSON file
    """
    ensure_directory(os.path.dirname(file_path))
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_json(file_path: str) -> Dict[str, Any]:
    """
    Load data from JSON file.

    Args:
        file_path: Path to JSON file

    Returns:
        Parsed JSON data
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_timestamp_string() -> str:
    """Get current timestamp as string (YYYY-MM-DD HH:MM:SS)."""
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def get_date_string() -> str:
    """Get current date as string (YYYY-MM-DD)."""
    return datetime.now().strftime('%Y-%m-%d')


class Config:
    """Application configuration loaded from environment."""

    # Telegram
    TELEGRAM_API_ID: int = int(get_env('TELEGRAM_API_ID', '0'))
    TELEGRAM_API_HASH: str = get_env('TELEGRAM_API_HASH', '')
    TELEGRAM_PHONE_NUMBER: str = get_env('TELEGRAM_PHONE_NUMBER', '')

    # Database
    DB_HOST: str = get_env('DB_HOST', 'localhost')
    DB_PORT: int = int(get_env('DB_PORT', '5432'))
    DB_NAME: str = get_env('DB_NAME', 'medical_warehouse')
    DB_USER: str = get_env('DB_USER', 'postgres')
    DB_PASSWORD: str = get_env('DB_PASSWORD', 'postgres_password')

    # Paths
    RAW_DATA_PATH: str = get_env('RAW_DATA_PATH', 'data/raw')
    PROCESSED_DATA_PATH: str = get_env('PROCESSED_DATA_PATH', 'data/processed')
    IMAGES_PATH: str = get_env('IMAGES_PATH', 'data/raw/images')
    LOG_PATH: str = get_env('LOG_PATH', 'logs')

    # YOLO
    YOLO_MODEL: str = get_env('YOLO_MODEL', 'yolov8n')
    CONFIDENCE_THRESHOLD: float = float(get_env('CONFIDENCE_THRESHOLD', '0.5'))

    # Scraping
    BATCH_SIZE: int = int(get_env('BATCH_SIZE', '100'))
    MAX_RETRIES: int = int(get_env('MAX_RETRIES', '3'))

    @classmethod
    def get_db_url(cls) -> str:
        """Generate PostgreSQL connection URL."""
        return (
            f"postgresql://{cls.DB_USER}:{cls.DB_PASSWORD}@"
            f"{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}"
        )

    @classmethod
    def validate(cls) -> None:
        """Validate required configuration."""
        required = {
            'TELEGRAM_API_ID': cls.TELEGRAM_API_ID,
            'TELEGRAM_API_HASH': cls.TELEGRAM_API_HASH,
        }

        for key, value in required.items():
            if not value:
                raise ValueError(f"Missing required configuration: {key}")
