"""Fail-closed deletion with independently checked consent and file identity."""
from datetime import timedelta
from contextlib import ExitStack
from pathlib import Path
from core.state_manager import transition
from core.time_utils import utcnow, stamp, parse
from utils.file_utils import safe_path, identity, locked_for_verification
from utils.hash_utils import sha256_file


class SafetyError(ValueError):
    pass


class DeletionManager:
    def __init__(self, config, database, recycler=None):
        self.config, self.db = config, database
        if recycler is None:
            from send2trash import send2trash
            recycler = send2trash
        self.recycler = recycler

    def delete(self, queue_id, now=None):
        if self.config['dry_run']:
            return False
        now = now or utcnow()
        # Serialize consent checks and file mutation with SQLite decisions.
        with self.db.transaction() as connection:
            row = connection.execute('''SELECT q.*,s.status AS screenshot_status,s.is_protected,
                s.current_path,r.status AS request_status,r.approved_at AS request_approved_at,
                r.delete_after AS request_deadline,r.token AS request_token
                FROM cleanup_queue q JOIN screenshots s ON s.id=q.screenshot_id
                JOIN cleanup_requests r ON r.id=q.request_id WHERE q.id=?''', (queue_id,)).fetchone()
            if not row or row['approval_status'] != 'APPROVED' or row['request_status'] != 'APPROVED':
                return False
            if not row['approved_at'] or not row['request_approved_at'] or not row['delete_after'] or not row['request_deadline']:
                return False
            if row['cancelled_at'] or row['is_protected'] or row['screenshot_status'] != 'APPROVED':
                return False
            if max(parse(row['delete_after']), parse(row['request_deadline'])) > now:
                return False
            if row['retry_count'] >= self.config['max_deletion_retries'] or (row['retry_after'] and parse(row['retry_after']) > now):
                return False
            # A cancel already persisted by a protocol process wins over a due deletion.
            if connection.execute("SELECT 1 FROM action_inbox WHERE request_id=? AND token=? AND action IN ('cancel','keep') AND handled_at IS NULL",
                                  (row['request_id'], row['request_token'])).fetchone():
                return False
            guards = ExitStack()
            try:
                path = safe_path(row['garbage_path'], self.config.garbage, direct=True)
                safe_path(path, self.config.root)
                if str(path) != row['current_path'] or not path.is_file():
                    raise SafetyError('File missing or moved')
                guards.enter_context(locked_for_verification(path, allow_delete=True))
                before = path.stat()
                if before.st_nlink != 1:
                    raise SafetyError('Unexpected hard links')
                if (before.st_size != row['approved_size'] or before.st_mtime_ns != row['approved_mtime_ns']
                        or identity(before) != row['approved_identity'] or sha256_file(path) != row['approved_file_hash']):
                    raise SafetyError('Approved file has changed')
                if row['canonical_screenshot_id']:
                    canonical = connection.execute('SELECT * FROM screenshots WHERE id=?', (row['canonical_screenshot_id'],)).fetchone()
                    if not canonical or canonical['status'] not in {'ORGANIZED', 'PROTECTED'}:
                        raise SafetyError('Canonical copy unavailable')
                    canonical_path = safe_path(canonical['current_path'], self.config.root)
                    guards.enter_context(locked_for_verification(canonical_path))
                    if self.config.garbage in canonical_path.parents or not canonical_path.is_file() or sha256_file(canonical_path) != canonical['sha256_hash']:
                        raise SafetyError('Canonical copy missing or changed')
                elif row['cleanup_reason'] in {'EXACT_SHA256', 'VISUAL_TEXT_SEMANTIC'}:
                    raise SafetyError('Duplicate has no canonical copy')
                # Verify again immediately before calling the configured deletion backend.
                after = path.stat()
                if (after.st_size, after.st_mtime_ns, identity(after)) != (before.st_size, before.st_mtime_ns, identity(before)):
                    raise SafetyError('File changed during verification')
                if self.config['recycle_bin']:
                    self.recycler(str(path))
                    status = 'RECYCLED'
                elif self.config['allow_permanent_deletion']:
                    path.unlink()
                    status = 'DELETED'
                else:
                    raise SafetyError('Permanent deletion is disabled')
                if path.exists():
                    raise OSError('Deletion backend left the source file in place')
                transition(connection, row['screenshot_id'], status)
                connection.execute('UPDATE cleanup_queue SET approval_status=?,deleted_at=?,error_message=NULL WHERE id=?', (status, stamp(now), queue_id))
                connection.execute('INSERT INTO activity_logs(event_type,screenshot_id,message,timestamp) VALUES(?,?,?,?)',
                                   (status, row['screenshot_id'], 'Recycle Bin transfer; disk space not guaranteed' if status == 'RECYCLED' else 'Permanently removed', stamp(now)))
                return True
            except FileNotFoundError:
                self._block(connection, row, 'MISSING', 'File unavailable; deletion not assumed successful')
            except (SafetyError, ValueError):
                self._block(connection, row, 'FAILED', 'Safety verification failed; files retained')
            except OSError:
                attempts = row['retry_count'] + 1
                connection.execute("UPDATE cleanup_queue SET retry_count=?,retry_after=?,error_message='Deletion backend unavailable; no permanent fallback' WHERE id=?",
                                   (attempts, stamp(now + timedelta(seconds=self.config['deletion_retry_seconds'])), queue_id))
                if attempts >= self.config['max_deletion_retries']:
                    self._block(connection, row, 'FAILED', 'Deletion retry limit reached; file retained')
            finally:
                guards.close()
        return False

    @staticmethod
    def _block(connection, row, status, message):
        transition(connection, row['screenshot_id'], status)
        connection.execute('UPDATE cleanup_queue SET approval_status=?,error_message=? WHERE id=?', (status, message, row['id']))
