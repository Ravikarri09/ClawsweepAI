# watcher/screenshot_watcher.py

import time
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from config import (
    SCREENSHOT_FOLDER,
    SUPPORTED_EXTENSIONS
)

from utils.file_utils import wait_for_file_ready

from services.screenshot_service import ScreenshotService


class ScreenshotHandler(FileSystemEventHandler):

    def __init__(self, service):

        super().__init__()

        self.service = service

    # =========================================================
    # NEW FILE
    # =========================================================

    def on_created(self, event):

        if event.is_directory:
            return

        filepath = Path(event.src_path)

        if filepath.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return

        self.process_file(filepath)

    # =========================================================
    # PROCESS FILE
    # =========================================================

    def process_file(self, filepath):

        print("\n" + "=" * 70)

        print("📸 SCREENSHOT DETECTED")

        print(f"Filename : {filepath.name}")

        print(f"Path     : {filepath}")

        print("=" * 70)

        # -----------------------------------------------------
        # WAIT FOR FILE
        # -----------------------------------------------------

        print(
            "\n⏳ Waiting for file to become ready:"
        )

        print(
            f"   {filepath.name}"
        )

        ready = wait_for_file_ready(
            filepath,
            timeout=60,
            check_interval=1
        )

        if not ready:

            print(
                "\n❌ File was not ready."
            )

            return

        print(
            f"✅ File ready: {filepath.name}"
        )

        # -----------------------------------------------------
        # PROCESS
        #
        # ScreenshotService now handles:
        #
        # 1. Filepath duplicate
        # 2. Perceptual hash
        # 3. Visual duplicate detection
        # 4. OCR
        # 5. Categorization
        # 6. Database insertion
        # -----------------------------------------------------

        print(
            "\n🚀 Starting automatic processing..."
        )

        success = self.service.process_file(
            filepath
        )

        # -----------------------------------------------------
        # RESULT
        # -----------------------------------------------------

        if success:

            print(
                "\n✅ Screenshot processed successfully."
            )

        else:

            print(
                "\n❌ Screenshot processing failed."
            )

        print("-" * 70)


class ScreenshotWatcher:

    def __init__(self):

        self.folder = Path(
            SCREENSHOT_FOLDER
        )

        # -----------------------------------------------------
        # ONE SERVICE INSTANCE
        # -----------------------------------------------------

        self.service = ScreenshotService()

        self.observer = Observer()

        self.handler = ScreenshotHandler(
            self.service
        )

    # =========================================================
    # START
    # =========================================================

    def start(self):

        if not self.folder.exists():

            print(
                "❌ Screenshot folder does not exist:"
            )

            print(self.folder)

            return

        print("\n" + "=" * 70)

        print(
            "        🧹 CLAWSWEEP AUTOMATIC MODE"
        )

        print("=" * 70)

        print(
            "\n📂 Monitoring:"
        )

        print(self.folder)

        print(
            "\n🤖 Automatic processing : ENABLED"
        )

        print(
            "🔍 OCR                   : ENABLED"
        )

        print(
            "🧠 Categorization        : ENABLED"
        )

        print(
            "🔐 Perceptual hashing    : ENABLED"
        )

        print(
            "🗄 Database duplicate check : ENABLED"
        )

        print(
            "\nWaiting for screenshots..."
        )

        print(
            "Press CTRL+C to stop.\n"
        )

        # -----------------------------------------------------
        # START WATCHER
        # -----------------------------------------------------

        self.observer.schedule(
            self.handler,
            str(self.folder),
            recursive=False
        )

        self.observer.start()

        try:

            while True:

                time.sleep(1)

        except KeyboardInterrupt:

            self.stop()

    # =========================================================
    # STOP
    # =========================================================

    def stop(self):

        print(
            "\n🛑 Stopping ClawSweep..."
        )

        self.observer.stop()

        self.observer.join()

        self.service.close()

        print(
            "✅ ClawSweep stopped."
        )


# =============================================================
# RUN
# =============================================================

if __name__ == "__main__":

    watcher = ScreenshotWatcher()

    watcher.start()