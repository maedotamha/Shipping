-- PostgreSQL database initialization script
-- Sets up schemas and initial tables for the medical warehouse

-- Create raw schema
CREATE SCHEMA IF NOT EXISTS raw;

-- Create staging schema
CREATE SCHEMA IF NOT EXISTS staging;

-- Create marts schema
CREATE SCHEMA IF NOT EXISTS marts;

-- Raw schema: Telegram messages table
CREATE TABLE IF NOT EXISTS raw.telegram_messages (
    message_id BIGINT NOT NULL,
    channel_name VARCHAR(255) NOT NULL,
    message_date TIMESTAMP,
    message_text TEXT,
    has_media BOOLEAN,
    media_type VARCHAR(100),
    views INTEGER,
    forwards INTEGER,
    replies INTEGER,
    edited TIMESTAMP,
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (message_id, channel_name)
);

CREATE INDEX idx_raw_channel_name ON raw.telegram_messages(channel_name);
CREATE INDEX idx_raw_message_date ON raw.telegram_messages(message_date);
CREATE INDEX idx_raw_has_media ON raw.telegram_messages(has_media);

-- Raw schema: YOLO detections table
CREATE TABLE IF NOT EXISTS raw.yolo_detections (
    image_path VARCHAR(500) PRIMARY KEY,
    channel_name VARCHAR(255),
    image_category VARCHAR(50),
    detection_count INTEGER,
    detected_objects TEXT,
    confidence_scores TEXT,
    avg_confidence FLOAT,
    detection_timestamp TIMESTAMP
);

CREATE INDEX idx_yolo_channel ON raw.yolo_detections(channel_name);
CREATE INDEX idx_yolo_category ON raw.yolo_detections(image_category);

-- Staging schema: Cleaned messages table
CREATE TABLE IF NOT EXISTS staging.stg_telegram_messages (
    message_id BIGINT NOT NULL,
    channel_name VARCHAR(255) NOT NULL,
    message_date TIMESTAMP,
    message_text TEXT,
    message_length INTEGER,
    has_media BOOLEAN,
    media_type VARCHAR(100),
    views INTEGER,
    forwards INTEGER,
    replies INTEGER,
    total_engagement INTEGER,
    is_high_engagement BOOLEAN,
    edited TIMESTAMP,
    scraped_at TIMESTAMP,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (message_id, channel_name)
);

CREATE INDEX idx_stg_channel ON staging.stg_telegram_messages(channel_name);
CREATE INDEX idx_stg_date ON staging.stg_telegram_messages(message_date);
CREATE INDEX idx_stg_engagement ON staging.stg_telegram_messages(is_high_engagement);

-- Marts schema: Channel dimension table
CREATE TABLE IF NOT EXISTS marts.dim_channels (
    channel_key SERIAL PRIMARY KEY,
    channel_name VARCHAR(255) UNIQUE NOT NULL,
    channel_type VARCHAR(100),
    first_post_date TIMESTAMP,
    last_post_date TIMESTAMP,
    total_messages INTEGER,
    avg_views FLOAT,
    message_count_with_media INTEGER,
    days_active INTEGER,
    media_percentage FLOAT,
    dbt_loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_marts_channel_name ON marts.dim_channels(channel_name);
CREATE INDEX idx_marts_type ON marts.dim_channels(channel_type);

-- Marts schema: Date dimension table
CREATE TABLE IF NOT EXISTS marts.dim_dates (
    date_key INTEGER PRIMARY KEY,
    full_date DATE UNIQUE NOT NULL,
    day_of_week INTEGER,
    day_name VARCHAR(20),
    week_of_year INTEGER,
    month INTEGER,
    month_name VARCHAR(20),
    quarter VARCHAR(2),
    year INTEGER,
    is_weekend BOOLEAN,
    dbt_loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_marts_date ON marts.dim_dates(full_date);
CREATE INDEX idx_marts_year_month ON marts.dim_dates(year, month);

-- Marts schema: Messages fact table
CREATE TABLE IF NOT EXISTS marts.fct_messages (
    message_id BIGINT PRIMARY KEY,
    channel_key INTEGER,
    date_key INTEGER,
    message_text TEXT,
    message_length INTEGER,
    views INTEGER,
    forwards INTEGER,
    replies INTEGER,
    has_media BOOLEAN,
    media_type VARCHAR(100),
    total_engagement INTEGER,
    is_high_engagement BOOLEAN,
    message_datetime TIMESTAMP,
    edited TIMESTAMP,
    scraped_at TIMESTAMP,
    dbt_loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (channel_key) REFERENCES marts.dim_channels(channel_key),
    FOREIGN KEY (date_key) REFERENCES marts.dim_dates(date_key)
);

CREATE INDEX idx_fct_channel ON marts.fct_messages(channel_key);
CREATE INDEX idx_fct_date ON marts.fct_messages(date_key);
CREATE INDEX idx_fct_engagement ON marts.fct_messages(total_engagement);
CREATE INDEX idx_fct_media ON marts.fct_messages(has_media);

-- Marts schema: Image detections fact table
CREATE TABLE IF NOT EXISTS marts.fct_image_detections (
    detection_id SERIAL PRIMARY KEY,
    message_id BIGINT,
    channel_key INTEGER,
    date_key INTEGER,
    image_path VARCHAR(500),
    image_category VARCHAR(50),
    detection_count INTEGER,
    detected_objects TEXT,
    confidence_scores TEXT,
    avg_confidence FLOAT,
    image_category_key INTEGER,
    dbt_loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (channel_key) REFERENCES marts.dim_channels(channel_key),
    FOREIGN KEY (date_key) REFERENCES marts.dim_dates(date_key)
);

CREATE INDEX idx_fct_img_channel ON marts.fct_image_detections(channel_key);
CREATE INDEX idx_fct_img_category ON marts.fct_image_detections(image_category);
CREATE INDEX idx_fct_img_message ON marts.fct_image_detections(message_id);

-- Grant permissions
GRANT USAGE ON SCHEMA raw TO postgres;
GRANT USAGE ON SCHEMA staging TO postgres;
GRANT USAGE ON SCHEMA marts TO postgres;

GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA raw TO postgres;
GRANT SELECT ON ALL TABLES IN SCHEMA staging TO postgres;
GRANT SELECT ON ALL TABLES IN SCHEMA marts TO postgres;
