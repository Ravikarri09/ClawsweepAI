# review/review_service.py

import os

from config import REMIND_AFTER_DAYS


class ReviewService:

    def __init__(self, database):

        self.db = database

    # ----------------------------------------
    # Public Method
    # ----------------------------------------

    def review_pending(self):

        # Activate screenshots whose review date has arrived
        self.db.activate_pending_reviews()

        screenshots = self.db.get_pending_reviews()

        if not screenshots:

            print("\n✅ No screenshots are ready for review.\n")

            return

        print("\n" + "=" * 70)
        print("                SCREENSHOT REVIEW")
        print("=" * 70)

        total = len(screenshots)

        for index, screenshot in enumerate(screenshots, start=1):

            self.review_screenshot(
                screenshot,
                index,
                total
            )

    # ----------------------------------------
    # Review Single Screenshot
    # ----------------------------------------

    def review_screenshot(

        self,

        screenshot,

        current,

        total

    ):

        print(f"\n[{current}/{total}]")

        print(f"Filename : {screenshot['filename']}")

        print(f"Category : {screenshot['category']}")

        print(f"Status   : {screenshot['status']}")

        preview = screenshot["ocr_text"] or "No text detected"

        preview = preview.replace("\n", " ")

        if len(preview) > 150:
            preview = preview[:150] + "..."

        print(f"OCR      : {preview}")

        print("\nActions")

        print("K - Keep")

        print("D - Delete")

        print("R - Remind Later")

        print("S - Skip")

        while True:

            choice = input("\nChoice : ").strip().upper()

            if choice == "K":

                self.keep(screenshot)

                break

            elif choice == "D":

                self.delete(screenshot)

                break

            elif choice == "R":

                self.remind(screenshot)

                break

            elif choice == "S":

                print("Skipped.")

                break

            else:

                print("Invalid choice.")

        print("-" * 70)

    # ----------------------------------------
    # Actions
    # ----------------------------------------

    def keep(self, screenshot):

        self.db.update_status(

            screenshot["filepath"],

            "KEEP"

        )

        print("✅ Screenshot marked as KEEP")

    def delete(self, screenshot):

        try:

            if os.path.exists(screenshot["filepath"]):

                os.remove(

                    screenshot["filepath"]

                )

            self.db.update_status(

                screenshot["filepath"],

                "DELETE"

            )

            print("🗑 Screenshot deleted.")

        except Exception as e:

            print(f"Delete failed : {e}")

    def remind(self, screenshot):

        self.db.remind_later(

            screenshot["filepath"],

            REMIND_AFTER_DAYS

        )

        print(

            f"⏰ Reminder moved by "

            f"{REMIND_AFTER_DAYS} day(s)."

        )