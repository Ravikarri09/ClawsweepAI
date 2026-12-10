"""Headless CLI and pythonw entry point. No web server or GUI starts here."""
import argparse
import json
import os
import sys
from pathlib import Path
from core.config import BASE_DIR, Config


def parser():
    result = argparse.ArgumentParser(description='ClawSweep AI background screenshot organizer')
    default = BASE_DIR / 'config.local.yaml'
    result.add_argument('--config', default=os.environ.get('CLAWSWEEP_CONFIG', str(default if default.exists() else BASE_DIR / 'config.yaml')))
    group = result.add_mutually_exclusive_group()
    group.add_argument('--activate', metavar='URI')
    group.add_argument('--download-models', action='store_true')
    group.add_argument('--status', action='store_true')
    group.add_argument('--stop', action='store_true')
    group.add_argument('--list-requests', action='store_true')
    group.add_argument('--decision', choices=['approve', 'keep', 'cancel', 'open'])
    group.add_argument('--register-windows', action='store_true')
    group.add_argument('--unregister-windows', action='store_true')
    group.add_argument('--smoke-toast', action='store_true')
    result.add_argument('--request')
    return result


def register_windows(config, remove=False):
    if os.name != 'nt':
        raise RuntimeError('Windows registration requires Windows')
    import winreg
    from notifications.windows_toast import AUMID
    from windows_toasts.register_hkey_aumid import register_hkey, unregister_hkey
    protocol = r'Software\Classes\clawsweep-ai'
    if remove:
        for suffix in (r'\shell\open\command', r'\shell\open', r'\shell', ''):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, protocol + suffix)
            except FileNotFoundError:
                pass
        unregister_hkey(AUMID)
        return
    pythonw = Path(sys.executable).with_name('pythonw.exe')
    if not pythonw.exists():
        raise RuntimeError('pythonw.exe is required for silent activation')
    command = f'"{pythonw}" "{BASE_DIR / "main.py"}" --config "{config.path}" --activate "%1"'
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, protocol) as key:
        winreg.SetValueEx(key, '', 0, winreg.REG_SZ, 'URL:ClawSweep AI notification action')
        winreg.SetValueEx(key, 'URL Protocol', 0, winreg.REG_SZ, '')
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, protocol + r'\shell\open\command') as key:
        winreg.SetValueEx(key, '', 0, winreg.REG_SZ, command)
    register_hkey(AUMID, 'ClawSweep AI')


def main(argv=None):
    raw_arguments = list(sys.argv[1:] if argv is None else argv)
    if '--activate' in raw_arguments:
        # Windows protocol parameters are untrusted. Reject quote/argument injection
        # before configuration is read or any state directory/database is opened.
        valid_shape = ((len(raw_arguments) == 2 and raw_arguments[0] == '--activate') or
                       (len(raw_arguments) == 4 and raw_arguments[0] == '--config' and raw_arguments[2] == '--activate'))
        if not valid_shape:
            return 2
        from notifications.activation_handler import parse_activation
        try:
            parse_activation(raw_arguments[-1])
        except ValueError:
            return 2
    args = parser().parse_args(raw_arguments)
    config = Config(args.config)
    if args.download_models:
        from ocr.extractor import OCRExtractor
        from processing.semantic_engine import SemanticEngine
        OCRExtractor(config, download=True)
        SemanticEngine(config, download=True)
        print('OCR and semantic models are cached. Normal operation is offline.')
        return 0
    if args.register_windows or args.unregister_windows:
        register_windows(config, args.unregister_windows)
        return 0
    if args.status:
        from core.instance import SingleInstance
        lock = SingleInstance(config.data_dir)
        running = not lock.acquire()
        lock.release()
        path = config.data_dir / 'status.json'
        print(json.dumps(dict(running=running, details=json.loads(path.read_text(encoding='utf-8')) if path.exists() else None), indent=2))
        return 0
    from core.app import database_for
    database = database_for(config)
    if args.activate:
        from notifications.activation_handler import enqueue
        try:
            return 0 if enqueue(database, args.activate) else 2
        except ValueError:
            return 2
    if args.stop:
        from core.instance import SingleInstance
        from core.time_utils import stamp
        probe = SingleInstance(config.data_dir)
        if probe.acquire():
            probe.release()
            print('ClawSweep is already stopped.')
            return 0
        database.execute("INSERT INTO action_inbox(action,created_at) VALUES('stop',?)", (stamp(),))
        return 0
    if args.list_requests:
        rows = database.all('''SELECT r.id,r.status,r.created_at,r.approved_at,r.delete_after,
            COUNT(q.id) AS count FROM cleanup_requests r LEFT JOIN cleanup_queue q ON q.request_id=r.id
            GROUP BY r.id ORDER BY r.created_at DESC''')
        print(json.dumps(rows, indent=2))
        return 0
    if args.decision:
        from notifications.activation_handler import enqueue, action_uri
        request = database.one('SELECT * FROM cleanup_requests WHERE id=?', (args.request,))
        if not request:
            raise ValueError('Specify an existing --request ID from --list-requests')
        success = enqueue(database, action_uri(request['id'], args.decision, request['token']))
        print('Decision queued; background service must be running.' if success else 'Decision rejected or already queued.')
        return 0 if success else 2
    if args.smoke_toast:
        import secrets
        import time
        from uuid import uuid4
        from core.time_utils import stamp
        from notifications.windows_toast import WindowsToast
        request = dict(id=uuid4().hex, token=secrets.token_urlsafe(32))
        database.execute("INSERT INTO cleanup_requests(id,token,status,created_at) VALUES(?,?,'SMOKE',?)", (request['id'], request['token'], stamp()))
        sent = WindowsToast().send('ClawSweep AI — Windows Smoke Test',
            'Select Verify Action. This checks native protocol activation; no screenshots are touched.', request, [('Verify Action', 'smoke')])
        if not sent:
            print('FAIL: Windows toast submission failed.')
            return 1
        print('Toast submitted. Click Verify Action within 60 seconds; no cleanup is involved.', flush=True)
        for _ in range(60):
            row = database.one("SELECT id FROM action_inbox WHERE request_id=? AND action='smoke'", (request['id'],))
            if row:
                print('PASS: real Windows notification button activation persisted in SQLite.')
                database.execute("UPDATE cleanup_requests SET status='COMPLETED' WHERE id=?", (request['id'],))
                return 0
            time.sleep(1)
        print('UNVERIFIED: no Windows button activation was received; submission alone does not prove delivery.')
        return 1
    from core.app import Application
    return Application(config).run()


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        # No image text or exception payload is written to ordinary logs.
        if sys.stderr:
            print(f'ClawSweep could not start ({type(error).__name__}). Check configuration, dependencies and model downloads.', file=sys.stderr)
        raise SystemExit(1)
