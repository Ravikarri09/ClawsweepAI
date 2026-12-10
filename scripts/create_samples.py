"""Generate only synthetic screenshots and a separate sandbox configuration."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageDraw, ImageFont
import yaml
from core.config import BASE_DIR

EXAMPLES = {
    'coding.png': ['Python programming tutorial on GitHub', 'import pathlib', 'def calculate_total(price, quantity):',
                   '    return price * quantity', 'Software development repository and source code'],
    'education.png': ['UNIVERSITY LECTURE NOTES', 'Academic course: Mathematics', 'Semester examination questions',
                      'Assignment: Explain the Pythagorean theorem', 'Study notes for students - quiz and marks'],
    'finance.png': ['BANK PAYMENT RECEIPT', 'Transaction: TXN1001', 'Invoice amount: 100.00',
                    'Account: SAMPLE-0001', 'Payment credited successfully', 'Date: 2030-01-01'],
    'different_amount.png': ['BANK PAYMENT RECEIPT', 'Transaction: TXN1002', 'Invoice amount: 200.00',
                            'Account: SAMPLE-0001', 'Payment credited successfully', 'Date: 2030-01-01'],
}


def create_samples(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    try:
        font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 28)
    except OSError:
        font = ImageFont.load_default(size=28)
    for name, lines in EXAMPLES.items():
        path = directory / name
        if path.exists():
            raise FileExistsError('Use a new empty sample directory to avoid overwriting anything')
        image = Image.new('RGB', (1400, 650), 'white')
        drawing = ImageDraw.Draw(image)
        for index, line in enumerate(lines):
            drawing.text((40, 40 + index * 70), line, font=font, fill='#202020')
        image.save(path)
    blank = directory / 'general.png'
    if blank.exists() or (directory / 'coding_copy.png').exists():
        raise FileExistsError('Sample file already exists')
    Image.new('RGB', (900, 500), '#708db3').save(blank)
    (directory / 'coding_copy.png').write_bytes((directory / 'coding.png').read_bytes())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', required=True)
    parser.add_argument('--live', action='store_true', help='Enable real organization only for generated sample files')
    args = parser.parse_args()
    directory = Path(args.directory).resolve()
    if directory.exists() and any(directory.iterdir()):
        raise ValueError('Choose a new empty directory')
    directory.mkdir(parents=True, exist_ok=True)
    screenshots = directory / 'Screenshots'
    create_samples(screenshots)
    config = yaml.safe_load((BASE_DIR / 'config.yaml').read_text(encoding='utf-8'))
    config.update(screenshot_directory=str(screenshots), data_directory=str(directory / 'state'),
                  model_directory=str(BASE_DIR / 'models'), dry_run=not args.live,
                  grace_seconds=60, reminder_interval_seconds=15, final_reminder_seconds=10,
                  restart_grace_seconds=30, poll_seconds=1, rescan_seconds=10)
    config_path = directory / 'sample-config.yaml'
    config_path.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding='utf-8')
    print(config_path)


if __name__ == '__main__':
    main()
