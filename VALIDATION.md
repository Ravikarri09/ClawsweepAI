# Validation record

Validated on Windows with Python 3.11.16 on 2026-12-10. All image fixtures were
generated or created in temporary test directories. Personal screenshots were not
processed, moved or deleted. The original `data/screenshots.db` was byte-for-byte
compared with the repository's original version and is unchanged.

## Automated results

Command:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml=test-results.xml
```

**84 passed in 19.27 seconds.** The ignored `test-results.xml` contains the local
JUnit result. Tests include real SQLite transactions/migrations, actual image
hashing, Watchdog events, file stability, Windows sharing locks, single-instance
locks, and generated image moves. OCR, semantic inference, notifications and recycle
operations are replaced by test doubles in the fast suite; real integrations were
tested separately below.

Covered behaviors include category organization, exact and near duplicates, amount/
date/account/code/case/indentation differences, protected files, no-consent retention,
approval deadlines, reminder cadence, overdue restart extension, cancelled and kept
restores, changed/replaced/missing/locked files, bounded retries, safe paths,
collisions, canonical preservation, stale/malformed/injected protocol actions,
move/quarantine crash recovery, repeatable Open actions and stop/start semantics.

All PowerShell scripts passed the PowerShell parser. `git diff --check` passed.
The validated direct package versions are in `requirements-tested.txt`. The local
validation environment reused the existing Python environment's installed CPU/image
packages via `venv --system-site-packages`; the documented installer creates an
ordinary isolated environment. A fresh-machine install was not exercised.

## Real offline models

Downloaded EasyOCR English detector/recognizer and
`sentence-transformers/all-MiniLM-L6-v2` into ignored `models/` directories. Normal
execution used offline model loading, with no cloud inference or API keys.

```powershell
.\.venv\Scripts\python.exe scripts\validate_local_models.py
```

Passed on generated screenshots:

| Fixture | Result | Evidence score |
| --- | --- | --- |
| Python source/tutorial | Coding | 0.615 |
| University lecture/exam notes | Education | 0.660 |
| Payment receipt | Finance | 0.534 |
| Receipt with different amount | Finance, preserved separately | 0.551 |
| Image with no text | General | 0.000 |
| Byte-identical coding copy | Garbage, EXACT_SHA256 | 1.000 duplicate score |

The script verified actual organized paths and exactly one quarantine candidate.
These are synthetic examples, not a statistical accuracy study. pHash distance 5
and 60/30/10 scoring remain experimental defaults. Conservative OCR agreement is
an additional gate; changing sensitive content is preserved even with close hashes.

## Real native Windows notifications

Registered the current user's AUMID and URI protocol with pythonw. A harmless native
toast was submitted outside the sandbox (Windows denied delivery inside it).
The smoke test then observed **the Verify Action protocol activation persisted in
SQLite**, returning:

```text
PASS: real Windows notification button activation persisted in SQLite.
```

The UI automation helper did not expose a targetable notification window; no
automated click was claimed. The pass is based on the received real activation,
not simply a successful toast API call. The separate informational completion-toast
submission also passed after fixing the no-buttons dispatch path. Windows display
policies can still suppress future notices; submission is not proof every reminder
was viewed.

## Real hidden background and Recycle Bin workflow

```powershell
.\.venv\Scripts\python.exe scripts\validate_windows_background.py
```

Passed outside the sandbox using only six synthetic images in a temporary folder:

1. A real `pythonw.exe` subprocess started with no custom application window.
2. Real local OCR/MiniLM processing created categories and organized the fixtures.
3. The coding copy entered Garbage; two differing receipts remained in Finance.
4. A synthetic request approval entered the same durable action inbox used by toasts.
5. The daemon persisted approval, the 60-second deadline, and native reminder timestamps.
6. After the deadline, real Send2Trash recycled the approved duplicate.
7. Its source path disappeared and its canonical screenshot remained intact.
8. A durable stop request shut down the process, and the normal notification
   registration was restored.

The approval in this integration script is a synthetic test action, not a human
approval of personal files. Recycle Bin testing leaves one generated duplicate in
the user's Recycle Bin; it did not empty or otherwise modify existing Bin contents.
No permanent deletion was exercised outside test doubles.

## Real Task Scheduler registration

```powershell
.\scripts\validate_startup.ps1 -ConfigPath .\samples\windows-smoke\sample-config.yaml
```

Passed: a uniquely named temporary task was registered, inspected and removed.
Verified Interactive logon type, Limited privileges, the pythonw executable and
unlimited execution duration. The normal startup task was not replaced or enabled
by validation. An actual Windows reboot/logoff/logon cycle was not performed.

## Remaining validation limits

- No physical Windows restart, sleep/resume cycle, fresh Windows installation or
  second-user account was tested. Timestamp recovery was covered by automated tests.
- OneDrive discovery/lock handling is implemented; a live OneDrive sync interruption
  and every redirected-folder/provider configuration were not exercised.
- No representative personal screenshot corpus or all-category accuracy benchmark
  was used. Some valid near-duplicates will be retained by the conservative gates.
- Actual toast approval/cancel/open sequences across Windows reboot were not all
  manually clicked; the protocol activation mechanism was observed once, and state
  semantics were tested automatically.
- Crash recovery was exercised through injected failure boundaries, not power loss.
- Six hours was validated with UTC arithmetic; the real runtime test used 60 seconds.

## Delivery state

The production application is stopped. `config.yaml` retains **dry_run: true** and
the six-hour default. Models and dependencies are installed locally; normal
notification registration points at the production configuration. The existing
database has not yet been migrated in place: first live startup performs its backed-up
migration. Synthetic databases were used to validate migration behavior.

The legacy database, `.env` and Python bytecode were removed from Git tracking with
`git rm --cached`, preserving their local files. Those index removals are staged.
No commit, push or merge was made. Old commits still retain their original contents.

Run the sample workflow in README before changing production `dry_run` to false.
