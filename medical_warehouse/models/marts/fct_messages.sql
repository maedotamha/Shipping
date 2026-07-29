{{
    config(
        materialized='table',
        schema='marts',
        unique_id='message_id',
        tags=['marts', 'facts']
    )
}}

-- Fact table for Telegram messages
-- Central fact table linking dimensions and containing measurable metrics

WITH stg_messages AS (
    SELECT * FROM {{ ref('stg_telegram_messages') }}
),

channels AS (
    SELECT
        channel_key,
        channel_name
    FROM {{ ref('dim_channels') }}
),

dates AS (
    SELECT
        date_key,
        full_date
    FROM {{ ref('dim_dates') }}
),

message_dates AS (
    -- Convert message_date to date_key
    SELECT
        REPLACE(TO_CHAR(DATE(stg.message_date), 'YYYYMMDD'), '-', '')::int AS date_key
    FROM stg_messages stg
    GROUP BY DATE(stg.message_date)
),

facts AS (
    SELECT
        stg.message_id,
        ch.channel_key,
        REPLACE(TO_CHAR(DATE(stg.message_date), 'YYYYMMDD'), '-', '')::int AS date_key,
        stg.message_text,
        stg.message_length,
        stg.views,
        stg.forwards,
        stg.replies,
        stg.has_media,
        stg.media_type,
        stg.total_engagement,
        stg.is_high_engagement,
        stg.message_date AS message_datetime,
        stg.edited,
        stg.scraped_at,
        CURRENT_TIMESTAMP AS dbt_loaded_at
    FROM stg_messages stg
    LEFT JOIN channels ch
        ON LOWER(stg.channel_name) = LOWER(ch.channel_name)
    WHERE
        stg.message_date IS NOT NULL
        AND stg.message_id IS NOT NULL
)

SELECT * FROM facts
