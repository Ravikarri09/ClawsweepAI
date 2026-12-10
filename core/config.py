"""Validated configuration; importing this module never creates user folders."""
from __future__ import annotations
import os
import re
from pathlib import Path
import yaml

BASE_DIR = Path(__file__).resolve().parents[1]
EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.webp'}


def discover_screenshots():
    if os.name == 'nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                               r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders') as key:
                for name in ('{B7BEDE81-DF94-4682-A7D8-57A52620B86F}', 'My Pictures'):
                    try:
                        path = Path(os.path.expandvars(winreg.QueryValueEx(key, name)[0]))
                        return path.resolve() if name.startswith('{') else (path / 'Screenshots').resolve()
                    except OSError:
                        continue
        except OSError:
            pass
    for variable in ('OneDriveConsumer', 'OneDriveCommercial', 'OneDrive'):
        if os.environ.get(variable):
            path = Path(os.environ[variable]) / 'Pictures' / 'Screenshots'
            if path.exists():
                return path.resolve()
    path = Path.home() / 'OneDrive' / 'Pictures' / 'Screenshots'
    return (path if path.exists() else Path.home() / 'Pictures' / 'Screenshots').resolve()


def folder_name(value):
    if (not isinstance(value, str) or not value or value in {'.', '..'}
            or re.search(r'[<>:"/\\|?*\x00-\x1f]', value) or value.endswith((' ', '.'))
            or re.match(r'^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)', value, re.I)):
        raise ValueError('Unsafe Windows folder name')
    return value


class Config:
    def __init__(self, path=None, overrides=None):
        local = BASE_DIR / 'config.local.yaml'
        self.path = Path(path or os.environ.get('CLAWSWEEP_CONFIG') or (local if local.exists() else BASE_DIR / 'config.yaml')).resolve()
        with self.path.open(encoding='utf-8') as stream:
            self.values = yaml.safe_load(stream)
        self.values.update(overrides or {})
        self.root = self._path(self['screenshot_directory']) if self['screenshot_directory'] else discover_screenshots()
        self.data_dir = self._path(self['data_directory'])
        self.database_path = self.data_dir / 'screenshots.db'
        self.garbage = self.root / folder_name(self['garbage_directory'])
        self.categories = self['categories']
        names = [folder_name(name).casefold() for name in self.categories]
        if len(names) != len(set(names)) or self.garbage.name.casefold() in names or 'General' not in self.categories:
            raise ValueError('Categories must be unique, include General, and exclude Garbage')
        for spec in self.categories.values():
            if not isinstance(spec.get('description'), str) or not isinstance(spec.get('keywords'), list):
                raise ValueError('Each category requires description and keywords')
        for key in ('grace_seconds', 'reminder_interval_seconds', 'restart_grace_seconds', 'poll_seconds',
                    'rescan_seconds', 'file_ready_timeout', 'stability_seconds', 'max_deletion_retries'):
            if not isinstance(self[key], (int, float)) or isinstance(self[key], bool) or self[key] <= 0:
                raise ValueError(f'{key} must be positive')
        for key in ('dry_run', 'recycle_bin', 'allow_permanent_deletion'):
            if not isinstance(self[key], bool):
                raise ValueError(f'{key} must be boolean')
        if not self['recycle_bin'] and not self['allow_permanent_deletion']:
            raise ValueError('Permanent deletion requires allow_permanent_deletion: true')
        for key in ('classification_threshold', 'semantic_threshold', 'text_threshold', 'combined_threshold', 'dimension_ratio'):
            if not 0 <= self[key] <= 1:
                raise ValueError(f'{key} must be between zero and one')
        if not 0 <= self['phash_distance'] <= 64:
            raise ValueError('Invalid pHash distance')
        weights = self['duplicate_weights']
        if set(weights) != {'visual', 'semantic', 'text'} or any(v < 0 for v in weights.values()) or abs(sum(weights.values()) - 1) > 1e-6:
            raise ValueError('Duplicate weights must be nonnegative and sum to one')
        for rule in self['temporary_rules']:
            if rule['category'] not in self.categories or rule.get('retention_days', 0) < 0:
                raise ValueError('Invalid temporary rule')
            if '/' in rule.get('filename_glob', '') or '\\' in rule.get('filename_glob', ''):
                raise ValueError('Temporary globs match filenames only')
        if self.data_dir == self.root or self.root in self.data_dir.parents:
            raise ValueError('Application data must be outside the screenshot tree')
        model_dir = self._path(self['model_directory'])
        if model_dir == self.root or self.root in model_dir.parents:
            raise ValueError('Model storage must be outside the screenshot tree')
        for key in ('deletion_retry_seconds', 'final_reminder_seconds'):
            if not isinstance(self[key], (int, float)) or isinstance(self[key], bool) or self[key] < 0:
                raise ValueError(f'{key} must be nonnegative')
        if not isinstance(self['max_deletion_retries'], int):
            raise ValueError('max_deletion_retries must be an integer')
        if not isinstance(self['phash_distance'], int):
            raise ValueError('phash_distance must be an integer')
        if not self['ocr_languages'] or not all(isinstance(value, str) for value in self['ocr_languages']):
            raise ValueError('OCR languages must be a nonempty list of language codes')
        if self['logging_level'] not in {'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'}:
            raise ValueError('Invalid logging level')

    def _path(self, value):
        path = Path(os.path.expandvars(str(value))).expanduser()
        return (path if path.is_absolute() else self.path.parent / path).resolve()

    def __getitem__(self, key):
        return self.values[key]
