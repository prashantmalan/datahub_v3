"""
Configuration settings for DataHub demo.
"""
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# DataHub connection
DATAHUB_GMS_URL = "http://localhost:8080"
DATAHUB_FRONTEND_URL = "http://localhost:9002"

# Dataset platform configuration
PLATFORM = "file"  # Using 'file' platform for CSV datasets
PLATFORM_INSTANCE = "demo"
ENV = "PROD"  # DataHub environment (PROD, DEV, etc.)

# Data generation settings
NUM_CUSTOMERS = 500
NUM_PRODUCTS = 50
NUM_ORDERS = 2000

# Ensure directories exist
RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
