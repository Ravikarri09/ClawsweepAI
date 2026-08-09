from pathlib import Path
from datetime import datetime
import re

from config import (
    SCREENSHOT_FOLDER,
    SUPPORTED_EXTENSIONS
)


class ScreenshotScanner:

    def scan(self):

        screenshots = []

        if not SCREENSHOT_FOLDER.exists():

            print(f"{SCREENSHOT_FOLDER} does not exist.")

            return screenshots

        for file in SCREENSHOT_FOLDER.iterdir():

            if file.is_file() and file.suffix.lower() in SUPPORTED_EXTENSIONS:

                # Default: filesystem creation time
                created_time = datetime.fromtimestamp(
                    file.stat().st_ctime
                )

                # Try extracting timestamp from filename
                match = re.search(
                    r"(\d{4}-\d{2}-\d{2}) (\d{6})",
                    file.stem
                )

                if match:

                    try:

                        date_part = match.group(1)
                        time_part = match.group(2)

                        created_time = datetime.strptime(
                            f"{date_part} {time_part}",
                            "%Y-%m-%d %H%M%S"
                        )

                    except ValueError:
                        pass

                screenshots.append({

                    "filename": file.name,

                    "filepath": str(file.resolve()),

                    "created_at": created_time.strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )

                })

        return screenshots