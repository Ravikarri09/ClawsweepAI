from pathlib import Path
#project root directory
BASE_DIR = Path(__file__).resolve().parent
#Database path for storing screenshots and metadata
DATABASE_PATH = BASE_DIR / "screenshots.db"/"data"
#screenshot folder path for storing screenshots
SCREENSHOT_FOLDER=Path.home()/"OneDrive"/"Pictures"/"Screenshots"
#allowed file extensions for screenshots
SUPPORTED_EXTENSIONS = [".png", ".jpg", ".jpeg", ".gif", ".bmp"]
#cleanup settings
DELETE_AFTER_DAYS = 7