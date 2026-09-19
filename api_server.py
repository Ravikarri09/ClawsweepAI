# api_server.py

from pathlib import Path
from threading import Lock
from datetime import datetime

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from config import SCREENSHOT_FOLDER, SUPPORTED_EXTENSIONS
from services.screenshot_service import ScreenshotService
from utils.file_utils import wait_for_file_ready
from utils.notification import send_review_notification

# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="ClawSweep API",
    version="2.1.0"
)


# ============================================================
# CLAWSWEEP SERVICE
# ============================================================

# Keep ONE service instance alive.
#
# Important:
# EasyOCR is expensive to initialize.
# Keeping the service alive prevents the OCR model
# from being loaded for every screenshot.

service = ScreenshotService()


# ============================================================
# PROCESSING LOCK
# ============================================================

# Prevent multiple operations from accessing
# the SQLite database simultaneously.

processing_lock = Lock()


# ============================================================
# REQUEST MODELS
# ============================================================

class ScreenshotRequest(BaseModel):
    filename: str


class ReviewRequest(BaseModel):
    filename: str


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_safe_filename(filename: str) -> str:
    """
    Prevent path traversal.

    Only the filename itself is accepted.
    """

    safe_filename = Path(filename).name

    if not safe_filename:
        raise HTTPException(
            status_code=400,
            detail="Invalid filename"
        )

    return safe_filename


def get_screenshot_path(filename: str) -> Path:
    """
    Return the screenshot path inside SCREENSHOT_FOLDER.
    """

    safe_filename = get_safe_filename(filename)

    return SCREENSHOT_FOLDER / safe_filename


# ============================================================
# BASIC ENDPOINTS
# ============================================================

@app.get("/")
def root():

    return {
        "app": "ClawSweep",
        "status": "running",
        "version": "2.1.0"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


# ============================================================
# SCREENSHOT PROCESSING
# ============================================================

@app.post("/process")
def process_screenshot(request: ScreenshotRequest):

    filename = get_safe_filename(request.filename)

    extension = Path(filename).suffix.lower()

    # --------------------------------------------------------
    # Validate extension
    # --------------------------------------------------------

    if extension not in SUPPORTED_EXTENSIONS:

        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {extension}"
        )

    # --------------------------------------------------------
    # Build filepath
    # --------------------------------------------------------

    filepath = SCREENSHOT_FOLDER / filename

    if not filepath.exists():

        raise HTTPException(
            status_code=404,
            detail=f"Screenshot not found: {filename}"
        )

    # --------------------------------------------------------
    # Logging
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("📸 n8n REQUEST RECEIVED")
    print(f"Filename : {filename}")
    print(f"Path     : {filepath}")
    print("=" * 70)

    # --------------------------------------------------------
    # Wait for OneDrive/file write to finish
    # --------------------------------------------------------

    print("\n⏳ Waiting for screenshot to become ready...")

    ready = wait_for_file_ready(
        filepath,
        timeout=60,
        check_interval=1
    )

    if not ready:

        raise HTTPException(
            status_code=408,
            detail="Screenshot was not ready within 60 seconds"
        )

    print("✅ Screenshot is ready.")

    # --------------------------------------------------------
    # Process screenshot
    # --------------------------------------------------------

    with processing_lock:

        try:

            result = service.process_file(filepath)

            print(f"\n✅ ClawSweep result: {result}")

            return {
                "success": True,
                "filename": filename,
                "result": result
            }

        except Exception as e:

            print(f"\n❌ Processing error: {e}")

            raise HTTPException(
                status_code=500,
                detail=str(e)
            )

# ============================================================
# LATEST SCREENSHOT
# ============================================================

@app.get("/latest")
def get_latest_screenshot():

    with processing_lock:

        try:

            # Get the most recently created screenshot
            row = service.db.get_latest_screenshot()

            if not row:
                return {
                    "success": True,
                    "screenshot": None
                }

            return {
                "success": True,
                "screenshot": {
                    "id": row["id"],
                    "filename": row["filename"],
                    "filepath": row["filepath"],
                    "created_at": row["created_at"],
                    "category": row["category"],
                    "ocr_text": row["ocr_text"] or "",
                    "status": row["status"],
                    "review_after": row["review_after"],
                    "last_prompted": row["last_prompted"]
                }
            }

        except Exception as e:

            print(f"❌ Latest screenshot error: {e}")

            raise HTTPException(
                status_code=500,
                detail=str(e)
            )
# ============================================================
# REVIEW AUTOMATION
# ============================================================

@app.post("/reviews/activate")
def activate_reviews():

    """
    Activate screenshots whose review date has arrived.

    NEW → PENDING
    """

    with processing_lock:

        try:

            service.db.activate_pending_reviews()

            pending = service.db.get_pending_reviews()

            return {
                "success": True,
                "pending_count": len(pending),
                "checked_at": datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            }

        except Exception as e:

            print(f"❌ Review activation error: {e}")

            raise HTTPException(
                status_code=500,
                detail=str(e)
            )

# ============================================================
# WINDOWS NOTIFICATION
# ============================================================

@app.post("/notify")
def notify_reviews():

    """
    Send one Windows notification per day when
    screenshots are waiting for review.
    """

    with processing_lock:

        try:

            pending = service.db.get_pending_reviews()

            pending_count = len(pending)

            if pending_count <= 0:

                return {
                    "success": True,
                    "notified": False,
                    "pending_count": 0,
                    "message": "No screenshots waiting for review."
                }

            # ------------------------------------------------
            # Prevent duplicate notification on same day
            # ------------------------------------------------

            if service.db.was_notified_today("REVIEW"):

                return {
                    "success": True,
                    "notified": False,
                    "pending_count": pending_count,
                    "message": "Review notification already sent today."
                }

            # ------------------------------------------------
            # Send Windows notification
            # ------------------------------------------------

            notified = send_review_notification(
                pending_count
            )

            # ------------------------------------------------
            # Record successful notification
            # ------------------------------------------------

            if notified:

                service.db.record_notification(
                    pending_count,
                    "REVIEW"
                )

            return {
                "success": notified,
                "notified": notified,
                "pending_count": pending_count
            }

        except Exception as e:

            print(
                f"❌ Windows notification error: {e}"
            )

            raise HTTPException(
                status_code=500,
                detail=str(e)
            )
# ============================================================
# GET PENDING REVIEWS
# ============================================================

@app.get("/reviews/pending")
def get_pending_reviews():

    """
    Return screenshots that are ALREADY marked PENDING.

    IMPORTANT:
    This endpoint does NOT activate reviews.

    Activation is handled by:
        POST /reviews/activate
    """

    with processing_lock:

        try:

            rows = service.db.get_pending_reviews()

            reviews = []

            for row in rows:

                reviews.append({
                    "id": row["id"],
                    "filename": row["filename"],
                    "filepath": row["filepath"],
                    "created_at": row["created_at"],
                    "category": row["category"],
                    "ocr_text": row["ocr_text"] or "",
                    "status": row["status"],
                    "review_after": row["review_after"],
                    "last_prompted": row["last_prompted"]
                })

            return {
                "success": True,
                "count": len(reviews),
                "reviews": reviews
            }

        except Exception as e:

            print(f"❌ Pending review error: {e}")

            raise HTTPException(
                status_code=500,
                detail=str(e)
            )


# ============================================================
# KEEP SCREENSHOT
# ============================================================

@app.post("/reviews/keep")
def keep_screenshot(request: ReviewRequest):

    filename = get_safe_filename(request.filename)

    filepath = SCREENSHOT_FOLDER / filename

    with processing_lock:

        try:

            record = service.db.get_screenshot(
                str(filepath.resolve())
            )

            if not record:

                raise HTTPException(
                    status_code=404,
                    detail=f"Screenshot not found in database: {filename}"
                )

            service.db.update_status(
                str(filepath.resolve()),
                "KEEP"
            )

            return {
                "success": True,
                "filename": filename,
                "status": "KEEP"
            }

        except HTTPException:
            raise

        except Exception as e:

            print(f"❌ Keep error: {e}")

            raise HTTPException(
                status_code=500,
                detail=str(e)
            )


# ============================================================
# DELETE SCREENSHOT
# ============================================================

@app.post("/reviews/delete")
def delete_screenshot(request: ReviewRequest):

    filename = get_safe_filename(request.filename)

    filepath = SCREENSHOT_FOLDER / filename

    with processing_lock:

        try:

            record = service.db.get_screenshot(
                str(filepath.resolve())
            )

            if not record:

                raise HTTPException(
                    status_code=404,
                    detail=f"Screenshot not found in database: {filename}"
                )

            # ------------------------------------------------
            # Delete physical file
            # ------------------------------------------------

            if filepath.exists():

                try:

                    filepath.unlink()

                except PermissionError:

                    raise HTTPException(
                        status_code=409,
                        detail=(
                            f"Could not delete {filename}. "
                            "The file may be open, locked, "
                            "or still syncing with OneDrive."
                        )
                    )

            # ------------------------------------------------
            # Delete database record
            # ------------------------------------------------

            service.db.delete_record(
                str(filepath.resolve())
            )

            return {
                "success": True,
                "filename": filename,
                "status": "DELETE"
            }

        except HTTPException:
            raise

        except Exception as e:

            print(f"❌ Delete error: {e}")

            raise HTTPException(
                status_code=500,
                detail=str(e)
            )


# ============================================================
# REMIND LATER
# ============================================================

@app.post("/reviews/remind")
def remind_screenshot(request: ReviewRequest):

    filename = get_safe_filename(request.filename)

    filepath = SCREENSHOT_FOLDER / filename

    with processing_lock:

        try:

            record = service.db.get_screenshot(
                str(filepath.resolve())
            )

            if not record:

                raise HTTPException(
                    status_code=404,
                    detail=f"Screenshot not found in database: {filename}"
                )

            service.db.remind_later(
                str(filepath.resolve())
            )

            return {
                "success": True,
                "filename": filename,
                "status": "NEW",
                "message": "Screenshot postponed for later review."
            }

        except HTTPException:
            raise

        except Exception as e:

            print(f"❌ Remind error: {e}")

            raise HTTPException(
                status_code=500,
                detail=str(e)
            )


# ============================================================
# STATISTICS
# ============================================================

@app.get("/statistics")
def get_statistics():

    with processing_lock:

        try:

            stats = service.db.get_statistics()

            return {
                "success": True,
                **stats
            }

        except Exception as e:

            print(f"❌ Statistics error: {e}")

            raise HTTPException(
                status_code=500,
                detail=str(e)
            )