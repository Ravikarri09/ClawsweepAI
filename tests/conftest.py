import re
from pathlib import Path
from types import SimpleNamespace
from datetime import datetime, timezone
import numpy as np
import pytest
from PIL import Image, ImageDraw
from core.config import Config
from database.database import Database
from services.screenshot_service import ScreenshotService
from cleanup.restore_manager import RestoreManager
from cleanup.consent import ConsentManager
from cleanup.deletion_manager import DeletionManager
from cleanup.scheduler import CleanupScheduler

FIXED_NOW = datetime(2030, 1, 1, tzinfo=timezone.utc)


class FakeSemantic:
    """A deterministic semantic model double; production never imports this module."""
    def encode(self, text):
        if not text.strip():
            return None
        groups = [r'python|programming|github|function|import|software', r'lecture|academic|exam|education|university',
                  r'financial|invoice|receipt|payment|bank', r'certificate|resume|official|documents',
                  r'traceback|exception|terminal errors|fatal']
        vector = np.zeros(8)
        for index, pattern in enumerate(groups):
            if re.search(pattern, text, re.I):
                vector[index] = 1
        if not vector.any():
            vector[7] = 1
        return (vector / np.linalg.norm(vector)).tolist()


class FakeOCR:
    text = 'python programming github import function return'

    def extract_text(self, path):
        return self.text


class FakeNotifier:
    def __init__(self):
        self.messages = []
        self.success = True

    def send(self, *args):
        self.messages.append(args)
        return self.success


@pytest.fixture
def system(tmp_path):
    root = tmp_path / 'Screenshots'
    root.mkdir()
    config = Config(overrides={'screenshot_directory': str(root), 'data_directory': str(tmp_path / 'state'),
                               'dry_run': False, 'stability_seconds': 0.01, 'file_ready_timeout': 0.1})
    db = Database(config.database_path)
    ocr = FakeOCR()
    service = ScreenshotService(config, db, ocr, FakeSemantic())
    service.folders.create()
    restore = RestoreManager(config, db, service.folders)
    consent = ConsentManager(config, db, restore)
    recycled = []

    def recycle(path):
        recycled.append(path)
        Path(path).unlink()

    deletion = DeletionManager(config, db, recycle)
    notifier = FakeNotifier()
    scheduler = CleanupScheduler(config, db, deletion, notifier)
    return SimpleNamespace(config=config, db=db, service=service, restore=restore, consent=consent,
                           deletion=deletion, notifier=notifier, scheduler=scheduler, recycled=recycled, ocr=ocr)


def image(path, color='white', line='Sample screenshot content', size=(640, 360)):
    screenshot = Image.new('RGB', size, color)
    draw = ImageDraw.Draw(screenshot)
    for y in range(20, 300, 30):
        draw.text((20, y), line, fill='black')
    screenshot.save(path)
    return path


def duplicate_pair(system):
    first = image(system.config.root / 'first.png')
    system.service.process_file(first)
    second = image(system.config.root / 'second.png')
    system.service.process_file(second)
    request = system.db.one("SELECT * FROM cleanup_requests WHERE status='PENDING_APPROVAL'")
    queue = system.db.one('SELECT * FROM cleanup_queue WHERE request_id=?', (request['id'],))
    return request, queue


def approve(system, request, now=FIXED_NOW):
    assert system.consent.apply(request['id'], 'approve', request['token'], now)
    return system.db.one('SELECT * FROM cleanup_requests WHERE id=?', (request['id'],))
