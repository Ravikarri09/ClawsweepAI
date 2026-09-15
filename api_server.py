# api_server.py

from pathlib import Path
from threading import Lock

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from config import SCREENSHOT_FOLDER, SUPPORTED_EXTENSIONS
from services.screenshot_service import ScreenshotService
from utils.file_utils import wait_for_file_ready


app = FastAPI(
    title="ClawSweep API",
    version="1.0.0"
)

# Keep one service instance alive.
# This is important because EasyOCR should not be initialized
# again for every screenshot.
service = ScreenshotService()

# Prevent two screenshots from being processed simultaneously.
processing_lock = Lock()


class ScreenshotRequest(BaseModel):
    filename: str


@app.get("/")
def root():
    return {
        "app": "ClawSweep",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


@app.post("/process")
def process_screenshot(request: ScreenshotRequest):

    filename = Path(request.filename).name

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {extension}"
        )

    filepath = SCREENSHOT_FOLDER / filename

    if not filepath.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Screenshot not found: {filename}"
        )

    print("\n" + "=" * 70)
    print("📸 n8n REQUEST RECEIVED")
    print(f"Filename : {filename}")
    print(f"Path     : {filepath}")
    print("=" * 70)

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