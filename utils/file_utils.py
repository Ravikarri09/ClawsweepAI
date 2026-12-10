"""Constrained path handling and stable image readiness, including cloud files."""
import os
import time
from contextlib import contextmanager
from pathlib import Path
from PIL import Image


def safe_path(path, root, direct=False):
    root = Path(root).resolve(strict=True)
    raw = Path(path).absolute()
    resolved = raw.resolve()
    if resolved == root or root not in resolved.parents:
        raise ValueError('Path is outside the managed directory')
    # Refuse symbolic links / junctions even when they point back into the root.
    for component in (raw, *raw.parents):
        if component == root:
            break
        if component.is_symlink():
            raise ValueError('Symbolic links are not managed')
        if component.exists():
            tag = getattr(component.lstat(), 'st_reparse_tag', 0)
            if tag in (0xA000000C, 0xA0000003):
                raise ValueError('Junctions are not managed')
    if direct and resolved.parent != root:
        raise ValueError('File must be directly inside the specified directory')
    return resolved


def identity(stat):
    return f'{stat.st_dev}:{stat.st_ino}'


def wait_for_file_ready(filepath, timeout=60, check_interval=1, stop_event=None):
    deadline = time.monotonic() + timeout
    previous = None
    stable = 0
    while time.monotonic() < deadline:
        if stop_event is not None and stop_event.is_set():
            return False
        try:
            stat = Path(filepath).stat()
            signature = (stat.st_size, stat.st_mtime_ns)
            stable = stable + 1 if signature == previous and stat.st_size > 0 else 0
            previous = signature
            if stable >= 2:
                with Image.open(filepath) as image:
                    image.verify()
                return True
        except (OSError, ValueError, Image.DecompressionBombError):
            stable = 0
        if stop_event is None:
            time.sleep(check_interval)
        elif stop_event.wait(check_interval):
            return False
    return False


def rename_without_overwrite(source, destination):
    if os.name == 'nt':
        os.rename(source, destination)  # Windows rename refuses an existing destination.
    else:
        os.link(source, destination)
        os.unlink(source)


@contextmanager
def locked_for_verification(path, allow_delete=False):
    """Windows sharing guard denies concurrent writes throughout integrity checks.

    Canonical handles also deny deletion. Cloud/permission failures fail closed.
    Other platforms retain hash/stat guards for portable tests.
    """
    if os.name != 'nt':
        yield
        return
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                   wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    share = 1 | (4 if allow_delete else 0)  # FILE_SHARE_READ | optional FILE_SHARE_DELETE
    handle = kernel.CreateFileW(str(path), 0x80000000, share, None, 3, 0, None)
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield
    finally:
        kernel.CloseHandle(handle)
