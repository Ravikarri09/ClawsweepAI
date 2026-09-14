# utils/file_utils.py

import os
import time
from pathlib import Path


def is_file_readable(filepath):
    """
    Check whether a file exists and can be opened for reading.
    """

    filepath = Path(filepath)

    if not filepath.exists():
        return False

    if not filepath.is_file():
        return False

    try:

        with open(filepath, "rb") as file:

            file.read(1)

        return True

    except (OSError, PermissionError):

        return False


def get_file_size(filepath):
    """
    Return the current file size.
    """

    try:

        return os.path.getsize(filepath)

    except OSError:

        return -1


def is_file_stable(
    filepath,
    check_interval=1.0
):
    """
    Check whether the file size remains unchanged
    during the specified interval.

    This helps detect files that are still being written
    or synced.
    """

    filepath = Path(filepath)

    if not filepath.exists():

        return False

    first_size = get_file_size(filepath)

    if first_size < 0:

        return False

    time.sleep(check_interval)

    second_size = get_file_size(filepath)

    if second_size < 0:

        return False

    return first_size == second_size


def wait_for_file_ready(
    filepath,
    timeout=30,
    check_interval=1.0
):
    """
    Wait until a file exists, is readable, and its size
    remains stable.

    Returns True if the file becomes ready.

    Returns False if timeout is reached.
    """

    filepath = Path(filepath)

    start_time = time.time()

    print(
        f"⏳ Waiting for file to become ready:\n"
        f"   {filepath.name}"
    )

    while True:

        elapsed = time.time() - start_time

        if elapsed >= timeout:

            print(
                f"❌ File was not ready within "
                f"{timeout} seconds."
            )

            return False

        # -------------------------------------------------
        # Check existence
        # -------------------------------------------------

        if not filepath.exists():

            time.sleep(check_interval)

            continue

        # -------------------------------------------------
        # Check readability
        # -------------------------------------------------

        if not is_file_readable(filepath):

            print(
                "   File exists but is not readable yet..."
            )

            time.sleep(check_interval)

            continue

        # -------------------------------------------------
        # Check stable size
        # -------------------------------------------------

        if not is_file_stable(
            filepath,
            check_interval
        ):

            print(
                "   File is still being written/synced..."
            )

            continue

        # -------------------------------------------------
        # READY
        # -------------------------------------------------

        print(
            f"✅ File ready: {filepath.name}"
        )

        return True