{{
    config(
        materialized='view',
        schema='staging',
        tags=['staging', 'telegram']
    )
}}

-- Staging layer: Clean and standardize raw Telegram messages
-- This layer removes invalid records, casts data types, and adds useful calculated fields

WITH source AS (
    SELECT
        message_id,
        channel_name,
        message_date,
        message_text,
        has_media,
        media_type,
        views,
        forwards,
        replies,
        edited,
        scraped_at
    FROM {{ source('raw', 'telegram_messages') }}
),

cleaned AS (
    SELECT
        message_id,
        TRIM(LOWER(channel_name)) AS channel_name,
        message_date::timestamp AS message_date,
        TRIM(message_text) AS message_text,
        COALESCE(has_media, false) AS has_media,
        media_type,
        COALESCE(views, 0)::int AS views,
        COALESCE(forwards, 0)::int AS forwards,
        COALESCE(replies, 0)::int AS replies,
        edited::timestamp AS edited,
        scraped_at
    FROM source
    WHERE
        -- Remove records with missing critical fields
        message_id IS NOT NULL
        AND channel_name IS NOT NULL
        AND message_date IS NOT NULL
        -- Remove messages with empty text (unless they have media)
        AND (message_text IS NOT NULL OR has_media = true)
),

enriched AS (
    SELECT
        message_id,
        channel_name,
        message_date,
        message_text,
        LENGTH(COALESCE(message_text, '')) AS message_length,
        has_media,
        media_type,
        views,
        forwards,
        replies,
        edited,
        -- Calculate engagement metric
        (views + forwards + replies) AS total_engagement,
        -- Flag for messages with high engagement
        CASE
            WHEN (views + forwards + replies) > 1000 THEN true
            ELSE false
        END AS is_high_engagement,
        scraped_at,
        CURRENT_TIMESTAMP AS processed_at
    FROM cleaned
)

SELECT * FROM enriched
