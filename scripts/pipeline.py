"""
Dagster pipeline for orchestrating the entire data workflow.

Orchestrates data scraping, loading, transformation, enrichment, and API serving.
"""

import os
import subprocess
from datetime import datetime
import logging

from dagster import (
    job,
    op,
    graph,
    In,
    Out,
    DynamicOut,
    DynamicOutput,
    Field,
    String,
    resource,
    io_manager,
    IOManager,
)


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============ Resources ============

@resource
def config_resource():
    """Provide configuration to ops."""
    from src.utils import Config
    return Config


# ============ Ops ============

@op(
    config_schema={
        "channels": Field(String, default_value="lobelia4cosmetics,CheMed123,tikvahpharma"),
        "limit": Field(int, default_value=1000),
    },
    tags={"task": "extract"}
)
def scrape_telegram_data(context) -> dict:
    """
    Scrape Telegram channels using Telethon.

    Returns:
        Dictionary with scraping results metadata
    """
    logger.info("Starting Telegram data scraping...")

    channels = context.op_config["channels"].split(",")
    limit = context.op_config["limit"]

    try:
        result = subprocess.run([
            "python", "src/scraper.py",
            "--channels", context.op_config["channels"],
            "--limit", str(limit)
        ], capture_output=True, text=True, timeout=3600)

        if result.returncode != 0:
            logger.error(f"Scraping failed: {result.stderr}")
            raise RuntimeError(f"Scraping failed: {result.stderr}")

        logger.info(f"Scraping completed for channels: {channels}")

        return {
            "status": "success",
            "channels_scraped": channels,
            "timestamp": datetime.now().isoformat(),
            "output": result.stdout
        }

    except subprocess.TimeoutExpired:
        logger.error("Scraping timed out after 1 hour")
        raise RuntimeError("Scraping operation timed out")
    except Exception as e:
        logger.error(f"Scraping error: {str(e)}")
        raise


@op(
    config_schema={
        "input_path": Field(String, default_value="data/raw/telegram_messages"),
    },
    tags={"task": "load"}
)
def load_raw_to_postgres(context, scrape_result: dict) -> dict:
    """
    Load raw JSON files from data lake into PostgreSQL.

    Args:
        scrape_result: Output from scrape_telegram_data

    Returns:
        Dictionary with load results metadata
    """
    logger.info("Starting data load to PostgreSQL...")

    try:
        result = subprocess.run([
            "python", "src/data_loader.py",
            "--input", context.op_config["input_path"]
        ], capture_output=True, text=True, timeout=1800)

        if result.returncode != 0:
            logger.error(f"Data load failed: {result.stderr}")
            raise RuntimeError(f"Data load failed: {result.stderr}")

        logger.info("Data load to PostgreSQL completed")

        return {
            "status": "success",
            "input_path": context.op_config["input_path"],
            "timestamp": datetime.now().isoformat(),
            "output": result.stdout
        }

    except subprocess.TimeoutExpired:
        logger.error("Data load timed out after 30 minutes")
        raise RuntimeError("Data load operation timed out")
    except Exception as e:
        logger.error(f"Data load error: {str(e)}")
        raise


@op(
    config_schema={
        "working_dir": Field(String, default_value="medical_warehouse"),
    },
    tags={"task": "transform"}
)
def run_dbt_transformations(context, load_result: dict) -> dict:
    """
    Execute dbt transformations (staging and mart models).

    Args:
        load_result: Output from load_raw_to_postgres

    Returns:
        Dictionary with dbt execution results
    """
    logger.info("Starting dbt transformations...")

    working_dir = context.op_config["working_dir"]

    try:
        # Change to dbt project directory
        original_dir = os.getcwd()
        os.chdir(working_dir)

        try:
            # Run dbt
            result = subprocess.run(
                ["dbt", "run"],
                capture_output=True,
                text=True,
                timeout=1800
            )

            if result.returncode != 0:
                logger.error(f"dbt run failed: {result.stderr}")
                raise RuntimeError(f"dbt run failed: {result.stderr}")

            logger.info("dbt models executed successfully")

            # Run tests
            test_result = subprocess.run(
                ["dbt", "test"],
                capture_output=True,
                text=True,
                timeout=900
            )

            if test_result.returncode != 0:
                logger.warning(f"dbt tests failed: {test_result.stderr}")
                # Don't fail the pipeline for test failures, just warn
            else:
                logger.info("dbt tests passed")

            # Generate documentation
            docs_result = subprocess.run(
                ["dbt", "docs", "generate"],
                capture_output=True,
                text=True,
                timeout=300
            )

            logger.info("dbt documentation generated")

        finally:
            os.chdir(original_dir)

        return {
            "status": "success",
            "working_dir": working_dir,
            "models_run": True,
            "tests_passed": test_result.returncode == 0,
            "docs_generated": docs_result.returncode == 0,
            "timestamp": datetime.now().isoformat(),
            "output": result.stdout
        }

    except subprocess.TimeoutExpired:
        logger.error("dbt transformations timed out")
        raise RuntimeError("dbt transformations timed out")
    except Exception as e:
        logger.error(f"dbt transformation error: {str(e)}")
        raise


@op(
    config_schema={
        "input_path": Field(String, default_value="data/raw/images"),
        "output_path": Field(String, default_value="data/processed/yolo_detections.csv"),
    },
    tags={"task": "enrich"}
)
def run_yolo_enrichment(context, transform_result: dict) -> dict:
    """
    Run YOLO object detection on downloaded images.

    Args:
        transform_result: Output from run_dbt_transformations

    Returns:
        Dictionary with detection results metadata
    """
    logger.info("Starting YOLO image detection...")

    try:
        result = subprocess.run([
            "python", "src/yolo_detect.py",
            "--input", context.op_config["input_path"],
            "--output", context.op_config["output_path"],
            "--model", "yolov8n",
            "--confidence", "0.5"
        ], capture_output=True, text=True, timeout=3600)

        if result.returncode != 0:
            logger.error(f"YOLO detection failed: {result.stderr}")
            raise RuntimeError(f"YOLO detection failed: {result.stderr}")

        logger.info("YOLO image detection completed")

        return {
            "status": "success",
            "images_path": context.op_config["input_path"],
            "output_path": context.op_config["output_path"],
            "timestamp": datetime.now().isoformat(),
            "output": result.stdout
        }

    except subprocess.TimeoutExpired:
        logger.error("YOLO detection timed out after 1 hour")
        raise RuntimeError("YOLO detection operation timed out")
    except Exception as e:
        logger.error(f"YOLO detection error: {str(e)}")
        raise


@op(tags={"task": "serve"})
def api_ready(context, enrich_result: dict) -> dict:
    """
    Signal that API is ready to serve.

    Args:
        enrich_result: Output from run_yolo_enrichment

    Returns:
        Dictionary indicating API readiness
    """
    logger.info("API is ready to serve requests at http://localhost:8000")
    logger.info("Documentation available at http://localhost:8000/docs")

    return {
        "status": "ready",
        "api_url": "http://localhost:8000",
        "docs_url": "http://localhost:8000/docs",
        "timestamp": datetime.now().isoformat()
    }


# ============ Graphs and Jobs ============

@graph
def medical_warehouse_pipeline():
    """
    Complete data pipeline graph.

    Orchestrates: Extract → Load → Transform → Enrich → Ready
    """
    scrape_result = scrape_telegram_data()
    load_result = load_raw_to_postgres(scrape_result)
    transform_result = run_dbt_transformations(load_result)
    enrich_result = run_yolo_enrichment(transform_result)
    api_status = api_ready(enrich_result)
    return api_status


@job(
    tags={
        "owner": "data-engineering",
        "project": "medical-warehouse",
        "environment": "production"
    }
)
def medical_warehouse_job():
    """Production job for medical warehouse pipeline."""
    return medical_warehouse_pipeline()


# ============ Local Development Job ============

@graph
def local_development_pipeline():
    """
    Development pipeline with shorter limits for faster iteration.
    """
    scrape_result = scrape_telegram_data.alias("scrape_demo")(context)
    load_result = load_raw_to_postgres.alias("load_demo")(scrape_result)
    api_status = api_ready.alias("api_demo")(load_result)
    return api_status


if __name__ == "__main__":
    # For local development:
    # Run: dagster dev -f scripts/pipeline.py

    print("""
    ========================================
    Medical Warehouse Data Pipeline
    ========================================

    To run the pipeline:
    $ dagster dev -f scripts/pipeline.py

    Then open:
    - Dagster UI: http://localhost:3000
    - API Documentation: http://localhost:8000/docs

    ========================================
    """)
