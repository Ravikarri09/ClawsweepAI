import hmac
import json
import os
import signal
import time
from pathlib import Path
from threading import Event
from cleanup.consent import ConsentManager
from cleanup.deletion_manager import DeletionManager
from cleanup.restore_manager import RestoreManager
from cleanup.scheduler import CleanupScheduler
from core.instance import SingleInstance
from core.time_utils import stamp
from database.database import Database
from notifications.windows_toast import WindowsToast, open_garbage
from scanner.scanner import ScreenshotScanner
from services.screenshot_service import ScreenshotService
from utils.logger import configure_logging
from watcher.processing_queue import ProcessingQueue
from watcher.screenshot_watcher import ScreenshotWatcher


def database_for(config):
    # Dry-run records cannot masquerade as already organized files after enabling live mode.
    return Database(config.data_dir / ('dry-run.db' if config['dry_run'] else 'screenshots.db'))


class Application:
    def __init__(self, config):
        self.config = config
        self.stop_event = Event()
        self.lock = SingleInstance(config.data_dir)
        self.logger = configure_logging(config)
        self.db = database_for(config)
        self.service = ScreenshotService(config, self.db)
        self.restore = RestoreManager(config, self.db, self.service.folders)
        self.consent = ConsentManager(config, self.db, self.restore)
        self.notifier = WindowsToast()
        self.scheduler = CleanupScheduler(config, self.db, DeletionManager(config, self.db), self.notifier)
        self.queue = ProcessingQueue(self.service)
        self.watcher = ScreenshotWatcher(config, self.queue)
        self.scanner = ScreenshotScanner(config)

    def actions(self):
        for action in self.db.all('SELECT * FROM action_inbox WHERE handled_at IS NULL ORDER BY id'):
            try:
                if action['action'] == 'stop':
                    self.stop_event.set()
                    result = True
                elif action['action'] == 'process':
                    self.scan()
                    result = True
                elif action['action'] == 'open':
                    request = self.db.one('SELECT token FROM cleanup_requests WHERE id=?', (action['request_id'],))
                    result = request and hmac.compare_digest(request['token'], action['token'])
                    if result:
                        open_garbage(self.config)
                elif action['action'] == 'smoke':
                    result = True
                    self.db.log('WINDOWS_SMOKE_ACTIVATION', message='Real protocol activation received')
                else:
                    result = self.consent.apply(action['request_id'], action['action'], action['token'])
                    if result and action['action'] in {'keep', 'cancel'}:
                        self.notifier.send('ClawSweep AI — Cleanup Cancelled', 'Deletion cancelled. Available files are restored and protected; locked files will be retried.')
                self.db.execute('UPDATE action_inbox SET handled_at=?,result=? WHERE id=?', (stamp(), 'APPLIED' if result else 'REJECTED', action['id']))
            except Exception:
                self.logger.warning('Activation deferred; files retained')

    def scan(self, include_categories=False):
        for path in self.scanner.scan(include_categories):
            self.queue.submit(path)

    def reconcile(self):
        if not self.config['dry_run']:
            self.service.folders.recover()
            self.service.garbage.recover()
            self.restore.recover()
        # Missing files are never counted as successful deletion.
        for row in self.db.all("SELECT * FROM screenshots WHERE status NOT IN ('DELETED','RECYCLED','MISSING')"):
            from utils.file_utils import safe_path
            try:
                safe_path(row['current_path'], self.config.root)
                exists = Path(row['current_path']).is_file()
            except (OSError, ValueError):
                exists = False
            if not exists:
                self.db.execute("UPDATE screenshots SET status='MISSING' WHERE id=?", (row['id'],))
                self.db.execute("UPDATE cleanup_queue SET approval_status='MISSING',error_message='File missing during reconciliation' WHERE screenshot_id=? AND approval_status NOT IN ('RECYCLED','DELETED','CANCELLED','RESTORED')", (row['id'],))

    def run(self):
        if not self.lock.acquire():
            self.logger.info('Another instance already owns this data directory')
            return 0
        started_queue = started_watcher = False
        heartbeat = self.config.data_dir / 'status.json'
        try:
            self.config.root.mkdir(parents=True, exist_ok=True)
            self.service.folders.create()
            self.reconcile()
            self.actions()
            self.scheduler.resume()
            for name in ('SIGINT', 'SIGTERM'):
                signal.signal(getattr(signal, name), lambda *_: self.stop_event.set())
            self.queue.start()
            started_queue = True
            self.watcher.start()
            started_watcher = True
            self.scan(include_categories=True)
            next_scan = time.monotonic() + self.config['rescan_seconds']
            self.logger.info('Background service started; dry_run=%s', self.config['dry_run'])
            while not self.stop_event.is_set():
                try:
                    self.actions()
                    if self.stop_event.is_set():
                        break
                    self.restore.recover()
                    self.scheduler.tick()
                    if time.monotonic() >= next_scan:
                        self.scan()
                        for row in self.db.all("SELECT * FROM screenshots WHERE status='ORGANIZED' AND is_protected=0"):
                            self.service.apply_temporary_rules(row)
                        next_scan = time.monotonic() + self.config['rescan_seconds']
                    temporary = heartbeat.with_suffix('.tmp')
                    temporary.write_text(json.dumps(dict(pid=os.getpid(), heartbeat=stamp(), dry_run=self.config['dry_run'], queued=self.queue.queue.qsize())), encoding='utf-8')
                    temporary.replace(heartbeat)
                except Exception:
                    self.logger.warning('Background cycle failed; retrying without granting consent')
                self.stop_event.wait(self.config['poll_seconds'])
            return 0
        finally:
            if started_watcher:
                self.watcher.stop()
            if started_queue:
                self.queue.stop()
            if heartbeat.exists():
                heartbeat.unlink()
            self.lock.release()
            self.logger.info('Background service stopped')
