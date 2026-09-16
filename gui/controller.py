# gui/controller.py

import json
import urllib.request
import urllib.error
from pathlib import Path


class GUIController:

    # =========================================================
    # CONFIGURATION
    # =========================================================

    API_BASE_URL = "http://127.0.0.1:8000"

    def __init__(self):

        self.pending = []
        self.current_index = 0
        self.api_connected = False

        self.refresh_pending()

    # =========================================================
    # HTTP HELPERS
    # =========================================================

    def _request(self, method, endpoint, data=None):

        url = f"{self.API_BASE_URL}{endpoint}"

        body = None

        headers = {
            "Accept": "application/json"
        }

        if data is not None:

            body = json.dumps(data).encode("utf-8")

            headers["Content-Type"] = "application/json"

        request = urllib.request.Request(
            url,
            data=body,
            headers=headers,
            method=method
        )

        try:

            with urllib.request.urlopen(
                request,
                timeout=5
            ) as response:

                response_data = response.read().decode("utf-8")

                self.api_connected = True

                return json.loads(response_data)

        except urllib.error.HTTPError as e:

            self.api_connected = True

            try:
                error_body = e.read().decode("utf-8")
                error_data = json.loads(error_body)
                message = error_data.get(
                    "detail",
                    f"HTTP {e.code}"
                )
            except Exception:
                message = f"HTTP {e.code}"

            print(f"❌ API error: {message}")

            return None

        except (
            urllib.error.URLError,
            TimeoutError,
            ConnectionError
        ) as e:

            self.api_connected = False

            print(f"❌ API connection error: {e}")

            return None

        except Exception as e:

            self.api_connected = False

            print(f"❌ API request error: {e}")

            return None

    # =========================================================
    # REFRESH PENDING SCREENSHOTS
    # =========================================================

    def refresh_pending(self, preserve_current=True):

        # Remember the current screenshot so automatic refresh
        # doesn't unnecessarily jump to another screenshot.

        current_filepath = None

        if preserve_current:

            current = self.get_current_screenshot()

            if current is not None:

                current_filepath = current["filepath"]

        response = self._request(
            "GET",
            "/reviews/pending"
        )

        if response is None:

            return False

        self.pending = response.get(
            "reviews",
            []
        )

        # -----------------------------------------------------
        # Try to preserve current screenshot
        # -----------------------------------------------------

        if current_filepath:

            for index, screenshot in enumerate(
                self.pending
            ):

                if screenshot["filepath"] == current_filepath:

                    self.current_index = index

                    return True

        # -----------------------------------------------------
        # Current screenshot disappeared
        # -----------------------------------------------------

        if self.current_index >= len(self.pending):

            self.current_index = max(
                0,
                len(self.pending) - 1
            )

        return True

    # =========================================================
    # CURRENT SCREENSHOT
    # =========================================================

    def get_current_screenshot(self):

        if not self.pending:

            return None

        if self.current_index < 0:

            self.current_index = 0

        if self.current_index >= len(self.pending):

            return None

        return self.pending[
            self.current_index
        ]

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

        response = self._request(
            "POST",
            "/reviews/keep",
            {
                "filename": screenshot["filename"]
            }
        )

        if not response:

            return False

        if not response.get("success"):

            return False

        self.remove_current_from_queue()

        return True

    # =========================================================
    # DELETE
    # =========================================================

    def delete_current(self):

        screenshot = self.get_current_screenshot()

        if screenshot is None:

            return False

        response = self._request(
            "POST",
            "/reviews/delete",
            {
                "filename": screenshot["filename"]
            }
        )

        if not response:

            return False

        if not response.get("success"):

            return False

        self.remove_current_from_queue()

        return True

    # =========================================================
    # REMIND
    # =========================================================

    def remind_current(self):

        screenshot = self.get_current_screenshot()

        if screenshot is None:

            return False

        response = self._request(
            "POST",
            "/reviews/remind",
            {
                "filename": screenshot["filename"]
            }
        )

        if not response:

            return False

        if not response.get("success"):

            return False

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

        response = self._request(
            "GET",
            "/statistics"
        )

        if response is None:

            return {
                "total": 0,
                "pending": 0,
                "kept": 0,
                "deleted": 0
            }

        return {
            "total": response.get(
                "total",
                0
            ),

            "pending": response.get(
                "pending",
                0
            ),

            "kept": response.get(
                "kept",
                0
            ),

            "deleted": response.get(
                "deleted",
                0
            )
        }

    # =========================================================
    # API STATUS
    # =========================================================

    def is_api_connected(self):

        return self.api_connected

    # =========================================================
    # MANUAL REFRESH
    # =========================================================

    def refresh(self):

        pending_success = self.refresh_pending(
            preserve_current=True
        )

        return pending_success

    # =========================================================
    # CLOSE
    # =========================================================

    def close(self):

        # No database connection needs to be closed anymore.
        #
        # The database belongs to FastAPI.

        pass