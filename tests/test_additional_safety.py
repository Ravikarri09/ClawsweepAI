from datetime import timedelta
from pathlib import Path
import os
import pytest
from conftest import duplicate_pair, approve, FIXED_NOW, image
from core.config import Config
from core.instance import SingleInstance
from core.state_manager import transition
from utils.file_utils import safe_path, wait_for_file_ready


@pytest.mark.parametrize('a,b', [
    ('python def run():\n    return AccountA', 'python def run():\n    return accounta'),
    ('python def run():\n    if ready:\n        return 1', 'python def run():\n    if ready:\n    return 1'),
    ('Invoice receipt payment date 2030-01-01 total 100', 'Invoice receipt payment date 2030-01-02 total 100'),
])
def test_significant_changes_are_preserved(system, a, b):
    system.ocr.text = a
    system.service.process_file(image(system.config.root / 'a.png'))
    system.ocr.text = b
    system.service.process_file(image(system.config.root / 'b.png', '#fefefe'))
    assert not system.db.all('SELECT * FROM cleanup_queue')


def test_deletion_after_cancel_rejected(system):
    request, queue = duplicate_pair(system)
    current = approve(system, request)
    system.consent.apply(request['id'], 'cancel', current['token'])
    assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(days=1))
    assert Path(queue['restore_path']).exists()


def test_changed_before_approval_rejected(system):
    request, queue = duplicate_pair(system)
    with Path(queue['garbage_path']).open('ab') as stream:
        stream.write(b'edit')
    assert not system.consent.apply(request['id'], 'approve', request['token'])


def test_replaced_file_same_hash_rejected(system):
    request, queue = duplicate_pair(system)
    approve(system, request)
    path = Path(queue['garbage_path'])
    old = path.with_suffix('.old')
    path.rename(old)
    path.write_bytes(old.read_bytes())
    assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(hours=7))
    assert path.exists()


def test_recycler_failure_has_no_permanent_fallback(system):
    request, queue = duplicate_pair(system)
    approve(system, request)
    def unavailable(path):
        raise OSError('recycle unavailable')
    system.deletion.recycler = unavailable
    assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(hours=7))
    assert Path(queue['garbage_path']).exists()


def test_retry_wait_respected(system):
    request, queue = duplicate_pair(system)
    approve(system, request)
    def locked(path):
        raise PermissionError('locked')
    system.deletion.recycler = locked
    now = FIXED_NOW + timedelta(hours=7)
    system.deletion.delete(queue['id'], now)
    system.deletion.delete(queue['id'], now + timedelta(seconds=1))
    assert system.db.one('SELECT * FROM cleanup_queue')['retry_count'] == 1


def test_real_windows_write_lock_retains_file(system):
    if os.name != 'nt':
        pytest.skip('Windows sharing semantics')
    from utils.file_utils import locked_for_verification
    request, queue = duplicate_pair(system)
    approve(system, request)
    # Holding a normal writable Python handle conflicts with the read-only share guard.
    with open(queue['garbage_path'], 'r+b'):
        assert not system.deletion.delete(queue['id'], FIXED_NOW + timedelta(hours=7))
    assert Path(queue['garbage_path']).exists()


def test_invalid_transition_fails(system):
    screenshot_id = system.service.process_file(image(system.config.root / 'a.png'))
    with pytest.raises(ValueError):
        with system.db.transaction() as connection:
            transition(connection, screenshot_id, 'DELETED')


def test_single_instance_lock_released(tmp_path):
    a, b = SingleInstance(tmp_path), SingleInstance(tmp_path)
    assert a.acquire()
    assert not b.acquire()
    a.release()
    assert b.acquire()
    b.release()


@pytest.mark.parametrize('name', ['../oops', 'Garbage', 'CON', 'x/y', 'bad.', 'Bad\\folder'])
def test_invalid_category_names(name):
    with pytest.raises(ValueError):
        Config(overrides={'categories': {'General': {'description': 'General', 'keywords': []}, name: {'description': 'invalid', 'keywords': []}}})


def test_explicit_temporary_rules_only(system):
    system.config.values['temporary_rules'] = [{'category': 'Coding', 'filename_glob': 'temp_*', 'retention_days': 0}]
    system.service.process_file(image(system.config.root / 'temp_code.png'))
    assert system.db.one('SELECT * FROM cleanup_queue')['cleanup_reason'] == 'CONFIGURED_TEMPORARY_RULE'


def test_file_stability_and_corrupt_timeout(system):
    path = image(system.config.root / 'ready.png')
    assert wait_for_file_ready(path, timeout=0.2, check_interval=0.01)
    path.write_bytes(b'broken')
    assert not wait_for_file_ready(path, timeout=0.05, check_interval=0.01)


def test_protected_rename_preserves_protection(system):
    screenshot_id = system.service.process_file(image(system.config.root / 'old.png'))
    row = system.db.one('SELECT * FROM screenshots WHERE id=?', (screenshot_id,))
    system.db.execute("UPDATE screenshots SET is_protected=1,status='MISSING' WHERE id=?", (screenshot_id,))
    destination = Path(row['current_path']).with_name('renamed.png')
    Path(row['current_path']).rename(destination)
    assert system.service.process_file(destination) == screenshot_id
    current = system.db.one('SELECT * FROM screenshots WHERE id=?', (screenshot_id,))
    assert current['is_protected'] and current['status'] == 'PROTECTED'
