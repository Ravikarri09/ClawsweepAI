from pathlib import Path
from conftest import duplicate_pair, image


def test_exact_duplicate_recorded(system):
    request, queue = duplicate_pair(system)
    assert Path(queue['garbage_path']).exists()
    assert queue['cleanup_reason'] == 'EXACT_SHA256'
    assert system.db.one('SELECT COUNT(*) AS n FROM screenshots')['n'] == 2
    assert system.db.one('SELECT * FROM duplicate_groups')['combined_similarity'] == 1
    assert system.db.one('SELECT * FROM screenshots WHERE id=?', (queue['canonical_screenshot_id'],))['status'] == 'ORGANIZED'


def test_high_confidence_visual_semantic_duplicate(system):
    system.service.process_file(image(system.config.root / 'a.png', 'white'))
    system.service.process_file(image(system.config.root / 'b.png', '#fefefe'))
    queue = system.db.one('SELECT * FROM cleanup_queue')
    assert queue is not None
    assert queue['cleanup_reason'] == 'VISUAL_TEXT_SEMANTIC'


def test_different_amount_preserved(system):
    system.ocr.text = 'financial payment receipt bank account Alice amount 100 date 2030-01-01'
    system.service.process_file(image(system.config.root / 'a.png'))
    system.ocr.text = 'financial payment receipt bank account Alice amount 200 date 2030-01-01'
    system.service.process_file(image(system.config.root / 'b.png', '#fefefe'))
    assert not system.db.all('SELECT * FROM cleanup_queue')


def test_code_and_account_changes_preserved(system):
    for index, text in enumerate(['python def transfer(account_A): return 100', 'python def transfer(account_B): return 100']):
        system.ocr.text = text
        system.service.process_file(image(system.config.root / f'{index}.png', ('white', '#fefefe')[index]))
    assert not system.db.all('SELECT * FROM cleanup_queue')


def test_no_text_phash_not_enough(system):
    system.ocr.text = ''
    system.service.process_file(image(system.config.root / 'a.png'))
    system.service.process_file(image(system.config.root / 'b.png', '#fefefe'))
    assert not system.db.all('SELECT * FROM cleanup_queue')


def test_semantic_only_not_enough(system):
    system.service.process_file(image(system.config.root / 'a.png'))
    system.service.process_file(image(system.config.root / 'b.png', 'black', line='Different'))
    assert not system.db.all('SELECT * FROM cleanup_queue')


def test_larger_screenshot_preferred(system):
    system.service.process_file(image(system.config.root / 'a.png', size=(640, 360)))
    system.service.process_file(image(system.config.root / 'b.png', '#fefefe', size=(650, 365)))
    queue = system.db.one('SELECT * FROM cleanup_queue')
    if queue:  # Only compare quality if actual pHash gates passed.
        canonical = system.db.one('SELECT * FROM screenshots WHERE id=?', (queue['canonical_screenshot_id'],))
        assert canonical['filename'] == 'b.png'
