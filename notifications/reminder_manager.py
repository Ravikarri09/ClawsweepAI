from datetime import timedelta
from core.time_utils import parse, stamp


class ReminderManager:
    def __init__(self, config, database, notifier):
        self.config, self.db, self.notifier = config, database, notifier

    def send(self, request, now):
        rows = self.db.all("SELECT s.file_size FROM cleanup_queue q JOIN screenshots s ON s.id=q.screenshot_id WHERE q.request_id=? AND q.approval_status IN ('PENDING_APPROVAL','APPROVED')", (request['id'],))
        if not rows:
            return False
        count = len(rows)
        size = sum(row['file_size'] for row in rows) / 1024 / 1024
        if request['status'] == 'PENDING_APPROVAL':
            title = 'ClawSweep AI — Cleanup Available'
            message = f'{count} redundant or temporary screenshot(s), {size:.2f} MB, moved to Garbage. Approve deletion to start the grace period.'
            actions = [('Approve Deletion', 'approve'), ('Keep Files', 'keep'), ('Open Garbage Folder', 'open')]
        else:
            remaining = max(0, (parse(request['delete_after']) - now).total_seconds())
            hours, remainder = divmod(int(remaining + 59), 3600)
            minutes = remainder // 60
            title = 'ClawSweep AI — Deletion Scheduled'
            message = f'{count} approved screenshot(s), {size:.2f} MB. {hours}h {minutes}m remaining. Cancel to restore and protect them.'
            actions = [('Cancel Deletion', 'cancel'), ('Open Garbage Folder', 'open')]
        successful = self.notifier.send(title, message, request, actions)
        if successful:
            if request['status'] == 'APPROVED':
                deadline = parse(request['delete_after'])
                interval = self.config['reminder_interval_seconds']
                elapsed = max(0, (now - parse(request['approved_at'])).total_seconds())
                # Anchor reminders to approval; skip missed slots instead of replaying a burst.
                next_time = parse(request['approved_at']) + timedelta(seconds=(int(elapsed // interval) + 1) * interval)
                final_time = deadline - timedelta(seconds=self.config['final_reminder_seconds'])
                if now < final_time:
                    next_time = min(next_time, final_time)
                next_time = min(next_time, deadline)
            else:
                next_time = now + timedelta(days=1)
            with self.db.transaction() as connection:
                connection.execute('UPDATE cleanup_requests SET last_notified_at=?,next_notification_at=? WHERE id=?', (stamp(now), stamp(next_time), request['id']))
                connection.execute('UPDATE cleanup_queue SET last_notified_at=?,next_notification_at=? WHERE request_id=?', (stamp(now), stamp(next_time), request['id']))
        else:
            self.db.execute('UPDATE cleanup_requests SET notification_failures=notification_failures+1,next_notification_at=? WHERE id=?',
                            (stamp(now + timedelta(seconds=max(60, self.config['poll_seconds']))), request['id']))
        return successful
