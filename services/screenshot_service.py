# services/screenshot_service.py

from pathlib import Path
from datetime import datetime

from database.database import Database
from scanner.scanner import ScreenshotScanner
from ocr.extractor import OCRExtractor
from ocr.categorizer import ScreenshotCategorizer
from review.review_service import ReviewService

from utils.hash_utils import (
    calculate_perceptual_hash,
    calculate_similarity
)


class ScreenshotService:

    # =========================================================
    # INITIALIZATION
    # =========================================================

    def __init__(self):

        self.db = Database()

        self.scanner = ScreenshotScanner()

        self.ocr = OCRExtractor()

        self.categorizer = ScreenshotCategorizer()

        self.review = ReviewService(self.db)

    # =========================================================
    # PROCESS ALL SCREENSHOTS
    # =========================================================

    def process_screenshots(self):

        screenshots = self.scanner.scan()

        if not screenshots:

            print("No screenshots found.")

            return

        print(
            f"\nFound {len(screenshots)} screenshot(s).\n"
        )

        inserted = 0
        updated = 0
        skipped = 0
        failed = 0

        for index, screenshot in enumerate(
            screenshots,
            start=1
        ):

            print(
                f"[{index}/{len(screenshots)}] "
                f"{screenshot['filename']}"
            )

            result = self.process_single_screenshot(
                screenshot
            )

            if result == "INSERTED":
                inserted += 1

            elif result == "UPDATED":
                updated += 1

            elif result == "SKIPPED":
                skipped += 1

            elif result == "FAILED":
                failed += 1

        print("\n========== SUMMARY ==========\n")

        print(f"Total Found : {len(screenshots)}")
        print(f"Inserted    : {inserted}")
        print(f"Updated     : {updated}")
        print(f"Skipped     : {skipped}")
        print(f"Failed      : {failed}")

    # =========================================================
    # PROCESS ONE SCREENSHOT
    # =========================================================

    def process_single_screenshot(self, screenshot):

        filepath = screenshot["filepath"]
        filename = screenshot["filename"]

        try:

            print(
                f"\n📸 Processing: {filename}"
            )

            # =================================================
            # STEP 1 — CHECK EXACT FILEPATH
            # =================================================

            record = self.db.get_screenshot(filepath)

            if record:

                print(
                    "ℹ️ Screenshot already exists "
                    "in database."
                )

                if record["ocr_text"]:

                    print(
                        "⏭ Already processed. Skipping."
                    )

                    return "SKIPPED"

                print(
                    "⚠️ Existing record has no OCR."
                )

                print(
                    "🔄 Processing existing record..."
                )

            # =================================================
            # STEP 2 — CALCULATE PERCEPTUAL HASH
            # =================================================

            print(
                "🧠 Calculating perceptual hash..."
            )

            perceptual_hash = calculate_perceptual_hash(
                filepath
            )

            print(
                f"Hash : {perceptual_hash}"
            )

            # =================================================
            # STEP 3 — CHECK VISUAL DUPLICATES
            # =================================================

            existing_screenshots = (
                self.db.get_all_screenshot_hashes()
            )

            duplicate_found = False

            for existing in existing_screenshots:

                # Don't compare screenshot with itself
                if record and existing["id"] == record["id"]:
                    continue

                existing_hash = existing["perceptual_hash"]

                if not existing_hash:
                    continue

                similarity = calculate_similarity(
                    perceptual_hash,
                    existing_hash
                )

                print(
                    f"Comparing with "
                    f"{existing['filename']} "
                    f"→ {similarity * 100:.2f}%"
                )

                # =================================================
                # DUPLICATE THRESHOLD
                # =================================================

                if similarity >= 0.90:

                    print(
                        "\n⚠️ VISUAL DUPLICATE DETECTED!"
                    )

                    print(
                        f"Current  : {filename}"
                    )

                    print(
                        f"Original : "
                        f"{existing['filename']}"
                    )

                    print(
                        f"Similarity : "
                        f"{similarity * 100:.2f}%"
                    )

                    print(
                        "⏭ Skipping screenshot."
                    )

                    return "SKIPPED"

            # =================================================
            # STEP 4 — EXISTING RECORD WITHOUT OCR
            # =================================================

            if record:

                print(
                    "🔍 Running OCR..."
                )

                ocr_text = self.ocr.extract_text(
                    filepath
                )

                # -------------------------------------------------
                # CATEGORY
                # -------------------------------------------------

                print(
                    "🧠 Categorizing..."
                )

                category = self.categorizer.categorize(
                    ocr_text
                )

                # -------------------------------------------------
                # UPDATE DATABASE
                # -------------------------------------------------

                self.db.update_ocr_and_category(
                    filepath,
                    ocr_text,
                    category
                )

                # Update hash too
                self.db.update_perceptual_hash(
                    filepath,
                    perceptual_hash
                )

                print(
                    "✅ Database updated."
                )

                print(
                    f"Category : {category}"
                )

                return "UPDATED"

            # =================================================
            # STEP 5 — NEW SCREENSHOT
            # =================================================

            print(
                "🆕 New screenshot."
            )

            # =================================================
            # OCR
            # =================================================

            print(
                "🔍 Running OCR..."
            )

            ocr_text = self.ocr.extract_text(
                filepath
            )

            if ocr_text:

                preview = (
                    ocr_text
                    .replace("\n", " ")
                )

                print(
                    f"OCR : {preview[:120]}..."
                )

            else:

                print(
                    "OCR : No text detected"
                )

            # =================================================
            # CATEGORY
            # =================================================

            print(
                "🧠 Categorizing..."
            )

            category = self.categorizer.categorize(
                ocr_text
            )

            print(
                f"Category : {category}"
            )

            # =================================================
            # INSERT WITH HASH
            # =================================================

            self.db.insert_screenshot(

                filename=filename,

                filepath=filepath,

                created_at=screenshot[
                    "created_at"
                ],

                ocr_text=ocr_text,

                category=category,

                perceptual_hash=perceptual_hash
            )

            print(
                "💾 Screenshot stored in database."
            )

            print(
                f"Hash stored : {perceptual_hash}"
            )

            return "INSERTED"

        except Exception as e:

            print(
                f"❌ Processing failed: {e}"
            )

            return "FAILED"

    # =========================================================
    # PROCESS FILE DIRECTLY
    # =========================================================

    def process_file(self, filepath):

        filepath = Path(filepath)

        if not filepath.exists():

            print(
                f"❌ File does not exist:\n"
                f"{filepath}"
            )

            return False

        created_at = datetime.fromtimestamp(
            filepath.stat().st_ctime
        ).strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        screenshot = {

            "filename": filepath.name,

            "filepath": str(
                filepath.resolve()
            ),

            "created_at": created_at
        }

        result = self.process_single_screenshot(
            screenshot
        )

        return result in (
            "INSERTED",
            "UPDATED",
            "SKIPPED"
        )

    # =========================================================
    # REVIEW
    # =========================================================

    def review_pending(self):

        self.review.review_pending()

    # =========================================================
    # CLOSE
    # =========================================================

    def close(self):

        self.db.close()