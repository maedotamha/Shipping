"""
Load raw scraped data from JSON files into PostgreSQL raw schema.

This module reads JSON files from the data lake and populates the
raw.telegram_messages table in PostgreSQL.
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
import argparse

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from utils import setup_logger, Config, get_date_string


logger = setup_logger(
    __name__,
    f"{Config.LOG_PATH}/data_loader_{get_date_string()}.log"
)


class DataLoader:
    """Load raw JSON data into PostgreSQL."""

    def __init__(self, db_url: str):
        """
        Initialize database connection.

        Args:
            db_url: PostgreSQL connection URL
        """
        self.engine = create_engine(db_url)
        self.loaded_count = 0
        self.error_count = 0

    def check_database_connection(self) -> bool:
        """
        Test database connection.

        Returns:
            True if connected, False otherwise
        """
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("SELECT 1"))
                logger.info("Database connection successful")
                return True
        except SQLAlchemyError as e:
            logger.error(f"Database connection failed: {str(e)}")
            return False

    def create_raw_schema(self) -> None:
        """Create raw schema and telegram_messages table if not exists."""
        create_schema_sql = """
        -- Create raw schema
        CREATE SCHEMA IF NOT EXISTS raw;

        -- Create telegram_messages table
        CREATE TABLE IF NOT EXISTS raw.telegram_messages (
            message_id BIGINT NOT NULL,
            channel_name VARCHAR(255) NOT NULL,
            message_date TIMESTAMP,
            message_text TEXT,
            has_media BOOLEAN,
            media_type VARCHAR(100),
            views INTEGER,
            forwards INTEGER,
            replies INTEGER,
            edited TIMESTAMP,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (message_id, channel_name)
        );

        -- Create indexes
        CREATE INDEX IF NOT EXISTS idx_channel_name
            ON raw.telegram_messages(channel_name);
        CREATE INDEX IF NOT EXISTS idx_message_date
            ON raw.telegram_messages(message_date);
        CREATE INDEX IF NOT EXISTS idx_has_media
            ON raw.telegram_messages(has_media);
        """

        try:
            with self.engine.begin() as conn:
                conn.execute(text(create_schema_sql))
            logger.info("Raw schema and table created successfully")
        except SQLAlchemyError as e:
            logger.error(f"Failed to create schema: {str(e)}")
            raise

    def load_json_file(self, file_path: str) -> int:
        """
        Load messages from JSON file into database.

        Args:
            file_path: Path to JSON file

        Returns:
            Number of records loaded
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            messages = data.get('messages', [])
            logger.info(f"Loading {len(messages)} messages from {file_path}")

            with self.engine.begin() as conn:
                for message in messages:
                    try:
                        insert_sql = """
                        INSERT INTO raw.telegram_messages (
                            message_id, channel_name, message_date, message_text,
                            has_media, media_type, views, forwards, replies, edited
                        ) VALUES (
                            :message_id, :channel_name, :message_date, :message_text,
                            :has_media, :media_type, :views, :forwards, :replies, :edited
                        )
                        ON CONFLICT (message_id, channel_name) DO NOTHING;
                        """

                        conn.execute(text(insert_sql), message)
                        self.loaded_count += 1

                    except Exception as e:
                        logger.warning(f"Failed to insert message {message.get('message_id')}: {str(e)}")
                        self.error_count += 1
                        continue

            logger.info(f"Loaded {len(messages)} messages from {file_path}")
            return len(messages)

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON file {file_path}: {str(e)}")
            self.error_count += 1
            return 0
        except Exception as e:
            logger.error(f"Error loading file {file_path}: {str(e)}")
            self.error_count += 1
            return 0

    def load_directory(self, directory: str) -> int:
        """
        Load all JSON files from a directory.

        Args:
            directory: Directory containing JSON files

        Returns:
            Total number of records loaded
        """
        data_path = Path(directory)

        if not data_path.exists():
            logger.error(f"Directory not found: {directory}")
            return 0

        json_files = list(data_path.rglob('*.json'))
        logger.info(f"Found {len(json_files)} JSON files to load")

        total_loaded = 0
        for json_file in json_files:
            count = self.load_json_file(str(json_file))
            total_loaded += count

        return total_loaded

    def get_load_summary(self) -> Dict[str, Any]:
        """
        Get summary statistics from database.

        Returns:
            Dictionary with load statistics
        """
        try:
            with self.engine.connect() as conn:
                # Total records
                result = conn.execute(
                    text("SELECT COUNT(*) as total FROM raw.telegram_messages")
                )
                total = result.fetchone()[0]

                # Records by channel
                result = conn.execute(
                    text("""
                    SELECT channel_name, COUNT(*) as count
                    FROM raw.telegram_messages
                    GROUP BY channel_name
                    ORDER BY count DESC
                    """)
                )
                by_channel = {row[0]: row[1] for row in result.fetchall()}

                # Media statistics
                result = conn.execute(
                    text("""
                    SELECT COUNT(*) FILTER (WHERE has_media = true) as with_media
                    FROM raw.telegram_messages
                    """)
                )
                with_media = result.fetchone()[0]

                return {
                    'total_records': total,
                    'by_channel': by_channel,
                    'with_media': with_media,
                    'loaded_in_session': self.loaded_count,
                    'errors_in_session': self.error_count,
                }

        except Exception as e:
            logger.error(f"Error getting summary: {str(e)}")
            return {}

    def log_summary(self) -> None:
        """Log loading summary."""
        summary = self.get_load_summary()

        logger.info("=" * 60)
        logger.info("DATA LOADING SUMMARY")
        logger.info("=" * 60)
        logger.info(f"Records loaded this session: {self.loaded_count}")
        logger.info(f"Errors encountered: {self.error_count}")
        logger.info(f"Total records in database: {summary.get('total_records', 0)}")
        logger.info(f"Records with media: {summary.get('with_media', 0)}")

        logger.info("\nRecords by channel:")
        for channel, count in summary.get('by_channel', {}).items():
            logger.info(f"  {channel}: {count}")

        logger.info("=" * 60)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Load raw JSON data into PostgreSQL'
    )
    parser.add_argument(
        '--input',
        type=str,
        default='data/raw/telegram_messages',
        help='Directory containing JSON files or specific JSON file'
    )
    parser.add_argument(
        '--db-url',
        type=str,
        help='Database URL (uses config if not provided)'
    )

    args = parser.parse_args()
    db_url = args.db_url or Config.get_db_url()

    try:
        logger.info("Starting data loading process...")

        loader = DataLoader(db_url)

        # Check connection
        if not loader.check_database_connection():
            raise RuntimeError("Failed to connect to database")

        # Create schema
        loader.create_raw_schema()

        # Load data
        input_path = Path(args.input)

        if input_path.is_file():
            logger.info(f"Loading single file: {args.input}")
            loader.load_json_file(str(input_path))
        elif input_path.is_dir():
            logger.info(f"Loading directory: {args.input}")
            loader.load_directory(str(input_path))
        else:
            logger.error(f"Path not found: {args.input}")
            return

        # Log summary
        loader.log_summary()

        logger.info("Data loading completed successfully")

    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        raise


if __name__ == '__main__':
    main()
