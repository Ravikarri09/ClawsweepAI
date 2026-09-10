# review/review_service.py

import os
import time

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

                print("⏭ Skipped.")

                break

            else:

                print("❌ Invalid choice.")

        print("-" * 70)

    # ----------------------------------------
    # KEEP
    # ----------------------------------------

    def keep(self, screenshot):

        self.db.update_status(

            screenshot["filepath"],

            "KEEP"

        )

        print("✅ Screenshot marked as KEEP")

    # ----------------------------------------
    # DELETE
    # ----------------------------------------

    def delete(self, screenshot):
        filepath = screenshot["filepath"]
        if not os.path.exists(filepath):
            print("file does not exist")
            self.db.update_status(
                filepath,
                "DELETE"
            )
            return True
        try:
            #removes read-only attribute if it exists
            os.chmod(filepath,0o666)
            #windows native delete
            import ctypes
            result=ctypes.windll.kernel32.DeleteFileW(filepath)
            if result:
                self.db.update_status(
                    filepath,
                    "DELETE"
                )
                print("🗑 Screenshot deleted successfully.")
                return True
            else:

                error_code = ctypes.GetLastError()
                print(f"❌ Delete failed with error code: {error_code}")
                print(f"windows error code: {error_code}")
                print("the database record was NOT changed.")
                return False
        except Exception as e:
            print(f"❌ Delete failed with exception: {e}")
            return False

        # ------------------------------------
        # Try deleting multiple times
        # ------------------------------------

        max_attempts = 3

        for attempt in range(1, max_attempts + 1):

            try:

                os.remove(filepath)

                # --------------------------------
                # Verify deletion
                # --------------------------------

                if not os.path.exists(filepath):

                    self.db.update_status(

                        filepath,

                        "DELETE"

                    )

                    print("🗑 Screenshot deleted successfully.")

                    return

            except PermissionError:

                print(
                    f"⚠️ Delete attempt "
                    f"{attempt}/{max_attempts}: "
                    f"Access denied."
                )

                if attempt < max_attempts:

                    print("⏳ Retrying...")

                    time.sleep(1)

            except FileNotFoundError:

                self.db.update_status(

                    filepath,

                    "DELETE"

                )

                print("🗑 Screenshot was already deleted.")

                return

            except Exception as e:

                print(
                    f"❌ Delete failed : {e}"
                )

                return

        # ------------------------------------
        # All attempts failed
        # ------------------------------------

        print(
            "\n❌ Unable to delete the screenshot."
        )

        print(
            "The file may be locked by "
            "OneDrive or another application."
        )

        print(
            "The database record was NOT changed."
        )

    # ----------------------------------------
    # REMIND LATER
    # ----------------------------------------

    def remind(self, screenshot):

        self.db.remind_later(

            screenshot["filepath"],

            

        )

        print(

            f"⏰ Reminder moved by "

            f"{REMIND_AFTER_DAYS} day(s)."

        )