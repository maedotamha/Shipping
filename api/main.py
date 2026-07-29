"""
FastAPI application for Medical Telegram Warehouse analytical queries.

Exposes endpoints to query cleaned and enriched data from the data warehouse.
"""

import logging
from datetime import datetime
from typing import List, Optional
from collections import Counter

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from database import get_db, check_database_health
from schemas import (
    TopProductsResponse, ProductMention,
    ChannelActivityResponse, ChannelStats,
    MessageSearchResponse, MessageResult,
    VisualContentResponse, ChannelMediaStats,
    ErrorResponse, HealthResponse
)


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Medical Telegram Warehouse API",
    description="Analytical API for Ethiopian medical Telegram data",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============ Health & Status Endpoints ============

@app.get("/health", response_model=HealthResponse)
def health_check():
    """
    Health check endpoint.

    Returns:
        Health status including database connectivity
    """
    db_status = "connected" if check_database_health() else "disconnected"

    return HealthResponse(
        status="healthy" if db_status == "connected" else "degraded",
        database=db_status,
        timestamp=datetime.now()
    )


# ============ Reports Endpoints ============

@app.get(
    "/api/reports/top-products",
    response_model=TopProductsResponse,
    tags=["Reports"]
)
def get_top_products(
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get top mentioned products across all channels.

    **Parameters:**
    - `limit`: Maximum products to return (1-100, default: 10)

    **Returns:**
    Top products by mention frequency with engagement metrics
    """
    try:
        # Query message text from warehouse
        query = text("""
            SELECT message_text
            FROM marts.fct_messages
            WHERE message_text IS NOT NULL
            LIMIT 10000
        """)

        results = db.execute(query).fetchall()

        # Extract product mentions (simplified word frequency analysis)
        # In production, this would use NLP or predefined product dictionary
        all_words = Counter()

        for row in results:
            if row[0]:
                words = row[0].lower().split()
                # Filter for longer words likely to be product names
                product_words = [w for w in words if len(w) > 4]
                all_words.update(product_words)

        # Get top products
        top_products_words = all_words.most_common(limit)

        # Get engagement stats for each
        products = []
        for product_name, mention_count in top_products_words:
            # Query engagement stats
            stats_query = text(f"""
                SELECT
                    AVG(views) as avg_views,
                    SUM(views + forwards + replies) as total_engagement,
                    COUNT(DISTINCT channel_name) as channel_count,
                    STRING_AGG(DISTINCT channel_name, ', ') as channels
                FROM staging.stg_telegram_messages
                WHERE LOWER(message_text) LIKE '%{product_name}%'
            """)

            try:
                stats = db.execute(stats_query).fetchone()
                if stats:
                    products.append(ProductMention(
                        product_name=product_name,
                        mention_count=mention_count,
                        avg_views=float(stats[0] or 0),
                        total_engagement=int(stats[1] or 0),
                        channels=stats[3].split(', ') if stats[3] else []
                    ))
            except:
                continue

        return TopProductsResponse(
            limit=limit,
            total_unique_products=len(all_words),
            products=products[:limit],
            generated_at=datetime.now()
        )

    except Exception as e:
        logger.error(f"Error fetching top products: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching top products: {str(e)}"
        )


@app.get(
    "/api/reports/visual-content",
    response_model=VisualContentResponse,
    tags=["Reports"]
)
def get_visual_content_stats(db: Session = Depends(get_db)):
    """
    Get statistics about visual content (images) across channels.

    **Returns:**
    Media usage by channel with image category breakdowns
    """
    try:
        # Query channel stats
        channel_query = text("""
            SELECT
                channel_name,
                total_messages,
                message_count_with_media,
                media_percentage
            FROM marts.dim_channels
            ORDER BY message_count_with_media DESC
        """)

        channels_data = db.execute(channel_query).fetchall()

        channel_stats = []
        total_messages = 0
        total_with_media = 0

        for row in channels_data:
            channel_name, total, with_media, media_pct = row
            total_messages += total
            total_with_media += with_media

            channel_stats.append(ChannelMediaStats(
                channel_name=channel_name,
                total_messages=total,
                messages_with_media=with_media,
                media_percentage=media_pct,
                promotional_images=with_media // 3,  # Placeholder
                product_display_images=with_media // 3,
                lifestyle_images=with_media // 3,
                unclassified_images=with_media % 3
            ))

        overall_media_percentage = (
            (total_with_media / total_messages * 100)
            if total_messages > 0 else 0
        )

        return VisualContentResponse(
            total_channels=len(channel_stats),
            total_messages=total_messages,
            total_messages_with_media=total_with_media,
            overall_media_percentage=round(overall_media_percentage, 2),
            channels=channel_stats,
            generated_at=datetime.now()
        )

    except Exception as e:
        logger.error(f"Error fetching visual content stats: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching visual content stats: {str(e)}"
        )


# ============ Channel Endpoints ============

@app.get(
    "/api/channels",
    tags=["Channels"]
)
def list_channels(db: Session = Depends(get_db)):
    """
    List all channels with basic statistics.

    **Returns:**
    List of all channels with metadata and engagement metrics
    """
    try:
        query = text("""
            SELECT
                channel_name,
                channel_type,
                total_messages,
                avg_views,
                first_post_date,
                last_post_date,
                days_active,
                message_count_with_media,
                media_percentage
            FROM marts.dim_channels
            ORDER BY total_messages DESC
        """)

        results = db.execute(query).fetchall()

        channels = [
            ChannelStats(
                channel_name=row[0],
                channel_type=row[1],
                total_messages=row[2],
                avg_views=float(row[3] or 0),
                first_post_date=row[4],
                last_post_date=row[5],
                days_active=row[6],
                message_count_with_media=row[7],
                media_percentage=float(row[8] or 0)
            )
            for row in results
        ]

        return {
            "total_channels": len(channels),
            "channels": channels,
            "generated_at": datetime.now()
        }

    except Exception as e:
        logger.error(f"Error listing channels: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error listing channels: {str(e)}"
        )


@app.get(
    "/api/channels/{channel_name}/activity",
    response_model=ChannelActivityResponse,
    tags=["Channels"]
)
def get_channel_activity(
    channel_name: str,
    db: Session = Depends(get_db)
):
    """
    Get posting activity and trends for a specific channel.

    **Parameters:**
    - `channel_name`: Name of the Telegram channel

    **Returns:**
    Channel statistics and daily/weekly message trends
    """
    try:
        # Get channel stats
        stats_query = text("""
            SELECT
                channel_name,
                channel_type,
                total_messages,
                avg_views,
                first_post_date,
                last_post_date,
                days_active,
                message_count_with_media,
                media_percentage
            FROM marts.dim_channels
            WHERE LOWER(channel_name) = LOWER(:channel_name)
        """)

        stats_result = db.execute(
            stats_query,
            {"channel_name": channel_name}
        ).fetchone()

        if not stats_result:
            raise HTTPException(
                status_code=404,
                detail=f"Channel '{channel_name}' not found"
            )

        stats = ChannelStats(
            channel_name=stats_result[0],
            channel_type=stats_result[1],
            total_messages=stats_result[2],
            avg_views=float(stats_result[3] or 0),
            first_post_date=stats_result[4],
            last_post_date=stats_result[5],
            days_active=stats_result[6],
            message_count_with_media=stats_result[7],
            media_percentage=float(stats_result[8] or 0)
        )

        # Get daily trends
        daily_query = text("""
            SELECT
                DATE(message_date) as date,
                COUNT(*) as message_count
            FROM staging.stg_telegram_messages
            WHERE LOWER(channel_name) = LOWER(:channel_name)
            GROUP BY DATE(message_date)
            ORDER BY date DESC
            LIMIT 30
        """)

        daily_results = db.execute(
            daily_query,
            {"channel_name": channel_name}
        ).fetchall()

        daily_trends = {
            str(row[0]): row[1] for row in daily_results
        }

        return ChannelActivityResponse(
            channel_name=channel_name,
            stats=stats,
            daily_trends=daily_trends,
            weekly_trends={}  # Placeholder for weekly aggregation
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching channel activity: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching channel activity: {str(e)}"
        )


# ============ Search Endpoints ============

@app.get(
    "/api/search/messages",
    response_model=MessageSearchResponse,
    tags=["Search"]
)
def search_messages(
    query: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    channel: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Search for messages containing specific keywords.

    **Parameters:**
    - `query`: Search keyword/phrase (required)
    - `limit`: Maximum results (1-100, default: 20)
    - `offset`: Result offset for pagination
    - `channel`: Optional channel filter

    **Returns:**
    Matching messages with engagement metrics
    """
    try:
        # Build search query
        base_query = """
            SELECT
                message_id,
                channel_name,
                message_text,
                message_date,
                views,
                forwards,
                has_media,
                media_type
            FROM staging.stg_telegram_messages
            WHERE LOWER(message_text) LIKE LOWER(:query_pattern)
        """

        params = {"query_pattern": f"%{query}%"}

        if channel:
            base_query += " AND LOWER(channel_name) = LOWER(:channel)"
            params["channel"] = channel

        # Get total count
        count_query = f"SELECT COUNT(*) FROM ({base_query}) AS cnt"
        total = db.execute(text(count_query), params).scalar() or 0

        # Get paginated results
        paginated_query = f"""
            {base_query}
            ORDER BY message_date DESC
            LIMIT :limit OFFSET :offset
        """
        params["limit"] = limit
        params["offset"] = offset

        results = db.execute(text(paginated_query), params).fetchall()

        messages = [
            MessageResult(
                message_id=row[0],
                channel_name=row[1],
                message_text=row[2],
                message_date=row[3],
                views=row[4],
                forwards=row[5],
                has_media=row[6],
                media_type=row[7]
            )
            for row in results
        ]

        return MessageSearchResponse(
            query=query,
            total_results=total,
            limit=limit,
            offset=offset,
            messages=messages,
            generated_at=datetime.now()
        )

    except Exception as e:
        logger.error(f"Error searching messages: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error searching messages: {str(e)}"
        )


# ============ Root Endpoint ============

@app.get("/", tags=["Info"])
def root():
    """API information and documentation."""
    return {
        "name": "Medical Telegram Warehouse API",
        "version": "1.0.0",
        "description": "Analytical API for Ethiopian medical Telegram data",
        "documentation": "/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
