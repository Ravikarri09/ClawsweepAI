"""Persistent deadlines; every restart gives overdue requests fresh notice and time."""
from datetime import timedelta
from core.time_utils import utcnow, stamp, parse
from notifications.reminder_manager import ReminderManager


class CleanupScheduler:
    def __init__(self, config, database, deletion, notifier):
        self.config, self.db, self.deletion, self.notifier = config, database, deletion, notifier
        self.reminders = ReminderManager(config, database, notifier)

    def resume(self, now=None):
        if self.config['dry_run']:
            return
        now = now or utcnow()
        with self.db.transaction() as connection:
            for row in connection.execute("SELECT * FROM cleanup_requests WHERE status='APPROVED'").fetchall():
                if parse(row['delete_after']) <= now:
                    deadline = stamp(now + timedelta(seconds=self.config['restart_grace_seconds']))
                    connection.execute('UPDATE cleanup_requests SET delete_after=?,restart_extended_at=?,next_notification_at=?,last_notified_at=NULL WHERE id=?',
                                       (deadline, stamp(now), stamp(now), row['id']))
                    connection.execute("UPDATE cleanup_queue SET delete_after=?,next_notification_at=? WHERE request_id=? AND approval_status='APPROVED'", (deadline, stamp(now), row['id']))

    def tick(self, now=None):
        if self.config['dry_run']:
            return
        now = now or utcnow()
        for request in self.db.all("SELECT * FROM cleanup_requests WHERE status IN ('PENDING_APPROVAL','APPROVED')"):
            due = request['next_notification_at'] and parse(request['next_notification_at']) <= now
            expired = request['status'] == 'APPROVED' and parse(request['delete_after']) <= now
            if due and not expired:
                self.reminders.send(request, now)
            if expired:
                # No deletion until the scheduling/restart notification was submitted.
                if not request['last_notified_at'] or (request['restart_extended_at'] and parse(request['last_notified_at']) < parse(request['restart_extended_at'])):
                    deadline = stamp(now + timedelta(seconds=self.config['restart_grace_seconds']))
                    with self.db.transaction() as connection:
                        connection.execute('UPDATE cleanup_requests SET delete_after=? WHERE id=?', (deadline, request['id']))
                        connection.execute("UPDATE cleanup_queue SET delete_after=? WHERE request_id=? AND approval_status='APPROVED'", (deadline, request['id']))
                    request['delete_after'] = deadline
                    self.reminders.send(request, now)
                    continue
                for row in self.db.all("SELECT id FROM cleanup_queue WHERE request_id=? AND approval_status='APPROVED'", (request['id'],)):
                    self.deletion.delete(row['id'], now)
            self._complete(request['id'], now)

    def _complete(self, request_id, now):
        rows = self.db.all('SELECT approval_status FROM cleanup_queue WHERE request_id=?', (request_id,))
        if not rows or any(row['approval_status'] in {'STAGING','PENDING_APPROVAL','APPROVED','RESTORING'} for row in rows):
            return
        if any(row['approval_status'] in {'FAILED', 'MISSING'} for row in rows):
            self.db.execute("UPDATE cleanup_requests SET status='FAILED' WHERE id=?", (request_id,))
            request = self.db.one('SELECT * FROM cleanup_requests WHERE id=?', (request_id,))
            self.notifier.send('ClawSweep AI — Cleanup Paused',
                               'Safety or filesystem checks prevented cleanup. Use Keep to recover available files.',
                               request, [('Keep Files', 'keep'), ('Open Garbage Folder', 'open')])
            return
        recycled = sum(row['approval_status'] == 'RECYCLED' for row in rows)
        permanent = sum(row['approval_status'] == 'DELETED' for row in rows)
        if recycled or permanent:
            request = self.db.one('SELECT * FROM cleanup_requests WHERE id=?', (request_id,))
            if not request['completion_notified_at']:
                success = self.notifier.send('ClawSweep AI — Cleanup Complete',
                    f'{recycled} file(s) moved to Recycle Bin; {permanent} permanently deleted. Recycle Bin contents may still use disk space.')
                if not success:
                    return
                self.db.execute('UPDATE cleanup_requests SET completion_notified_at=? WHERE id=?', (stamp(now), request_id))
            self.db.execute("UPDATE cleanup_requests SET status='COMPLETED',next_notification_at=NULL WHERE id=?", (request_id,))
