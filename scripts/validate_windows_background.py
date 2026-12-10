"""Real Windows pythonw/toast/recycle workflow on disposable generated images."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import yaml
from core.config import BASE_DIR, Config
from core.time_utils import stamp
from database.database import Database
from main import register_windows
from notifications.activation_handler import action_uri, enqueue
from scripts.create_samples import create_samples


def wait_for(check, timeout, label):
    deadline = time.monotonic() + timeout
    next_report = time.monotonic() + 20
    while time.monotonic() < deadline:
        value = check()
        if value:
            return value
        if time.monotonic() >= next_report:
            print(f'Waiting: {label}', flush=True)
            next_report = time.monotonic() + 20
        time.sleep(1)
    raise TimeoutError(label)


def main():
    if os.name != 'nt':
        raise RuntimeError('This smoke test requires a real Windows user session')
    process = None
    with tempfile.TemporaryDirectory(prefix='clawsweep-background-smoke-') as temporary:
        directory = Path(temporary)
        root = directory / 'Screenshots'
        create_samples(root)
        values = yaml.safe_load((BASE_DIR / 'config.yaml').read_text(encoding='utf-8'))
        values.update(screenshot_directory=str(root), data_directory=str(directory / 'state'),
                      model_directory=str(BASE_DIR / 'models'), dry_run=False, grace_seconds=60,
                      reminder_interval_seconds=15, final_reminder_seconds=10, poll_seconds=1,
                      rescan_seconds=10, restart_grace_seconds=30)
        config_path = directory / 'config.yaml'
        config_path.write_text(yaml.safe_dump(values), encoding='utf-8')
        config = Config(config_path)
        database = Database(config.database_path)
        try:
            register_windows(config)
            process = subprocess.Popen([str(Path(sys.executable).with_name('pythonw.exe')),
                                        str(BASE_DIR / 'main.py'), '--config', str(config_path)],
                                       cwd=BASE_DIR, creationflags=subprocess.CREATE_NO_WINDOW)
            def processed():
                if process.poll() is not None:
                    raise RuntimeError(f'Background process exited with code {process.returncode}')
                return database.one("SELECT COUNT(*) AS n FROM screenshots WHERE status IN ('ORGANIZED','PENDING_APPROVAL')")['n'] == 6
            wait_for(processed, 240, 'real model processing in pythonw')
            assert (root / 'Coding').is_dir()
            assert len(list((root / 'Finance').glob('*.png'))) == 2
            assert len(list((root / 'General').glob('*.png'))) == 1
            request = database.one("SELECT * FROM cleanup_requests WHERE status='PENDING_APPROVAL'")
            queue = database.one('SELECT * FROM cleanup_queue WHERE request_id=?', (request['id'],))
            assert Path(queue['garbage_path']).exists()
            print('PASS: hidden pythonw, real OCR/semantic category organization and duplicate quarantine.', flush=True)
            assert enqueue(database, action_uri(request['id'], 'approve', request['token']))
            wait_for(lambda: database.one('SELECT * FROM cleanup_requests WHERE id=?', (request['id'],))['status'] == 'APPROVED', 15, 'approval')
            print('PASS: request-scoped approval starts a 60-second persisted countdown.', flush=True)
            completed = wait_for(lambda: database.one('SELECT * FROM cleanup_queue WHERE id=?', (queue['id'],))
                                if database.one('SELECT * FROM cleanup_queue WHERE id=?', (queue['id'],))['approval_status'] in {'RECYCLED','DELETED','FAILED'} else None,
                                100, 'real reminders and Recycle Bin operation')
            assert completed['approval_status'] == 'RECYCLED', completed['error_message']
            assert not Path(queue['garbage_path']).exists()
            canonical = database.one('SELECT * FROM screenshots WHERE id=?', (queue['canonical_screenshot_id'],))
            assert Path(canonical['current_path']).exists()
            assert database.one('SELECT * FROM cleanup_requests WHERE id=?', (request['id'],))['last_notified_at']
            print('PASS: native reminders submitted; approved copy recycled after deadline; canonical preserved.', flush=True)
        finally:
            if process is not None and process.poll() is None:
                database.execute("INSERT INTO action_inbox(action,created_at) VALUES('stop',?)", (stamp(),))
                process.wait(timeout=90)
            register_windows(Config())
            print('Stopped synthetic background service; restored normal notification registration.', flush=True)


if __name__ == '__main__':
    main()
