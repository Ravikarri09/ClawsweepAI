from datetime import timedelta
from pathlib import Path
from conftest import duplicate_pair, approve, FIXED_NOW
from core.time_utils import parse
from cleanup.scheduler import CleanupScheduler


def test_approval_starts_six_hours(system):
    request, queue = duplicate_pair(system)
    current = approve(system, request)
    assert parse(current['delete_after']) - FIXED_NOW == timedelta(hours=6)
    assert Path(queue['garbage_path']).exists()


def test_reminder_schedule(system):
    request, _ = duplicate_pair(system)
    approve(system, request)
    for hour in range(6):
        system.scheduler.tick(FIXED_NOW + timedelta(hours=hour))
        assert len(system.notifier.messages) == hour + 1
        system.scheduler.tick(FIXED_NOW + timedelta(hours=hour, seconds=1))
        assert len(system.notifier.messages) == hour + 1
    system.scheduler.tick(FIXED_NOW + timedelta(hours=5, minutes=45))
    assert len(system.notifier.messages) == 7
    assert '0h 15m' in system.notifier.messages[-1][1]


def test_restart_before_deadline_preserves_deadline(system):
    request, _ = duplicate_pair(system)
    current = approve(system, request)
    fresh = CleanupScheduler(system.config, system.db, system.deletion, system.notifier)
    fresh.resume(FIXED_NOW + timedelta(hours=2))
    assert system.db.one('SELECT * FROM cleanup_requests')['delete_after'] == current['delete_after']


def test_restart_overdue_gets_fresh_grace(system):
    request, queue = duplicate_pair(system)
    approve(system, request)
    now = FIXED_NOW + timedelta(hours=8)
    system.scheduler.resume(now)
    system.scheduler.tick(now)
    current = system.db.one('SELECT * FROM cleanup_requests')
    assert parse(current['delete_after']) == now + timedelta(hours=1)
    assert Path(queue['garbage_path']).exists()
    assert len(system.notifier.messages) == 1


def test_unapproved_retained_indefinitely(system):
    _, queue = duplicate_pair(system)
    system.scheduler.tick(FIXED_NOW + timedelta(days=1000))
    assert Path(queue['garbage_path']).exists()
    assert not system.recycled


def test_failed_notification_retains_overdue_files(system):
    request, queue = duplicate_pair(system)
    approve(system, request)
    system.notifier.success = False
    system.scheduler.tick(FIXED_NOW)
    system.scheduler.tick(FIXED_NOW + timedelta(hours=8))
    assert Path(queue['garbage_path']).exists()
    assert not system.recycled
    current = system.db.one('SELECT * FROM cleanup_requests')
    assert parse(current['delete_after']) == FIXED_NOW + timedelta(hours=9)
    assert '1h 0m remaining' in system.notifier.messages[-1][1]


def test_missed_reminders_coalesced(system):
    request, _ = duplicate_pair(system)
    approve(system, request)
    system.scheduler.tick(FIXED_NOW + timedelta(hours=4, minutes=30))
    assert len(system.notifier.messages) == 1
    assert parse(system.db.one('SELECT * FROM cleanup_requests')['next_notification_at']) == FIXED_NOW + timedelta(hours=5)
