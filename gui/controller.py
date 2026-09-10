# gui/controller.py

from database.database import Database
from review.review_service import ReviewService


class GUIController:

    def __init__(self):

        self.db = Database()

        self.review_service = ReviewService(self.db)

        self.refresh_pending()

    # =========================================================
    # REFRESH PENDING SCREENSHOTS
    # =========================================================

    def refresh_pending(self):

        self.db.activate_pending_reviews()

        self.pending = self.db.get_pending_reviews()

        self.current_index = 0

    # =========================================================
    # CURRENT SCREENSHOT
    # =========================================================

    def get_current_screenshot(self):

        if not self.pending:
            return None

        if self.current_index >= len(self.pending):
            return None

        return self.pending[self.current_index]

    # =========================================================
    # NEXT
    # =========================================================

    def next_screenshot(self):

        if not self.pending:
            return None

        if self.current_index < len(self.pending) - 1:

            self.current_index += 1

            return self.get_current_screenshot()

        return None

    # =========================================================
    # PREVIOUS
    # =========================================================

    def previous_screenshot(self):

        if not self.pending:
            return None

        if self.current_index > 0:

            self.current_index -= 1

            return self.get_current_screenshot()

        return None

    # =========================================================
    # KEEP
    # =========================================================

    def keep_current(self):

        screenshot = self.get_current_screenshot()

        if screenshot is None:
            return False

        self.db.update_status(
            screenshot["filepath"],
            "KEEP"
        )

        self.remove_current_from_queue()

        return True

    # =========================================================
    # DELETE
    # =========================================================

    def delete_current(self):

        screenshot = self.get_current_screenshot()

        if screenshot is None:
            return False

        success = self.review_service.delete(
            screenshot
        )

        if success:

            self.remove_current_from_queue()

            return True

        return False

    # =========================================================
    # REMIND
    # =========================================================

    def remind_current(self):

        screenshot = self.get_current_screenshot()

        if screenshot is None:
            return False

        self.review_service.remind(
            screenshot
        )

        self.remove_current_from_queue()

        return True

    # =========================================================
    # REMOVE CURRENT FROM QUEUE
    # =========================================================

    def remove_current_from_queue(self):

        if not self.pending:
            return

        self.pending.pop(
            self.current_index
        )

        if self.current_index >= len(self.pending):

            self.current_index = max(
                0,
                len(self.pending) - 1
            )

    # =========================================================
    # STATISTICS
    # =========================================================

    def get_statistics(self):

        rows = self.db.get_all_screenshots()

        total = len(rows)

        pending = 0
        kept = 0
        deleted = 0

        for row in rows:

            status = row["status"]

            if status == "PENDING":
                pending += 1

            elif status == "KEEP":
                kept += 1

            elif status == "DELETE":
                deleted += 1

        return {
            "total": total,
            "pending": pending,
            "kept": kept,
            "deleted": deleted
        }

    # =========================================================
    # CLOSE
    # =========================================================

    def close(self):

        self.db.close()