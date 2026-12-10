from pathlib import Path
from conftest import duplicate_pair, approve


def test_keep_restores_protects(system):
    request, queue = duplicate_pair(system)
    assert system.consent.apply(request['id'], 'keep', request['token'])
    assert not Path(queue['garbage_path']).exists()
    row = system.db.one('SELECT * FROM screenshots WHERE id=?', (queue['screenshot_id'],))
    assert Path(row['current_path']).parent == system.config.root / queue['original_category']
    assert row['is_protected'] == 1
    assert row['status'] == 'PROTECTED'


def test_cancel_restores_protects(system):
    request, queue = duplicate_pair(system)
    current = approve(system, request)
    assert system.consent.apply(request['id'], 'cancel', current['token'])
    row = system.db.one('SELECT * FROM cleanup_queue WHERE id=?', (queue['id'],))
    assert row['approval_status'] == 'CANCELLED'
    assert row['cancelled_at'] is not None
    assert Path(queue['restore_path']).exists()


def test_canonical_cannot_enter_garbage(system):
    _, queue = duplicate_pair(system)
    assert system.service.garbage.quarantine(queue['canonical_screenshot_id'], 'CONFIGURED_TEMPORARY_RULE') is None


def test_quarantine_crash_recovered(system, monkeypatch):
    from conftest import image
    screenshot_id = system.service.process_file(image(system.config.root / 'a.png'))
    original = system.service.garbage.finish
    def crash(*args):
        raise RuntimeError('crash')
    monkeypatch.setattr(system.service.garbage, 'finish', crash)
    import pytest
    with pytest.raises(RuntimeError):
        system.service.garbage.quarantine(screenshot_id, 'CONFIGURED_TEMPORARY_RULE')
    monkeypatch.setattr(system.service.garbage, 'finish', original)
    system.service.garbage.recover()
    assert system.db.one('SELECT * FROM cleanup_queue')['approval_status'] == 'PENDING_APPROVAL'


def test_cancel_revokes_consent_before_locked_restore(system, monkeypatch):
    request, queue = duplicate_pair(system)
    current = approve(system, request)
    original = system.service.folders.move
    def locked(*args):
        raise PermissionError('locked')
    monkeypatch.setattr(system.service.folders, 'move', locked)
    assert system.consent.apply(request['id'], 'cancel', current['token'])
    assert system.db.one('SELECT * FROM cleanup_requests WHERE id=?', (request['id'],))['status'] == 'CANCELLED'
    assert system.db.one('SELECT * FROM screenshots WHERE id=?', (queue['screenshot_id'],))['is_protected']
    monkeypatch.setattr(system.service.folders, 'move', original)
    system.restore.recover()
    assert Path(queue['restore_path']).exists()
