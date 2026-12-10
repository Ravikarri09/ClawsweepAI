from pathlib import Path
from conftest import image
from utils.hash_utils import sha256_file


def test_collision_never_overwrites(system):
    target = image(system.config.root / 'Coding' / 'same.png', 'red')
    before = target.read_bytes()
    system.service.process_file(image(system.config.root / 'same.png'))
    assert target.read_bytes() == before
    assert len(list(target.parent.glob('same*.png'))) == 2


def test_protected_not_quarantined(system):
    screenshot_id = system.service.process_file(image(system.config.root / 'a.png'))
    system.db.execute("UPDATE screenshots SET is_protected=1,status='PROTECTED' WHERE id=?", (screenshot_id,))
    assert system.service.garbage.quarantine(screenshot_id, 'EXACT_SHA256') is None
    system.service.process_file(image(system.config.root / 'b.png'))
    original = system.db.one('SELECT * FROM screenshots WHERE id=?', (screenshot_id,))
    assert Path(original['current_path']).exists()
    assert original['status'] == 'PROTECTED'


def test_move_recovery_after_rename_before_db_commit(system, monkeypatch):
    screenshot_id = system.service.process_file(image(system.config.root / 'a.png'))
    row = system.db.one('SELECT * FROM screenshots WHERE id=?', (screenshot_id,))
    target = system.config.garbage / 'a.png'
    original_finish = system.service.folders.finish
    def crash(*args):
        raise RuntimeError('simulated abrupt crash')
    monkeypatch.setattr(system.service.folders, 'finish', crash)
    import pytest
    with pytest.raises(RuntimeError):
        system.service.folders.move(screenshot_id, target, 'QUARANTINE')
    assert target.exists()
    assert not Path(row['current_path']).exists()
    monkeypatch.setattr(system.service.folders, 'finish', original_finish)
    system.service.folders.recover()
    recovered = system.db.one('SELECT * FROM screenshots WHERE id=?', (screenshot_id,))
    assert recovered['current_path'] == str(target)
    assert sha256_file(target) == recovered['sha256_hash']


def test_unicode_filename(system):
    screenshot_id = system.service.process_file(image(system.config.root / 'नोट hello 世界.png'))
    assert Path(system.db.one('SELECT current_path FROM screenshots WHERE id=?', (screenshot_id,))['current_path']).exists()


def test_repeat_processing_idempotent(system):
    screenshot_id = system.service.process_file(image(system.config.root / 'a.png'))
    path = system.db.one('SELECT current_path FROM screenshots WHERE id=?', (screenshot_id,))['current_path']
    assert system.service.process_file(path) == screenshot_id
    assert system.db.one('SELECT COUNT(*) AS n FROM screenshots')['n'] == 1


def test_dry_run_does_not_move_or_create_categories(system):
    system.config.values['dry_run'] = True
    file = image(system.config.root / 'dry.png')
    system.service.process_file(file)
    assert file.exists()
    assert not (system.config.root / 'Coding' / 'dry.png').exists()
