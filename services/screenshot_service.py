# services/screenshot_service.py

from database.database import Database
from scanner.scanner import ScreenshotScanner
from ocr.extractor import OCRExtractor
from ocr.categorizer import ScreenshotCategorizer


class ScreenshotService:

    def __init__(self):

        self.db = Database()

        self.scanner = ScreenshotScanner()

        self.ocr = OCRExtractor()

        self.categorizer = ScreenshotCategorizer()

    def process_screenshots(self):

        screenshots = self.scanner.scan()

        if not screenshots:

            print("No screenshots found.")

            return

        inserted = 0
        updated = 0
        skipped = 0
        failed = 0

        print(f"\nFound {len(screenshots)} screenshot(s).\n")

        for index, screenshot in enumerate(screenshots, start=1):

            filepath = screenshot["filepath"]

            print(f"[{index}/{len(screenshots)}] {screenshot['filename']}")

            try:

                record = self.db.get_screenshot(filepath)

                # Already processed
                if record and record["ocr_text"]:

                    print("Status      : Already Processed")

                    skipped += 1

                    print("-" * 60)

                    continue

                # OCR
                ocr_text = self.ocr.extract_text(filepath)

                # Category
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

                    print(f"OCR Preview : {preview[:100]}")

                else:

                    print("OCR Preview : No text detected")

            except Exception as e:

                failed += 1

                print(f"Error       : {e}")

            print("-" * 60)

        print("\n========== SUMMARY ==========\n")

        print(f"Total Found : {len(screenshots)}")

        print(f"Inserted    : {inserted}")

        print(f"Updated     : {updated}")

        print(f"Skipped     : {skipped}")

        print(f"Failed      : {failed}")

        print("\n========== SCREENSHOTS ==========\n")

        rows = self.db.get_all_screenshots()

        for row in rows:

            print(f"Filename : {row['filename']}")

            print(f"Category : {row['category']}")

            print(f"Status   : {row['status']}")

            print("-" * 60)

    def close(self):

        self.db.close()