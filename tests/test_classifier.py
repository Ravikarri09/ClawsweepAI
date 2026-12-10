import pytest
from ocr.categorizer import ScreenshotCategorizer
from conftest import FakeSemantic, image


@pytest.mark.parametrize('text,category', [
    ('python programming github import function return', 'Coding'),
    ('academic lecture university exam course marks', 'Education'),
    ('financial invoice receipt payment bank transaction', 'Finance'),
    ('', 'General'), ('hi', 'General'),
    ('official certificate resume signature letter documents', 'Documents'),
    ('traceback exception fatal terminal errors stack trace', 'Errors'),
])
def test_content_organization(system, text, category):
    system.ocr.text = text
    file = image(system.config.root / 'sample.png')
    screenshot_id = system.service.process_file(file)
    row = system.db.one('SELECT * FROM screenshots WHERE id=?', (screenshot_id,))
    assert row['category'] == category
    assert row['current_path'] == str(system.config.root / category / 'sample.png')
    assert not file.exists()
    assert row['classification_confidence'] >= 0


def test_confidence_fallback(system):
    system.config.values['classification_threshold'] = 1.0
    classifier = ScreenshotCategorizer(system.config, FakeSemantic())
    assert classifier.classify('python from github')[0] == 'General'


def test_semantic_without_keywords(system):
    system.config.categories['Coding']['keywords'] = []
    classifier = ScreenshotCategorizer(system.config, FakeSemantic())
    assert classifier.classify('software development tutorial')[0] == 'Coding'
