# app.py

from services.screenshot_service import ScreenshotService


def main():

    print("\n" + "=" * 60)
    print("              📸 ClawSweep AI")
    print("=" * 60)

    service = ScreenshotService()

    service.process_screenshots()

    service.close()


if __name__ == "__main__":
    main()