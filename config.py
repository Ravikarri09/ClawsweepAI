# config.py

from pathlib import Path

# -------------------------------
# Project Paths
# -------------------------------

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DATABASE_PATH = DATA_DIR / "screenshots.db"

# -------------------------------
# Screenshot Folder
# -------------------------------

SCREENSHOT_FOLDER=Path.home()/"OneDrive"/"Pictures"/"Screenshots"

# -------------------------------
# OCR Settings
# -------------------------------

OCR_LANGUAGE = ["en"]

# -------------------------------
# Review Settings
# -------------------------------

REVIEW_AFTER_DAYS = 7

REMIND_AFTER_DAYS = None

# -------------------------------
# Categories
# -------------------------------

DEFAULT_CATEGORY = "General"
SUPPORTED_EXTENSIONS = [".png", ".jpg", ".jpeg", ".gif", ".bmp"]