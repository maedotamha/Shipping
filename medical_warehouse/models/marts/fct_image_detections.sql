{{
    config(
        materialized='table',
        schema='marts',
        tags=['marts', 'facts', 'image_detection']
    )
}}

-- Fact table for YOLO image detections
-- Contains enriched image analysis results linked to messages

-- Note: This model depends on yolo_detections.csv being loaded into raw.yolo_detections
-- The CSV should have columns: image_path, channel_name, image_category,
-- detection_count, detected_objects, confidence_scores, avg_confidence

WITH yolo_raw AS (
    -- Load YOLO detection results (would come from CSV seed or external data)
    SELECT
        image_path,
        channel_name,
        image_category,
        detection_count,
        detected_objects,
        confidence_scores,
        avg_confidence,
        CURRENT_TIMESTAMP AS loaded_at
    FROM {{ source('raw', 'yolo_detections') }}
),

messages AS (
    SELECT
        message_id,
        channel_key,
        date_key
    FROM {{ ref('fct_messages') }}
),

channels AS (
    SELECT
        channel_key,
        channel_name
    FROM {{ ref('dim_channels') }}
),

joined AS (
    SELECT
        ROW_NUMBER() OVER (ORDER BY yolo.image_path) AS detection_id,
        -- Extract message_id from image_path (format: data/raw/images/{channel}/{message_id}.jpg)
        CAST(
            SPLIT_PART(
                SPLIT_PART(yolo.image_path, '/', -1),
                '.',
                1
            ) AS BIGINT
        ) AS message_id,
        ch.channel_key,
        m.date_key,
        yolo.image_path,
        yolo.image_category,
        yolo.detection_count,
        yolo.detected_objects,
        yolo.confidence_scores,
        yolo.avg_confidence,
        CASE
            WHEN yolo.image_category = 'promotional' THEN 1
            WHEN yolo.image_category = 'product_display' THEN 2
            WHEN yolo.image_category = 'lifestyle' THEN 3
            ELSE 4
        END AS image_category_key,
        CURRENT_TIMESTAMP AS dbt_loaded_at
    FROM yolo_raw yolo
    LEFT JOIN channels ch
        ON LOWER(yolo.channel_name) = LOWER(ch.channel_name)
    LEFT JOIN messages m
        ON CAST(
            SPLIT_PART(
                SPLIT_PART(yolo.image_path, '/', -1),
                '.',
                1
            ) AS BIGINT
        ) = m.message_id
)

SELECT * FROM joined
