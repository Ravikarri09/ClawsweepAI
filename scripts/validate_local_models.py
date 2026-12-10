"""Real offline OCR / embeddings smoke check; uses only temporary synthetic files."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.config import BASE_DIR, Config
from database.database import Database
from services.screenshot_service import ScreenshotService
from scripts.create_samples import create_samples


def main():
    with tempfile.TemporaryDirectory(prefix='clawsweep-model-smoke-') as temporary:
        directory = Path(temporary)
        root = directory / 'Screenshots'
        create_samples(root)
        config = Config(overrides=dict(screenshot_directory=str(root), data_directory=str(directory / 'state'),
                                       model_directory=str(BASE_DIR / 'models'), dry_run=False))
        database = Database(config.database_path)
        service = ScreenshotService(config, database)
        service.folders.create()
        expected = {'coding.png': 'Coding', 'education.png': 'Education', 'finance.png': 'Finance',
                    'different_amount.png': 'Finance', 'general.png': 'General'}
        for name, category in expected.items():
            screenshot_id = service.process_file(root / name)
            row = database.one('SELECT * FROM screenshots WHERE id=?', (screenshot_id,))
            print(f'{name}: {row["category"]}, confidence={row["classification_confidence"]:.3f}', flush=True)
            assert row['category'] == category, f'Unexpected classification for {name}'
        service.process_file(root / 'coding_copy.png')
        queues = database.all('SELECT * FROM cleanup_queue')
        assert len(queues) == 1 and queues[0]['cleanup_reason'] == 'EXACT_SHA256'
        assert (root / 'Finance' / 'different_amount.png').exists()
        print('PASS: real offline OCR, embeddings, organization, duplicate quarantine and amount-change preservation.', flush=True)


if __name__ == '__main__':
    main()
