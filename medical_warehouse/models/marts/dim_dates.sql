{{
    config(
        materialized='table',
        schema='marts',
        unique_id='date_key',
        tags=['marts', 'dimensions']
    )
}}

-- Date dimension table
-- Provides complete time-based attributes for time series analysis

WITH date_range AS (
    -- Generate dates from earliest message to today + 1 year
    SELECT
        CAST(date_trunc('day', MIN(message_date)) AS date) AS min_date,
        CAST(CURRENT_DATE + INTERVAL '1 year' AS date) AS max_date
    FROM {{ ref('stg_telegram_messages') }}
),

date_series AS (
    SELECT
        date_value
    FROM date_range,
    LATERAL (
        SELECT
            (min_date + (INTERVAL '1 day' * (row_number() - 1)))::date AS date_value
        FROM
            GENERATE_SERIES(
                date_range.min_date,
                date_range.max_date,
                INTERVAL '1 day'
            ) AS gs(date_value)
        WHERE date_range.min_date + (INTERVAL '1 day' * (row_number() - 1)) <= date_range.max_date
    ) gs(date_value)
),

final AS (
    SELECT
        REPLACE(TO_CHAR(date_value, 'YYYYMMDD'), '-', '')::int AS date_key,
        date_value AS full_date,
        EXTRACT(DOW FROM date_value)::int AS day_of_week,
        TO_CHAR(date_value, 'Day') AS day_name,
        EXTRACT(WEEK FROM date_value)::int AS week_of_year,
        EXTRACT(MONTH FROM date_value)::int AS month,
        TO_CHAR(date_value, 'Month') AS month_name,
        CASE
            WHEN EXTRACT(QUARTER FROM date_value) = 1 THEN 'Q1'
            WHEN EXTRACT(QUARTER FROM date_value) = 2 THEN 'Q2'
            WHEN EXTRACT(QUARTER FROM date_value) = 3 THEN 'Q3'
            WHEN EXTRACT(QUARTER FROM date_value) = 4 THEN 'Q4'
        END AS quarter,
        EXTRACT(YEAR FROM date_value)::int AS year,
        CASE
            WHEN EXTRACT(DOW FROM date_value) IN (0, 6) THEN true
            ELSE false
        END AS is_weekend,
        CURRENT_TIMESTAMP AS dbt_loaded_at
    FROM date_series
)

SELECT * FROM final
ORDER BY date_key
