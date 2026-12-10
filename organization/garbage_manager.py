"""Durable quarantine intents; no garbage membership grants consent."""
import secrets
from pathlib import Path
from uuid import uuid4
from core.state_manager import transition
from core.time_utils import stamp
from utils.file_utils import safe_path


class GarbageManager:
    def __init__(self, config, database, folders):
        self.config, self.db, self.folders = config, database, folders

    def quarantine(self, screenshot_id, reason, canonical_id=None, scores=None):
        if self.config['dry_run']:
            self.db.log('DRY_RUN_QUARANTINE', screenshot_id, reason)
            return None
        row = self.db.one('SELECT * FROM screenshots WHERE id=?', (screenshot_id,))
        if not row or row['is_protected'] or row['status'] != 'ORGANIZED':
            return None
        # A canonical copy supporting any live quarantine cannot itself be removed.
        if self.db.one("SELECT id FROM cleanup_queue WHERE canonical_screenshot_id=? AND approval_status NOT IN ('RECYCLED','DELETED','RESTORED','CANCELLED')", (screenshot_id,)):
            return None
        destination = self.folders.destination(self.config.garbage, Path(row['current_path']).name)
        request_id = uuid4().hex
        scores = scores or {}
        with self.db.transaction() as connection:
            transition(connection, screenshot_id, 'GARBAGE')
            connection.execute("INSERT INTO cleanup_requests(id,token,status,created_at) VALUES(?,?,'STAGING',?)",
                               (request_id, secrets.token_urlsafe(32), stamp()))
            connection.execute('''INSERT INTO cleanup_queue(
                screenshot_id,request_id,original_category,restore_path,garbage_path,cleanup_reason,
                canonical_screenshot_id,visual_similarity,semantic_similarity,text_similarity,combined_similarity,
                moved_to_garbage_at,approval_status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'STAGING')''',
                (screenshot_id, request_id, row['category'], row['organized_path'] or row['current_path'],
                 str(destination), reason, canonical_id, scores.get('visual'), scores.get('semantic'),
                 scores.get('text'), scores.get('combined'), stamp()))
        self.folders.move(screenshot_id, destination, 'QUARANTINE')
        self.finish(request_id, screenshot_id)
        self.db.log('QUARANTINED', screenshot_id, reason)
        return request_id

    def finish(self, request_id, screenshot_id):
        with self.db.transaction() as connection:
            transition(connection, screenshot_id, 'PENDING_APPROVAL')
            connection.execute("UPDATE cleanup_queue SET approval_status='PENDING_APPROVAL',moved_to_garbage_at=? WHERE request_id=?", (stamp(), request_id))
            connection.execute("UPDATE cleanup_requests SET status='PENDING_APPROVAL',next_notification_at=? WHERE id=?", (stamp(), request_id))

    def recover(self):
        if self.config['dry_run']:
            return
        for row in self.db.all("SELECT * FROM cleanup_queue WHERE approval_status='STAGING'"):
            try:
                record = self.db.one('SELECT * FROM screenshots WHERE id=?', (row['screenshot_id'],))
                path = safe_path(record['current_path'], self.config.root)
                if path != Path(row['garbage_path']):
                    self.folders.move(row['screenshot_id'], row['garbage_path'], 'QUARANTINE')
                self.finish(row['request_id'], row['screenshot_id'])
            except (ValueError, OSError):
                self.db.log('QUARANTINE_RECOVERY_BLOCKED', row['screenshot_id'], 'Files retained; approval remains disabled')
