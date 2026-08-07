from pathlib import Path
from datetime import datetime

from config import (
    SCREENSHOT_FOLDER,
    SUPPORTED_EXTENSIONS
)

class ScreenshotScanner:
    def scan(self):
        screenshots=[]
        if not SCREENSHOT_FOLDER.exists():
            print(f"{SCREENSHOT_FOLDER} does not exist.")
            return screenshots
        for file in SCREENSHOT_FOLDER.iterdir():
            if (
            file.is_file() and file.suffix.lower() in SUPPORTED_EXTENSIONS
            ):
                created_time=datetime.fromtimestamp(file.stat().st_ctime).strftime("%Y-%m-%d %H:%M:%S")
                screenshots.append({
                    "filename": file.name,
                    "filepath": str(file.resolve()),
                    "created_at": created_time
                })
        return screenshots