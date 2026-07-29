-- Test: Ensure view counts are non-negative
-- Business rule: Views, forwards, and replies cannot be negative
-- This test fails if any records violate this rule

SELECT
    message_id,
    channel_name,
    views,
    forwards,
    replies
FROM {{ ref('fct_messages') }}
WHERE
    views < 0
    OR forwards < 0
    OR replies < 0
