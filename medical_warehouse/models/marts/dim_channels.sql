{{
    config(
        materialized='table',
        schema='marts',
        unique_id='channel_key',
        tags=['marts', 'dimensions']
    )
}}

-- Dimension table for Telegram channels
-- Contains channel metadata and aggregated statistics

WITH channel_stats AS (
    SELECT
        channel_name,
        COUNT(*) AS total_messages,
        MIN(message_date) AS first_post_date,
        MAX(message_date) AS last_post_date,
        AVG(views) AS avg_views,
        SUM(CASE WHEN has_media = true THEN 1 ELSE 0 END) AS message_count_with_media,
        COUNT(DISTINCT DATE(message_date)) AS days_active
    FROM {{ ref('stg_telegram_messages') }}
    GROUP BY channel_name
),

channel_types AS (
    SELECT
        'lobelia4cosmetics' AS channel_name,
        'Cosmetics' AS channel_type
    UNION ALL
    SELECT 'chemed123', 'Pharmaceutical'
    UNION ALL
    SELECT 'tikvahpharma', 'Pharmaceutical'
    UNION ALL
    SELECT 'lobelia', 'Cosmetics'
    UNION ALL
    SELECT 'chemed', 'Medical'
),

final AS (
    SELECT
        ROW_NUMBER() OVER (ORDER BY stats.channel_name) AS channel_key,
        stats.channel_name,
        COALESCE(ct.channel_type, 'Medical') AS channel_type,
        stats.first_post_date,
        stats.last_post_date,
        stats.total_messages,
        ROUND(stats.avg_views, 2) AS avg_views,
        stats.message_count_with_media,
        stats.days_active,
        ROUND(
            stats.message_count_with_media::float / stats.total_messages * 100,
            2
        ) AS media_percentage,
        CURRENT_TIMESTAMP AS dbt_loaded_at
    FROM channel_stats stats
    LEFT JOIN channel_types ct
        ON LOWER(stats.channel_name) LIKE '%' || LOWER(ct.channel_name) || '%'
)

SELECT * FROM final
