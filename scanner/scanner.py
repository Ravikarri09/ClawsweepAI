from core.config import EXTENSIONS


class ScreenshotScanner:
    def __init__(self, config):
        self.config = config

    def scan(self, include_categories=False):
        directories = [self.config.root]
        if include_categories:
            directories.extend(self.config.root / name for name in self.config.categories)
        for directory in directories:
            if directory.is_dir():
                for path in directory.iterdir():
                    if path.is_file() and path.suffix.lower() in EXTENSIONS:
                        yield path
