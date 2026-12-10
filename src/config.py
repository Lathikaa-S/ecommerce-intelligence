"""Shared paths and environment configuration."""

import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
MODELS = ROOT / "models"
SCHEMA = "commerce"


def engine():
    return create_engine(
        os.getenv(
            "DATABASE_URL", "postgresql+psycopg:///ecommerce_intelligence_portfolio"
        ),
        pool_pre_ping=True,
    )


def ensure_directories():
    for folder in (PROCESSED, REPORTS, MODELS, ROOT / "logs"):
        folder.mkdir(parents=True, exist_ok=True)
