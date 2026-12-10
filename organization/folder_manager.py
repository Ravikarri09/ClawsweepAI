from pathlib import Path
from uuid import uuid4
from core.time_utils import stamp
from utils.file_utils import safe_path, rename_without_overwrite
from utils.hash_utils import sha256_file


class FolderManager:
    def __init__(self, config, database):
        self.config, self.db = config, database

    def create(self):
        if self.config['dry_run']:
            return
        self.config.root.mkdir(parents=True, exist_ok=True)
        for name in (*self.config.categories, self.config.garbage.name):
            safe_path(self.config.root / name, self.config.root).mkdir(exist_ok=True)

    def destination(self, folder, filename):
        folder = safe_path(folder, self.config.root)
        if folder.parent != self.config.root or folder.name not in {*self.config.categories, self.config.garbage.name}:
            raise ValueError('Not a configured category folder')
        folder.mkdir(exist_ok=True)
        candidate = safe_path(folder / Path(filename).name, self.config.root)
        if candidate.exists():
            candidate = candidate.with_name(f'{candidate.stem}_{uuid4().hex[:12]}{candidate.suffix}')
        return candidate

    def move(self, screenshot_id, destination, purpose):
        if self.config['dry_run']:
            raise ValueError('File mutation is disabled in dry-run')
        row = self.db.one('SELECT * FROM screenshots WHERE id=?', (screenshot_id,))
        source = safe_path(row['current_path'], self.config.root)
        destination = safe_path(destination, self.config.root)
        if source == destination:
            return source
        expected = sha256_file(source)
        if row['sha256_hash'] and expected != row['sha256_hash']:
            raise ValueError('File changed before move')
        journal = self.db.execute('INSERT INTO file_moves(screenshot_id,source,destination,expected_hash,purpose,created_at) VALUES(?,?,?,?,?,?)',
                                  (screenshot_id, str(source), str(destination), expected, purpose, stamp()))
        rename_without_overwrite(source, destination)
        if sha256_file(destination) != expected:
            raise ValueError('Move integrity mismatch; journal retained')
        self.finish(journal, destination, purpose)
        return destination

    def finish(self, journal, destination, purpose):
        with self.db.transaction() as connection:
            move = connection.execute('SELECT * FROM file_moves WHERE id=?', (journal,)).fetchone()
            connection.execute('UPDATE screenshots SET current_path=?,filepath=? WHERE id=?',
                               (str(destination), str(destination), move['screenshot_id']))
            if purpose == 'ORGANIZE':
                connection.execute('UPDATE screenshots SET organized_path=? WHERE id=?', (str(destination), move['screenshot_id']))
            connection.execute("UPDATE file_moves SET status='DONE' WHERE id=?", (journal,))

    def recover(self):
        if self.config['dry_run']:
            return
        for row in self.db.all("SELECT * FROM file_moves WHERE status='PREPARED'"):
            try:
                source = safe_path(row['source'], self.config.root)
                destination = safe_path(row['destination'], self.config.root)
                if not source.exists() and destination.is_file() and sha256_file(destination) == row['expected_hash']:
                    self.finish(row['id'], destination, row['purpose'])
                elif source.is_file() and not destination.exists() and sha256_file(source) == row['expected_hash']:
                    rename_without_overwrite(source, destination)
                    self.finish(row['id'], destination, row['purpose'])
                else:
                    self.db.log('MOVE_RECOVERY_BLOCKED', row['screenshot_id'], 'Conflicting or changed files; no file removed')
            except (OSError, ValueError):
                self.db.log('MOVE_RECOVERY_BLOCKED', row['screenshot_id'], 'Move could not be recovered safely')
