"""Request-scoped, authenticated decisions; notification dismissal has no handler."""
import hmac
import secrets
from datetime import timedelta
from core.state_manager import transition
from core.time_utils import utcnow, stamp
from utils.file_utils import safe_path, identity
from utils.hash_utils import sha256_file


class ConsentManager:
    def __init__(self, config, database, restore):
        self.config, self.db, self.restore = config, database, restore

    def apply(self, request_id, action, token, now=None):
        if self.config['dry_run']:
            return False
        now = now or utcnow()
        request = self.db.one('SELECT * FROM cleanup_requests WHERE id=?', (request_id,))
        if not request or not hmac.compare_digest(str(request['token']), str(token)):
            return False
        if action in {'keep', 'cancel'}:
            if request['status'] not in {'PENDING_APPROVAL', 'APPROVED', 'FAILED'}:
                return False
            self.restore.begin(request_id, cancelled=action == 'cancel')
            return True
        if action != 'approve' or request['status'] != 'PENDING_APPROVAL':
            return False
        with self.db.transaction() as connection:
            current = connection.execute('SELECT * FROM cleanup_requests WHERE id=?', (request_id,)).fetchone()
            if current['status'] != 'PENDING_APPROVAL' or not hmac.compare_digest(current['token'], str(token)):
                return False
            rows = connection.execute('''SELECT q.*,s.sha256_hash,s.is_protected,s.status,s.current_path
                FROM cleanup_queue q JOIN screenshots s ON s.id=q.screenshot_id WHERE q.request_id=?''', (request_id,)).fetchall()
            if not rows:
                return False
            snapshots = []
            for row in rows:
                if row['approval_status'] != 'PENDING_APPROVAL' or row['is_protected'] or row['status'] != 'PENDING_APPROVAL':
                    return False
                path = safe_path(row['garbage_path'], self.config.garbage, direct=True)
                if str(path) != row['current_path']:
                    return False
                before = path.stat()
                digest = sha256_file(path)
                after = path.stat()
                if digest != row['sha256_hash'] or (before.st_size, before.st_mtime_ns, identity(before)) != (after.st_size, after.st_mtime_ns, identity(after)):
                    return False
                snapshots.append((row, digest, after))
            deadline = stamp(now + timedelta(seconds=self.config['grace_seconds']))
            for row, digest, stat in snapshots:
                transition(connection, row['screenshot_id'], 'APPROVED')
                connection.execute("""UPDATE cleanup_queue SET approval_status='APPROVED',approved_file_hash=?,
                    approved_size=?,approved_mtime_ns=?,approved_identity=?,approved_at=?,delete_after=?,next_notification_at=? WHERE id=?""",
                    (digest, stat.st_size, stat.st_mtime_ns, identity(stat), stamp(now), deadline, stamp(now), row['id']))
            # Rotating the token makes old approval notifications stale immediately.
            connection.execute("""UPDATE cleanup_requests SET status='APPROVED',token=?,approved_at=?,delete_after=?,
                next_notification_at=?,last_notified_at=NULL WHERE id=?""",
                (secrets.token_urlsafe(32), stamp(now), deadline, stamp(now), request_id))
        self.db.log('APPROVED', message='Explicit request approval recorded')
        return True
