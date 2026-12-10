from datetime import timedelta
from pathlib import Path
import pytest
from conftest import duplicate_pair, approve, FIXED_NOW
from notifications.activation_handler import enqueue, action_uri


def test_no_approval_no_deletion(system):
    _, queue = duplicate_pair(system)
    assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(days=100))
    assert Path(queue['garbage_path']).exists()


def test_early_deletion_rejected(system):
    request, queue = duplicate_pair(system)
    approve(system, request)
    assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(hours=5))
    assert Path(queue['garbage_path']).exists()


def test_approved_recycle_canonical_survives(system):
    request, queue = duplicate_pair(system)
    approve(system, request)
    assert system.deletion.delete(queue['id'], FIXED_NOW + timedelta(hours=6))
    assert not Path(queue['garbage_path']).exists()
    canonical = system.db.one('SELECT * FROM screenshots WHERE id=?', (queue['canonical_screenshot_id'],))
    assert Path(canonical['current_path']).exists()
    assert system.db.one('SELECT * FROM cleanup_queue')['approval_status'] == 'RECYCLED'
    assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(days=1))
    assert len(system.recycled) == 1


def test_changed_file_not_deleted(system):
    request, queue = duplicate_pair(system)
    approve(system, request)
    with open(queue['garbage_path'], 'ab') as stream:
        stream.write(b'changed')
    assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(hours=7))
    assert Path(queue['garbage_path']).exists()
    assert system.db.one('SELECT * FROM cleanup_queue')['approval_status'] == 'FAILED'


def test_locked_file_bounded_retries(system):
    request, queue = duplicate_pair(system)
    approve(system, request)
    def locked(path):
        raise PermissionError('locked')
    system.deletion.recycler = locked
    for attempt in range(4):
        assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(hours=7, minutes=attempt*2))
    current = system.db.one('SELECT * FROM cleanup_queue')
    assert current['retry_count'] == 3
    assert current['approval_status'] == 'FAILED'
    assert Path(queue['garbage_path']).exists()


def test_outside_garbage_rejected(system, tmp_path):
    request, queue = duplicate_pair(system)
    approve(system, request)
    outside = tmp_path / 'outside.png'
    outside.write_bytes(Path(queue['garbage_path']).read_bytes())
    system.db.execute('UPDATE cleanup_queue SET garbage_path=? WHERE id=?', (str(outside), queue['id']))
    assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(hours=7))
    assert outside.exists()
    assert Path(queue['garbage_path']).exists()


def test_missing_canonical_prevents_deletion(system):
    request, queue = duplicate_pair(system)
    approve(system, request)
    canonical = system.db.one('SELECT * FROM screenshots WHERE id=?', (queue['canonical_screenshot_id'],))
    Path(canonical['current_path']).unlink()
    assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(hours=7))
    assert Path(queue['garbage_path']).exists()


def test_persisted_cancel_wins_deadline(system):
    request, queue = duplicate_pair(system)
    current = approve(system, request)
    assert enqueue(system.db, action_uri(current['id'], 'cancel', current['token']))
    assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(hours=7))
    assert Path(queue['garbage_path']).exists()


def test_missing_file_not_counted_as_deleted(system):
    request, queue = duplicate_pair(system)
    approve(system, request)
    Path(queue['garbage_path']).unlink()
    assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(hours=7))
    assert system.db.one('SELECT * FROM cleanup_queue')['approval_status'] in {'FAILED','MISSING'}


def test_permanent_requires_explicit_opt_in(system):
    from core.config import Config
    with pytest.raises(ValueError):
        Config(overrides={'recycle_bin': False, 'allow_permanent_deletion': False})
