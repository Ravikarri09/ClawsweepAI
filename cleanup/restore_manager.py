from pathlib import Path
from core.time_utils import stamp
from utils.file_utils import safe_path
from utils.hash_utils import sha256_file


class RestoreManager:
    def __init__(self, config, database, folders):
        self.config, self.db, self.folders = config, database, folders

    def begin(self, request_id, cancelled=False):
        if self.config['dry_run']:
            return
        # Revoke consent and protect first, before any potentially interrupted move.
        with self.db.transaction() as connection:
            connection.execute("UPDATE cleanup_requests SET status='CANCELLED',cancelled_at=?,next_notification_at=NULL WHERE id=?", (stamp(), request_id))
            connection.execute("UPDATE cleanup_queue SET approval_status='RESTORING',cancelled_at=?,error_message=NULL WHERE request_id=? AND approval_status NOT IN ('RECYCLED','DELETED','MISSING','RESTORED','CANCELLED')", (stamp(), request_id))
            connection.execute("UPDATE screenshots SET is_protected=1 WHERE id IN (SELECT screenshot_id FROM cleanup_queue WHERE request_id=? AND approval_status='RESTORING')", (request_id,))
        self.recover(request_id, cancelled)

    def recover(self, request_id=None, cancelled=True):
        if self.config['dry_run']:
            return
        sql = "SELECT * FROM cleanup_queue WHERE approval_status='RESTORING'"
        args = ()
        if request_id:
            sql += ' AND request_id=?'
            args = (request_id,)
        for row in self.db.all(sql, args):
            try:
                screenshot = self.db.one('SELECT * FROM screenshots WHERE id=?', (row['screenshot_id'],))
                source = safe_path(screenshot['current_path'], self.config.root)
                if not source.is_file():
                    raise FileNotFoundError('Restore file missing')
                category = row['original_category'] if row['original_category'] in self.config.categories else 'General'
                if source.parent == self.config.garbage:
                    destination = self.folders.destination(self.config.root / category, Path(row['restore_path']).name)
                    # Keep/Cancel protects user edits as well as the originally approved content.
                    self.db.execute('UPDATE screenshots SET sha256_hash=? WHERE id=?', (sha256_file(source), screenshot['id']))
                    source = self.folders.move(screenshot['id'], destination, 'RESTORE')
                elif source.parent != self.config.root / category:
                    raise ValueError('Unexpected restore location')
                with self.db.transaction() as connection:
                    connection.execute("UPDATE screenshots SET status='PROTECTED',is_protected=1,organized_path=? WHERE id=?", (str(source), screenshot['id']))
                    connection.execute("UPDATE cleanup_queue SET approval_status=?,error_message=NULL WHERE id=?", ('CANCELLED' if cancelled else 'RESTORED', row['id']))
                self.db.log('RESTORED_PROTECTED', screenshot['id'], 'Deletion consent revoked')
            except (OSError, ValueError):
                self.db.execute("UPDATE cleanup_queue SET error_message='Restore pending: file unavailable or path conflict' WHERE id=?", (row['id'],))
