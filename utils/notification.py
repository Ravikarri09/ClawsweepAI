# utils/notification.py

from winotify import Notification, audio


def send_review_notification(pending_count: int):

    if pending_count <= 0:
        return False

    try:

        toast = Notification(
            app_id="ClawSweep",
            title="🧹 ClawSweep",
            msg=(
                f"You have {pending_count} "
                f"screenshot(s) waiting for review."
            )
        )

        toast.set_audio(
            audio.Default,
            loop=False
        )

        toast.show()

        print(
            f"🔔 Windows notification sent: "
            f"{pending_count} pending screenshot(s)"
        )

        return True

    except Exception as e:

        print(f"❌ Notification error: {e}")

        return False