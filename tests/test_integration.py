import sqlite3
import time
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from conftest import image, FIXED_NOW, FakeSemantic
from database.database import Database
from core.time_utils import parse
from watcher.processing_queue import ProcessingQueue
from watcher.screenshot_watcher import ScreenshotWatcher
from notifications.activation_handler import enqueue, action_uri


def test_real_watcher_to_garbage_to_approved_cleanup(system):
    queue = ProcessingQueue(system.service)
    watcher = ScreenshotWatcher(system.config, queue)
    queue.start()
    watcher.start()
    try:
        image(system.config.root / 'one.png')
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not (system.config.root / 'Coding' / 'one.png').exists():
            time.sleep(0.02)
        assert (system.config.root / 'Coding' / 'one.png').exists()
        image(system.config.root / 'two.png')
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not system.db.one("SELECT * FROM cleanup_queue WHERE approval_status='PENDING_APPROVAL'"):
            time.sleep(0.02)
        request = system.db.one('SELECT * FROM cleanup_requests')
        assert request and request['status'] == 'PENDING_APPROVAL'
        assert enqueue(system.db, action_uri(request['id'], 'approve', request['token']))
        action = system.db.one('SELECT * FROM action_inbox')
        assert system.consent.apply(action['request_id'], action['action'], action['token'], FIXED_NOW)
        system.scheduler.tick(FIXED_NOW)
        assert system.notifier.messages
        system.scheduler.tick(FIXED_NOW + timedelta(hours=6))
        assert system.db.one('SELECT * FROM cleanup_queue')['approval_status'] == 'RECYCLED'
        assert (system.config.root / 'Coding' / 'one.png').exists()
    finally:
        watcher.stop()
        queue.stop()


def test_move_events_exclude_categories_and_garbage(system):
    queue = ProcessingQueue(system.service)
    watcher = ScreenshotWatcher(system.config, queue)
    for directory in ('Coding', 'Garbage'):
        watcher.handler.on_moved(SimpleNamespace(is_directory=False, dest_path=str(system.config.root / directory / 'a.png')))
    assert queue.queue.empty()
    watcher.handler.on_created(SimpleNamespace(is_directory=False, src_path=str(system.config.root / 'a.png')))
    watcher.handler.on_modified(SimpleNamespace(is_directory=False, src_path=str(system.config.root / 'a.png')))
    assert queue.queue.qsize() == 1


def test_legacy_migration_preserves_rows_and_never_grants_consent(tmp_path):
    path = tmp_path / 'legacy.db'
    connection = sqlite3.connect(path)
    connection.execute('CREATE TABLE screenshots(id INTEGER PRIMARY KEY,filename TEXT NOT NULL,filepath TEXT UNIQUE NOT NULL,created_at TEXT NOT NULL,ocr_text TEXT,category TEXT,status TEXT)')
    connection.executemany('INSERT INTO screenshots VALUES(?,?,?,?,?,?,?)', [
        (1, 'a.png', 'old/a.png', '2020-01-01', 'sensitive content', 'Payment', 'KEEP'),
        (2, 'b.png', 'old/b.png', '2020-01-01', 'old content', 'Programming', 'DELETE'),
        (3, 'c.png', 'old/c.png', '2020-01-01', '', 'General', 'PENDING')])
    connection.commit()
    connection.close()
    database = Database(path)
    assert database.one('SELECT COUNT(*) AS n FROM screenshots')['n'] == 3
    assert database.one('SELECT * FROM screenshots WHERE id=1')['is_protected'] == 1
    assert database.one('SELECT * FROM screenshots WHERE id=2')['status'] == 'MISSING'
    assert database.one('SELECT * FROM screenshots WHERE id=3')['status'] == 'NEW'
    assert not database.all('SELECT * FROM cleanup_queue')
    assert path.with_suffix('.pre-v1.db').exists()
    Database(path)
    assert database.one('SELECT * FROM screenshots WHERE id=1')['ocr_text'] == 'sensitive content'


def test_corrupt_image_retained(system):
    path = system.config.root / 'corrupt.png'
    path.write_bytes(b'not an image')
    import pytest
    with pytest.raises(OSError):
        system.service.process_file(path)
    assert path.exists()
    assert not system.db.all('SELECT * FROM cleanup_queue')


def test_custom_categories_created(system):
    system.config.categories['Recipes'] = {'description': 'Cooking recipes', 'keywords': ['recipe']}
    system.service.folders.create()
    assert (system.config.root / 'Recipes').is_dir()
