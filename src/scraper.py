"""
Telegram data scraper using Telethon library.

Extracts messages and images from Telegram channels and stores them
in the data lake with proper organization and logging.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional
import argparse

from telethon import TelegramClient, events
from telethon.tl.types import Channel, PeerChannel
from telethon.errors import SessionPasswordNeededError

from utils import setup_logger, Config, get_env, ensure_directory, save_json, get_date_string


logger = setup_logger(
    __name__,
    f"{Config.LOG_PATH}/scraper_{get_date_string()}.log"
)


class TelegramScraper:
    """
    Telegram channel scraper using Telethon.

    Extracts messages, metadata, and media from public Telegram channels.
    """

    def __init__(self, api_id: int, api_hash: str, phone_number: str):
        """
        Initialize Telegram client.

        Args:
            api_id: Telegram API ID
            api_hash: Telegram API hash
            phone_number: Phone number for authentication
        """
        self.client = TelegramClient('session', api_id, api_hash)
        self.phone_number = phone_number
        self.channels_data: Dict[str, List[Dict[str, Any]]] = {}
        self.scraped_count = 0
        self.image_count = 0

    async def connect(self) -> None:
        """Establish connection to Telegram and authenticate."""
        logger.info("Connecting to Telegram...")
        await self.client.start(phone=self.phone_number)
        logger.info("Successfully connected to Telegram")

    async def disconnect(self) -> None:
        """Disconnect from Telegram."""
        await self.client.disconnect()
        logger.info("Disconnected from Telegram")

    async def scrape_channel(
        self,
        channel_name: str,
        limit: Optional[int] = None,
        from_date: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """
        Scrape messages from a channel.

        Args:
            channel_name: Channel name (without @)
            limit: Maximum messages to scrape
            from_date: Start date for scraping

        Returns:
            List of message dictionaries
        """
        logger.info(f"Scraping channel: {channel_name}")

        messages = []
        try:
            # Get channel entity
            channel = await self.client.get_entity(channel_name)
            logger.info(f"Found channel: {channel.title}")

            # Iterate through messages
            async for message in self.client.iter_messages(
                channel,
                limit=limit,
                offset_date=from_date
            ):
                msg_data = self._extract_message_data(message, channel_name)
                messages.append(msg_data)
                self.scraped_count += 1

                # Download media if present
                if message.media:
                    await self._download_media(message, channel_name)

                # Log progress every 100 messages
                if self.scraped_count % 100 == 0:
                    logger.info(f"Scraped {self.scraped_count} messages total")

                # Rate limiting
                await asyncio.sleep(0.1)

            logger.info(f"Completed scraping {channel_name}: {len(messages)} messages")

        except Exception as e:
            logger.error(f"Error scraping channel {channel_name}: {str(e)}")
            raise

        return messages

    def _extract_message_data(
        self,
        message,
        channel_name: str
    ) -> Dict[str, Any]:
        """
        Extract relevant data from a Telegram message.

        Args:
            message: Telethon Message object
            channel_name: Name of channel

        Returns:
            Dictionary with extracted message data
        """
        return {
            'message_id': message.id,
            'channel_name': channel_name,
            'message_date': message.date.isoformat() if message.date else None,
            'message_text': message.text or '',
            'has_media': bool(message.media),
            'media_type': str(type(message.media).__name__) if message.media else None,
            'views': message.views or 0,
            'forwards': message.forwards or 0,
            'replies': message.replies.replies if message.replies else 0,
            'edited': message.edit_date.isoformat() if message.edit_date else None,
        }

    async def _download_media(self, message, channel_name: str) -> None:
        """
        Download media from message.

        Args:
            message: Telethon Message object
            channel_name: Channel name for organizing downloads
        """
        try:
            media_path = Path(Config.IMAGES_PATH) / channel_name
            ensure_directory(str(media_path))

            # Only download photos
            if hasattr(message.media, 'photo'):
                file_path = await self.client.download_media(
                    message,
                    file=str(media_path / f"{message.id}.jpg")
                )
                logger.debug(f"Downloaded media to {file_path}")
                self.image_count += 1

        except Exception as e:
            logger.warning(f"Failed to download media for message {message.id}: {str(e)}")

    def _save_channel_data(self, channel_name: str, messages: List[Dict[str, Any]]) -> str:
        """
        Save scraped messages to JSON file in data lake.

        Args:
            channel_name: Channel name
            messages: List of message dictionaries

        Returns:
            Path to saved file
        """
        date_str = get_date_string()
        data_path = Path(Config.RAW_DATA_PATH) / 'telegram_messages' / date_str
        ensure_directory(str(data_path))

        file_path = data_path / f"{channel_name}.json"

        output = {
            'channel': channel_name,
            'scrape_date': datetime.now().isoformat(),
            'message_count': len(messages),
            'messages': messages,
        }

        save_json(output, str(file_path))
        logger.info(f"Saved {len(messages)} messages to {file_path}")

        return str(file_path)

    async def run(self, channels: List[str], limit: Optional[int] = None) -> None:
        """
        Run the scraper for specified channels.

        Args:
            channels: List of channel names to scrape
            limit: Maximum messages per channel
        """
        await self.connect()

        try:
            for channel in channels:
                try:
                    messages = await self.scrape_channel(channel, limit=limit)
                    self._save_channel_data(channel, messages)
                    self.channels_data[channel] = messages

                except Exception as e:
                    logger.error(f"Failed to scrape {channel}: {str(e)}")
                    continue

                # Respectful rate limiting between channels
                await asyncio.sleep(2)

            # Log final summary
            self._log_summary()

        finally:
            await self.disconnect()

    def _log_summary(self) -> None:
        """Log scraping summary."""
        logger.info("=" * 60)
        logger.info("SCRAPING SUMMARY")
        logger.info("=" * 60)
        logger.info(f"Total messages scraped: {self.scraped_count}")
        logger.info(f"Total images downloaded: {self.image_count}")
        logger.info(f"Channels processed: {len(self.channels_data)}")

        for channel, messages in self.channels_data.items():
            logger.info(f"  {channel}: {len(messages)} messages")

        logger.info("=" * 60)


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Scrape messages from Telegram channels'
    )
    parser.add_argument(
        '--channels',
        type=str,
        default='lobelia4cosmetics,CheMed123,tikvahpharma',
        help='Comma-separated list of channel names (without @)'
    )
    parser.add_argument(
        '--limit',
        type=int,
        default=1000,
        help='Maximum messages to scrape per channel'
    )
    parser.add_argument(
        '--from-date',
        type=str,
        help='Start date (YYYY-MM-DD) for scraping'
    )

    args = parser.parse_args()
    channels = [c.strip() for c in args.channels.split(',')]

    # Parse from_date if provided
    from_date = None
    if args.from_date:
        from_date = datetime.strptime(args.from_date, '%Y-%m-%d')

    try:
        # Validate configuration
        Config.validate()

        # Initialize and run scraper
        scraper = TelegramScraper(
            Config.TELEGRAM_API_ID,
            Config.TELEGRAM_API_HASH,
            Config.TELEGRAM_PHONE_NUMBER
        )

        await scraper.run(channels, limit=args.limit)

    except ValueError as e:
        logger.error(f"Configuration error: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        raise


if __name__ == '__main__':
    asyncio.run(main())
