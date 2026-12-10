"""Thread-owned connections, WAL, atomic writes and additive legacy migration."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from core.time_utils import stamp


class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.migrate()

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute('PRAGMA foreign_keys=ON')
        connection.execute('PRAGMA busy_timeout=30000')
        return connection

    @contextmanager
    def transaction(self):
        connection = self.connect()
        try:
            connection.execute('BEGIN IMMEDIATE')
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def all(self, sql, args=()):
        connection = self.connect()
        try:
            return [dict(row) for row in connection.execute(sql, args).fetchall()]
        finally:
            connection.close()

    def one(self, sql, args=()):
        rows = self.all(sql, args)
        return rows[0] if rows else None

    def execute(self, sql, args=()):
        with self.transaction() as connection:
            return connection.execute(sql, args).lastrowid

    def log(self, event, screenshot_id=None, message=''):
        self.execute('INSERT INTO activity_logs(event_type,screenshot_id,message,timestamp) VALUES(?,?,?,?)',
                     (event, screenshot_id, message, stamp()))

    def migrate(self):
        connection = self.connect()
        try:
            version = connection.execute('PRAGMA user_version').fetchone()[0]
            if version > 1:
                raise RuntimeError('Database is newer than this application')
            exists = connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='screenshots'").fetchone()
            if exists and version == 0:
                backup_path = self.path.with_suffix('.pre-v1.db')
                if not backup_path.exists():
                    backup = sqlite3.connect(backup_path)
                    try:
                        connection.backup(backup)
                    finally:
                        backup.close()
            connection.execute('PRAGMA journal_mode=WAL')
            connection.execute('BEGIN IMMEDIATE')
            if exists:
                columns = {row['name'] for row in connection.execute('PRAGMA table_info(screenshots)')}
                additions = {
                    'original_path': 'TEXT', 'current_path': 'TEXT', 'classification_confidence': 'REAL DEFAULT 0',
                    'semantic_embedding': 'TEXT', 'sha256_hash': 'TEXT', 'perceptual_hash': 'TEXT',
                    'file_size': 'INTEGER DEFAULT 0', 'image_width': 'INTEGER DEFAULT 0',
                    'image_height': 'INTEGER DEFAULT 0', 'processed_at': 'TEXT',
                    'is_protected': 'INTEGER NOT NULL DEFAULT 0', 'organized_path': 'TEXT',
                    'mtime_ns': 'INTEGER', 'legacy_status': 'TEXT',
                }
                for name, definition in additions.items():
                    if name not in columns:
                        connection.execute(f'ALTER TABLE screenshots ADD COLUMN {name} {definition}')
                if version == 0:
                    connection.execute('UPDATE screenshots SET original_path=COALESCE(original_path,filepath), current_path=COALESCE(current_path,filepath), legacy_status=status')
                    connection.execute("UPDATE screenshots SET is_protected=1,status='PROTECTED' WHERE upper(status)='KEEP'")
                    connection.execute("UPDATE screenshots SET status='MISSING' WHERE upper(status) IN ('DELETE','DELETED')")
                    connection.execute("UPDATE screenshots SET status='NEW' WHERE status NOT IN ('PROTECTED','MISSING')")
            for statement in Path(__file__).with_name('schema.sql').read_text(encoding='utf-8').split(';'):
                if statement.strip():
                    connection.execute(statement)
            connection.execute('PRAGMA user_version=1')
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()
