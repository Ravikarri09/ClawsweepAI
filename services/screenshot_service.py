# services/screenshot_service.py

from database.database import Database
from scanner.scanner import ScreenshotScanner
from ocr.extractor import OCRExtractor
from ocr.categorizer import ScreenshotCategorizer
from review.review_service import ReviewService


class ScreenshotService:

    def __init__(self):

        self.db = Database()
        self.scanner = ScreenshotScanner()
        self.ocr = OCRExtractor()
        self.categorizer = ScreenshotCategorizer()
        self.review = ReviewService(self.db)

    def process_screenshots(self):

        screenshots = self.scanner.scan()

        if not screenshots:
            print("\nNo screenshots found.")
            return

        inserted = 0
        updated = 0
        skipped = 0
        failed = 0

        print(f"\nFound {len(screenshots)} screenshot(s).\n")

        for index, screenshot in enumerate(screenshots, start=1):

            filepath = screenshot["filepath"]

            print("=" * 70)
            print(f"[{index}/{len(screenshots)}] {screenshot['filename']}")

            try:

                record = self.db.get_screenshot(filepath)

                # Already processed
                if record and record["ocr_text"]:

                    print("Status      : Already Processed")

                    skipped += 1

                    continue

                # OCR
                ocr_text = self.ocr.extract_text(filepath)

                # Categorize
                category = self.categorizer.categorize(ocr_text)

                if record:

                    self.db.update_ocr_and_category(
                        filepath,
                        ocr_text,
                        category
                    )

                    updated += 1

                    print("Database    : Updated")

                else:

                    self.db.insert_screenshot(
                        filename=screenshot["filename"],
                        filepath=filepath,
                        created_at=screenshot["created_at"],
                        ocr_text=ocr_text,
                        category=category
                    )

                    inserted += 1

                    print("Database    : Inserted")

                print(f"Category    : {category}")

                if ocr_text:

                    preview = ocr_text.replace("\n", " ")

                    if len(preview) > 100:
                        preview = preview[:100] + "..."

                    print(f"OCR Preview : {preview}")

                else:

                    print("OCR Preview : No text detected")

            except Exception as e:

                failed += 1

                print(f"Error       : {e}")

        # ---------------- Summary ---------------- #

        print("\n" + "=" * 70)
        print("SUMMARY")
        print("=" * 70)

        print(f"Total Found : {len(screenshots)}")
        print(f"Inserted    : {inserted}")
        print(f"Updated     : {updated}")
        print(f"Skipped     : {skipped}")
        print(f"Failed      : {failed}")

        # ---------------- Database ---------------- #

        print("\n========== DATABASE ==========\n")

        rows = self.db.get_all_screenshots()

        for row in rows:

            print(f"Filename : {row['filename']}")
            print(f"Category : {row['category']}")
            print(f"Status   : {row['status']}")
            print("-" * 70)

        # ---------------- Review Queue ---------------- #

        self.review.review_pending()

    def close(self):
        self.db.close()