"""Compatibility exports; new code uses core.config.Config."""
from core.config import BASE_DIR, Config, EXTENSIONS, discover_screenshots

SCREENSHOT_FOLDER = discover_screenshots()
SUPPORTED_EXTENSIONS = sorted(EXTENSIONS)
DATABASE_PATH = BASE_DIR / 'data' / 'screenshots.db'
DEFAULT_CATEGORY = 'General'
