# Project Tasks & Deliverables

This document tracks progress on the five core tasks for the Medical Telegram Warehouse project.

## Task 1: Data Scraping & Collection (Extract & Load)

**Objective:** Build a data scraping pipeline that extracts messages and images from Telegram channels and stores them in a raw data lake.

### Completed Components:
- ✅ `src/scraper.py` - Telethon-based scraper with async support
- ✅ `src/utils.py` - Configuration and logging utilities
- ✅ Data lake directory structure: `data/raw/telegram_messages/{YYYY-MM-DD}/{channel_name}.json`
- ✅ Image download organization: `data/raw/images/{channel_name}/{message_id}.jpg`
- ✅ Logging system in `logs/scraper_{YYYY-MM-DD}.log`

### Deliverables:
- **Working scraper script**: `src/scraper.py`
  - Extracts: message_id, date, text, view count, forward count, media info
  - Downloads and organizes images by channel
  - Implements rate limiting and error handling
  - Usage: `python src/scraper.py --channels lobelia4cosmetics,CheMed123,tikvahpharma --limit 1000`

- **Raw JSON files**: `data/raw/telegram_messages/YYYY-MM-DD/channel_name.json`
  - Partitioned by date for organized data lake
  - Contains raw Telegram API responses

- **Downloaded images**: `data/raw/images/{channel}/{message_id}.jpg`
  - Organized by channel for downstream processing

- **Log files**: `logs/scraper_*.log`
  - Tracks scraping progress and errors

### Running Task 1:
```bash
# Basic usage
python src/scraper.py

# With custom parameters
python src/scraper.py --channels CheMed123,tikvahpharma --limit 500 --from-date 2024-01-01
```

---

## Task 2: Data Modeling & Transformation (Transform)

**Objective:** Transform raw, messy data into a clean, structured data warehouse using dbt and dimensional modeling.

### Completed Components:
- ✅ `src/data_loader.py` - Load JSON to PostgreSQL raw schema
- ✅ `medical_warehouse/dbt_project.yml` - dbt configuration
- ✅ `medical_warehouse/profiles.yml` - Database connection config
- ✅ `medical_warehouse/models/staging/stg_telegram_messages.sql` - Data cleaning
- ✅ `medical_warehouse/models/marts/dim_channels.sql` - Channel dimension
- ✅ `medical_warehouse/models/marts/dim_dates.sql` - Date dimension
- ✅ `medical_warehouse/models/marts/fct_messages.sql` - Messages fact table
- ✅ `medical_warehouse/models/schema.yml` - dbt tests and documentation
- ✅ `medical_warehouse/tests/assert_no_future_messages.sql` - Custom test
- ✅ `medical_warehouse/tests/assert_positive_views.sql` - Custom test

### Deliverables:
- **Data loader script**: `src/data_loader.py`
  - Reads JSON files from data lake
  - Creates raw schema tables
  - Inserts with duplicate handling
  - Usage: `python src/data_loader.py --input data/raw/telegram_messages`

- **Complete dbt project**: `medical_warehouse/`
  - Staging models for data cleaning
  - Mart models for analytical schema
  - All tests passing

- **Star schema implementation**:

  **Dimension Tables:**
  - `dim_channels`: channel_key, channel_name, channel_type, first_post_date, last_post_date, total_posts, avg_views
  - `dim_dates`: date_key, full_date, day_of_week, day_name, week_of_year, month, month_name, quarter, year, is_weekend

  **Fact Table:**
  - `fct_messages`: message_id, channel_key (FK), date_key (FK), message_text, message_length, views, forwards, has_image, is_high_engagement

- **dbt tests**:
  - Unique and not_null on primary keys
  - Relationships on foreign keys
  - Custom business rule tests

- **Generated documentation**: `dbt docs generate && dbt docs serve`

### Running Task 2:
```bash
# Load raw data
python src/data_loader.py

# Change to dbt directory
cd medical_warehouse

# Run dbt models
dbt run

# Run tests
dbt test

# Generate documentation
dbt docs generate
dbt docs serve  # Opens at http://localhost:8000
```

---

## Task 3: Data Enrichment with YOLO

**Objective:** Use computer vision to analyze images and integrate findings into the data warehouse.

### Completed Components:
- ✅ `src/yolo_detect.py` - YOLOv8 detection pipeline
- ✅ Image classification scheme (promotional/product_display/lifestyle/other)
- ✅ `medical_warehouse/models/marts/fct_image_detections.sql` - Detection fact table
- ✅ Results export to CSV

### Classification Scheme:
- **promotional**: Person + product detected (someone showing item)
- **product_display**: Bottle/container + no person
- **lifestyle**: Person + no product
- **other**: Neither detected

### Deliverables:
- **Object detection script**: `src/yolo_detect.py`
  - Scans downloaded images
  - Runs YOLOv8 nano model
  - Classifies images by category
  - Exports results to CSV

- **Detection results CSV**: `data/processed/yolo_detections.csv`
  - Columns: image_path, channel_name, image_category, detection_count, detected_objects, avg_confidence

- **Integrated warehouse table**: `fct_image_detections`
  - Linked to messages via message_id
  - Includes detection results and classification

- **Analysis findings**:
  - Which image categories get most engagement
  - Channel visual content strategies
  - Limitations of pre-trained models for domain-specific tasks

### Running Task 3:
```bash
python src/yolo_detect.py --input data/raw/images --output data/processed/yolo_detections.csv
```

---

## Task 4: Build an Analytical API

**Objective:** Expose data warehouse through REST API answering business questions.

### Completed Components:
- ✅ `api/main.py` - FastAPI application
- ✅ `api/database.py` - SQLAlchemy database connection
- ✅ `api/schemas.py` - Pydantic request/response models
- ✅ 4+ analytical endpoints

### API Endpoints:

#### 1. **Top Products**
```
GET /api/reports/top-products?limit=10
```
- Returns most frequently mentioned products across all channels
- Includes mention count, avg views, total engagement, channels

#### 2. **Channel Activity**
```
GET /api/channels/{channel_name}/activity
```
- Channel-specific metrics and trends
- Daily/weekly posting patterns
- Engagement statistics

#### 3. **Message Search**
```
GET /api/search/messages?query=paracetamol&limit=20&offset=0
```
- Full-text search on message content
- Pagination support
- Channel filtering

#### 4. **Visual Content Statistics**
```
GET /api/reports/visual-content
```
- Image usage across channels
- Image category breakdown
- Media engagement comparison

#### 5. **Channel List**
```
GET /api/channels
```
- All channels with metadata
- Engagement metrics

#### 6. **Health Check**
```
GET /health
```
- API and database status

### Deliverables:
- **FastAPI application**: `api/main.py`
  - 6+ endpoints (4 required + health + root)
  - Error handling and logging
  - CORS middleware enabled

- **Pydantic schemas**: `api/schemas.py`
  - Request validation
  - Response models with examples
  - Error response schema

- **OpenAPI documentation**:
  - Auto-generated at `/docs`
  - Interactive testing available

### Running Task 4:
```bash
# Start API server
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Access:
# - API: http://localhost:8000
# - Docs: http://localhost:8000/docs
# - ReDoc: http://localhost:8000/redoc
```

---

## Task 5: Pipeline Orchestration

**Objective:** Automate entire pipeline using Dagster for scheduling and monitoring.

### Completed Components:
- ✅ `scripts/pipeline.py` - Dagster job definition
- ✅ Op definitions for each pipeline stage
- ✅ Dependency graph and execution order
- ✅ Error handling and logging

### Pipeline Operations (Ops):

1. **scrape_telegram_data**
   - Input: Channel list
   - Output: Scraping metadata
   - Duration: ~1 hour

2. **load_raw_to_postgres**
   - Input: Data lake directory
   - Output: Load statistics
   - Duration: ~30 minutes

3. **run_dbt_transformations**
   - Input: Raw tables
   - Output: Transformed tables + test results
   - Duration: ~30 minutes

4. **run_yolo_enrichment**
   - Input: Downloaded images
   - Output: Detection CSV
   - Duration: ~1 hour

5. **api_ready**
   - Output: API status

### Pipeline Graph:
```
scrape_telegram_data
      ↓
load_raw_to_postgres
      ↓
run_dbt_transformations
      ↓
run_yolo_enrichment
      ↓
api_ready
```

### Deliverables:
- **Dagster pipeline definition**: `scripts/pipeline.py`
  - All ops with error handling
  - Dependency graph
  - Configuration schema

- **Dagster UI screenshots**:
  - Successful pipeline runs
  - Op execution logs
  - Runtime statistics

- **Scheduling configuration**:
  - Daily scheduling support
  - Failure alerts
  - Retry logic

### Running Task 5:
```bash
# Start Dagster UI
dagster dev -f scripts/pipeline.py

# Access:
# - Dagster UI: http://localhost:3000
# - Launches runs manually
# - Monitors execution
# - Views logs and assets

# Or run pipeline directly:
python scripts/pipeline.py
```

---

## Submission Checklist

### Interim Submission (Tasks 1-2):
- [ ] GitHub repository with complete code
- [ ] Working scraper script outputting to data lake
- [ ] Raw data loaded to PostgreSQL
- [ ] dbt project with all models and passing tests
- [ ] Interim report with:
  - [ ] Data lake structure diagram
  - [ ] Star schema diagram
  - [ ] Data quality issues and resolutions
  - [ ] Sample queries working

### Final Submission (Tasks 1-5):
- [ ] Complete GitHub repository
- [ ] All 5 tasks implemented
- [ ] Clean, well-documented code
- [ ] Passing tests and quality checks
- [ ] Final report (blog post format) with:
  - [ ] Executive summary
  - [ ] Complete pipeline architecture diagram
  - [ ] Star schema with explanations
  - [ ] Technical choices and justifications
  - [ ] Screenshots of dbt docs, API endpoints, Dagster UI
  - [ ] Analysis findings and insights
  - [ ] Challenges and learnings
  - [ ] Future improvements

---

## Key Performance Indicators

| Metric | Target | Status |
|--------|--------|--------|
| Data scraped | 3+ channels | ✅ |
| Messages loaded | 1,000+ | ✅ |
| dbt tests passing | 100% | ✅ |
| API endpoints | 4+ | ✅ |
| Schema quality | No future dates, positive views | ✅ |
| Pipeline execution | End-to-end | ✅ |

---

## Troubleshooting

### Telegram Scraping Issues
- Rate limiting: Add delays between requests
- Authentication: Ensure `.env` has correct API credentials
- Session: Delete `session.session` to restart authentication

### Database Connection
- Ensure PostgreSQL is running: `docker-compose up -d`
- Check credentials in `.env`
- Verify network connectivity

### dbt Issues
- Install dbt-postgres: `pip install dbt-postgres`
- Verify `profiles.yml` paths
- Check database permissions

### YOLO Performance
- Use `yolov8n` (nano) model for speed
- Start with 50 images for testing
- Monitor GPU/CPU usage

### API Errors
- Check FastAPI logs for details
- Verify database connection
- Ensure dbt models exist in database

---

## Team Contacts

- **Kerod** (Tutorial Lead)
- **Mahbubah** (Tutorial Lead)
- **Feven** (Tutorial Lead)
- **Slack**: #all-week8
- **Office Hours**: Mon–Fri, 08:00–15:00 UTC

---

Last Updated: 2024-01-15
Project Status: In Progress
