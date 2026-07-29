"""
Pydantic schemas for API request/response validation.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


# ============ Product Endpoints ============

class ProductMention(BaseModel):
    """Product mention in messages."""
    product_name: str
    mention_count: int
    avg_views: float
    total_engagement: int
    channels: List[str]

    class Config:
        json_schema_extra = {
            "example": {
                "product_name": "Paracetamol",
                "mention_count": 150,
                "avg_views": 850.5,
                "total_engagement": 2500,
                "channels": ["CheMed123", "Tikvah Pharma"]
            }
        }


class TopProductsResponse(BaseModel):
    """Response for top products endpoint."""
    limit: int
    total_unique_products: int
    products: List[ProductMention]
    generated_at: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "limit": 10,
                "total_unique_products": 245,
                "products": [
                    {
                        "product_name": "Paracetamol",
                        "mention_count": 150,
                        "avg_views": 850.5,
                        "total_engagement": 2500,
                        "channels": ["CheMed123"]
                    }
                ],
                "generated_at": "2024-01-15T10:30:00"
            }
        }


# ============ Channel Endpoints ============

class ChannelStats(BaseModel):
    """Channel statistics."""
    channel_name: str
    channel_type: str
    total_messages: int
    avg_views: float
    first_post_date: Optional[datetime]
    last_post_date: Optional[datetime]
    days_active: int
    message_count_with_media: int
    media_percentage: float

    class Config:
        json_schema_extra = {
            "example": {
                "channel_name": "CheMed123",
                "channel_type": "Pharmaceutical",
                "total_messages": 1240,
                "avg_views": 750.5,
                "first_post_date": "2023-01-01T00:00:00",
                "last_post_date": "2024-01-15T23:59:59",
                "days_active": 380,
                "message_count_with_media": 450,
                "media_percentage": 36.29
            }
        }


class ChannelActivityResponse(BaseModel):
    """Response for channel activity endpoint."""
    channel_name: str
    stats: ChannelStats
    daily_trends: Dict[str, int]  # date -> message count
    weekly_trends: Dict[str, int]  # week -> message count

    class Config:
        json_schema_extra = {
            "example": {
                "channel_name": "CheMed123",
                "stats": {
                    "channel_name": "CheMed123",
                    "channel_type": "Pharmaceutical",
                    "total_messages": 1240,
                    "avg_views": 750.5,
                    "first_post_date": "2023-01-01T00:00:00",
                    "last_post_date": "2024-01-15T23:59:59",
                    "days_active": 380,
                    "message_count_with_media": 450,
                    "media_percentage": 36.29
                },
                "daily_trends": {"2024-01-15": 5, "2024-01-14": 8},
                "weekly_trends": {"2024-W03": 45, "2024-W02": 52}
            }
        }


# ============ Message Search ============

class MessageResult(BaseModel):
    """Single message search result."""
    message_id: int
    channel_name: str
    message_text: str
    message_date: datetime
    views: int
    forwards: int
    has_media: bool
    media_type: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "message_id": 12345,
                "channel_name": "CheMed123",
                "message_text": "New Paracetamol stock available",
                "message_date": "2024-01-15T14:30:00",
                "views": 890,
                "forwards": 45,
                "has_media": True,
                "media_type": "Photo"
            }
        }


class MessageSearchResponse(BaseModel):
    """Response for message search endpoint."""
    query: str
    total_results: int
    limit: int
    offset: int
    messages: List[MessageResult]
    generated_at: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "query": "paracetamol",
                "total_results": 156,
                "limit": 20,
                "offset": 0,
                "messages": [],
                "generated_at": "2024-01-15T10:30:00"
            }
        }


# ============ Visual Content Stats ============

class ChannelMediaStats(BaseModel):
    """Media statistics for a channel."""
    channel_name: str
    total_messages: int
    messages_with_media: int
    media_percentage: float
    promotional_images: int
    product_display_images: int
    lifestyle_images: int
    unclassified_images: int

    class Config:
        json_schema_extra = {
            "example": {
                "channel_name": "CheMed123",
                "total_messages": 1240,
                "messages_with_media": 450,
                "media_percentage": 36.29,
                "promotional_images": 150,
                "product_display_images": 200,
                "lifestyle_images": 80,
                "unclassified_images": 20
            }
        }


class VisualContentResponse(BaseModel):
    """Response for visual content statistics."""
    total_channels: int
    total_messages: int
    total_messages_with_media: int
    overall_media_percentage: float
    channels: List[ChannelMediaStats]
    generated_at: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "total_channels": 3,
                "total_messages": 3500,
                "total_messages_with_media": 1200,
                "overall_media_percentage": 34.29,
                "channels": [],
                "generated_at": "2024-01-15T10:30:00"
            }
        }


# ============ Error Responses ============

class ErrorResponse(BaseModel):
    """Standard error response."""
    error: str
    detail: str
    timestamp: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "error": "Not Found",
                "detail": "Channel 'invalid_channel' not found",
                "timestamp": "2024-01-15T10:30:00"
            }
        }


# ============ Health Check ============

class HealthResponse(BaseModel):
    """API health check response."""
    status: str
    database: str
    timestamp: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "database": "connected",
                "timestamp": "2024-01-15T10:30:00"
            }
        }
