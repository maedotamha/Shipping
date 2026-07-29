-- Test: Ensure no messages have future dates
-- Business rule: Messages should not be dated in the future
-- This test fails if any records violate this rule

SELECT
    message_id,
    channel_name,
    message_date,
    CURRENT_TIMESTAMP AS current_time
FROM {{ ref('stg_telegram_messages') }}
WHERE message_date > CURRENT_TIMESTAMP
