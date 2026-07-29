# Shipping: A Data Product - Medical Telegram Warehouse

An end-to-end ELT (Extract, Load, Transform) data pipeline for Telegram channels selling medical and pharmaceutical products in Ethiopia. Leveraging dbt for transformation, Dagster for orchestration, and YOLOv8 for image enrichment.

## Project Overview

**Business Context:**
Kara Solutions is building a data platform that generates actionable insights about Ethiopian medical businesses using public Telegram channel data. The platform enables stakeholders to answer critical business questions such as:

- What are the top 10 most frequently mentioned medical products across channels?
- How do prices and availability vary across different channels?
- Which channels have the most visual content (product photos)?
- What are daily and weekly trends in posting volume for health-related topics?

**Architecture:**
```
Telegram Channels → Scraper → Raw Data Lake (JSON) → PostgreSQL (Raw Schema)
                                                    ↓
                                          dbt Transformations
                                                    ↓
                                     Data Warehouse (Star Schema)
                                                    ↓
                              YOLO Image Enrichment + FastAPI + Dagster UI
```

## Project Structure

```
medical-telegram-warehouse/
├── .github/
│   └── workflows/
│       └── unittests.yml              # CI/CD pipeline
├── .vscode/
│   └── settings.json                  # IDE configuration
├── .env.example                        # Environment template
├── .gitignore
├── docker-compose.yml                 # PostgreSQL + services
├── Dockerfile                         # Python environment
├── requirements.txt                   # Python dependencies
├── README.md                          # This file
├── data/
│   ├── raw/                          # Raw data lake (scraped data)
│   │   ├── images/                   # Downloaded images
│   │   └── telegram_messages/        # JSON from scraper
│   └── processed/                    # Processed/enriched data
├── logs/                             # Scraper and pipeline logs
├── src/
│   ├── scraper.py                    # Telegram scraper (Telethon)
│   ├── yolo_detect.py                # YOLO image detection
│   ├── data_loader.py                # Load raw data to PostgreSQL
│   └── utils.py                      # Shared utilities
├── api/
│   ├── __init__.py
│   ├── main.py                       # FastAPI application
│   ├── database.py                   # Database connection
│   ├── schemas.py                    # Pydantic models
│   └── routes/
│       ├── products.py               # Product endpoints
│       ├── channels.py               # Channel endpoints
│       └── search.py                 # Search endpoints
├── medical_warehouse/                # dbt project
│   ├── dbt_project.yml
│   ├── profiles.yml                  # dbt database config
│   ├── models/
│   │   ├── staging/
│   │   │   └── stg_telegram_messages.sql
│   │   └── marts/
│   │       ├── dim_channels.sql
│   │       ├── dim_dates.sql
│   │       ├── fct_messages.sql
│   │       └── fct_image_detections.sql
│   └── tests/
│       ├── schema.yml
│       └── custom_tests/
│           ├── assert_no_future_messages.sql
│           └── assert_positive_views.sql
├── notebooks/                        # Analysis notebooks
├── tests/                            # Unit tests
├── scripts/
│   ├── setup_postgres.sql            # Database initialization
│   └── pipeline.py                   # Dagster orchestration
└── TASKS.md                          # Detailed task descriptions
```

## Data Model

### Star Schema

**Fact Table: `fct_messages`**
- `message_id` (PK) - Unique message identifier
- `channel_key` (FK) - Reference to dimension
- `date_key` (FK) - Reference to date dimension
- `message_text` - Full text content
- `message_length` - Calculated field
- `view_count` - Number of views
- `forward_count` - Number of forwards
- `has_image` - Boolean image flag

**Dimension: `dim_channels`**
- `channel_key` (PK) - Surrogate key
- `channel_name` - Channel identifier
- `channel_type` - Classification (Pharmaceutical/Cosmetics/Medical)
- `first_post_date` - Channel creation date
- `last_post_date` - Latest post
- `total_posts` - Message count
- `avg_views` - Average views per message

**Dimension: `dim_dates`**
- `date_key` (PK) - Date identifier
- `full_date` - Calendar date
- `day_of_week` - 0-6 (Monday-Sunday)
- `day_name` - Monday, Tuesday, etc.
- `week_of_year` - Week number
- `month` - Month number
- `month_name` - January, February, etc.
- `quarter` - Q1, Q2, Q3, Q4
- `year` - Calendar year
- `is_weekend` - Boolean flag

**Fact Table: `fct_image_detections`** (from YOLO enrichment)
- `detection_id` (PK)
- `message_id` (FK)
- `channel_key` (FK)
- `date_key` (FK)
- `detected_objects` - JSON array of YOLO detections
- `image_category` - promotional/product_display/lifestyle/other
- `confidence_score` - Detection confidence
- `detection_timestamp` - When detected

## Setup Instructions

### 1. Environment Setup

```bash
# Clone repository
git clone https://github.com/maedotamha/Shipping.git
cd medical-telegram-warehouse

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
# Edit .env with your credentials
```

### 2. Telegram API Configuration

1. Register at https://my.telegram.org
2. Get API ID and API Hash
3. Add to `.env`:
   ```
   TELEGRAM_API_ID=your_api_id
   TELEGRAM_API_HASH=your_api_hash
   TELEGRAM_PHONE_NUMBER=your_phone
   ```

### 3. Database Setup

```bash
# Start PostgreSQL with Docker
docker-compose up -d

# Initialize database schema
psql -h localhost -U postgres -d medical_warehouse -f scripts/setup_postgres.sql
```

### 4. Run Pipeline

```bash
# Task 1: Scrape Telegram channels
python src/scraper.py --channels lobelia4cosmetics,CheMed123,tikvahpharma

# Task 2: Load raw data to PostgreSQL
python src/data_loader.py --input data/raw/telegram_messages

# Task 2: Run dbt transformations
cd medical_warehouse
dbt run
dbt test

# Task 3: YOLO image detection
python src/yolo_detect.py

# Task 4: Start API
uvicorn api.main:app --reload

# Task 5: Run Dagster orchestration
dagster dev -f scripts/pipeline.py
```

## API Endpoints

### Reports
- `GET /api/reports/top-products?limit=10` - Top mentioned products
- `GET /api/reports/visual-content` - Image usage statistics by channel

### Channels
- `GET /api/channels` - List all channels with stats
- `GET /api/channels/{channel_name}/activity` - Channel-specific metrics

### Search
- `GET /api/search/messages?query=paracetamol&limit=20` - Message full-text search

### Documentation
- `GET /docs` - Interactive OpenAPI documentation

## Tasks & Status

### Task 1: Data Scraping & Collection ✓
- [ ] Telegram API setup
- [ ] Scraper implementation (Telethon)
- [ ] Image downloading with folder structure
- [ ] JSON data lake structure
- [ ] Logging and error handling

**Deliverables:**
- Working `src/scraper.py`
- Raw JSON files: `data/raw/telegram_messages/YYYY-MM-DD/{channel}.json`
- Downloaded images: `data/raw/images/{channel}/{message_id}.jpg`
- Scraping logs in `logs/`

### Task 2: Data Modeling & Transformation ✓
- [ ] Load raw data to PostgreSQL
- [ ] dbt project initialization
- [ ] Staging models (data cleaning)
- [ ] Star schema implementation
- [ ] dbt tests (unique, not_null, relationships)
- [ ] Custom business rule tests
- [ ] dbt documentation

**Deliverables:**
- Complete dbt project with passing tests
- `medical_warehouse/models/staging/stg_telegram_messages.sql`
- `medical_warehouse/models/marts/{dim_channels, dim_dates, fct_messages}.sql`
- `dbt test` output showing 0 failures

### Task 3: Data Enrichment (YOLO) ⏳
- [ ] YOLO setup and model download
- [ ] Object detection on images
- [ ] Image classification scheme
- [ ] Integration into data warehouse
- [ ] Visual content analysis

**Deliverables:**
- `src/yolo_detect.py` with detection pipeline
- Detection results CSV
- `medical_warehouse/models/marts/fct_image_detections.sql`
- Analysis of image patterns

### Task 4: Analytical API ⏳
- [ ] FastAPI project setup
- [ ] Database connection via SQLAlchemy
- [ ] 4+ analytical endpoints
- [ ] Pydantic schemas for validation
- [ ] Error handling and logging

**Deliverables:**
- Working `api/main.py` with 4+ endpoints
- Pydantic schemas in `api/schemas.py`
- API documentation screenshots

### Task 5: Pipeline Orchestration ⏳
- [ ] Dagster job definition
- [ ] Ops for each pipeline stage
- [ ] Dependency graph
- [ ] Daily scheduling
- [ ] UI monitoring

**Deliverables:**
- `scripts/pipeline.py` with Dagster job
- Screenshots of Dagster UI showing successful runs

## Key Technologies

| Technology | Purpose |
|-----------|---------|
| **Telethon** | Telegram API client for scraping |
| **PostgreSQL** | Data warehouse backend |
| **dbt** | SQL-based transformations & testing |
| **YOLOv8** | Object detection for image enrichment |
| **FastAPI** | REST API for analytical queries |
| **Dagster** | Workflow orchestration & monitoring |
| **Docker** | Environment reproducibility |

## Development Workflow

```bash
# 1. Create feature branch
git checkout -b task/scraper

# 2. Make changes
# Edit src/scraper.py, etc.

# 3. Run tests
pytest tests/

# 4. Format code
black src/
isort src/

# 5. Commit
git add .
git commit -m "Task 1: Implement Telegram scraper with Telethon"

# 6. Push and create PR
git push origin task/scraper
```

## Data Quality Checks

dbt tests enforce data integrity:
- ✓ Unique message IDs
- ✓ Non-null critical fields
- ✓ Valid channel foreign keys
- ✓ No future-dated messages
- ✓ Non-negative view counts

## Monitoring & Logging

- **Scraper logs**: `logs/scraper_{YYYY-MM-DD}.log`
- **Pipeline logs**: `logs/pipeline_{YYYY-MM-DD}.log`
- **dbt logs**: `medical_warehouse/logs/`
- **API logs**: stdout (configured in FastAPI)
- **Dagster UI**: http://localhost:3000

## Common Issues

### Telegram Rate Limiting
- Add delays between requests: `await asyncio.sleep(2)`
- Implement exponential backoff in retries
- Use session persistence to reduce auth attempts

### PostgreSQL Connection Issues
- Ensure `docker-compose up -d` is running
- Check credentials in `.env`
- Verify network connectivity

### YOLO Model Download
- First run auto-downloads model (~100MB)
- Set `YOLO_MODEL=yolov8n` for nano (lightweight)
- Ensure internet connectivity during first run

## References

- [Telethon Documentation](https://docs.telethon.dev/)
- [dbt Best Practices](https://docs.getdbt.com/guides/best-practices)
- [YOLOv8 Docs](https://docs.ultralytics.com/)
- [FastAPI Tutorial](https://fastapi.tiangolo.com/tutorial/)
- [Dagster Getting Started](https://docs.dagster.io/getting-started)
- [Dimensional Modeling](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimension-modeling-techniques/)

## Submission Deadlines

- **Interim (Tasks 1-2)**: Sunday 28 June 2026, 8:00 PM UTC
- **Final (All Tasks)**: Tuesday 30 June 2026, 8:00 PM UTC

## Team

**Tutors:**
- Kerod
- Mahbubah
- Feven

**Slack:** #all-week8
**Office Hours:** Mon–Fri, 08:00–15:00 UTC

---

Built with ❤️ at Kara Solutions
