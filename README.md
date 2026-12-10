# ClawSweep AI

ClawSweep AI is a local Windows 10/11 background screenshot organizer with OCR,
semantic classification, conservative duplicate detection, and explicitly approved
cleanup. It has no custom window, tray interface, dashboard or required web server.

Screenshots accumulate in a flat directory, making useful information hard to find.
ClawSweep moves them into content categories in File Explorer and quarantines
redundant or explicitly temporary images. Garbage is a quarantine, never consent
to deletion. **The shipped configuration is dry-run.**

## Features and architecture

- Automatic Windows Screenshots / OneDrive Pictures discovery; custom directories.
- PNG, JPG, JPEG, BMP and WEBP; initial scan plus Watchdog create/modify/rename events.
- One background inference worker, event deduplication, file stability checks,
  periodic rescan, local OCR/embedding cache and bounded deletion retries.
- Coding, Education, Documents, Finance, Shopping, Social Media, Conversations,
  Errors, Entertainment, Travel, Work and General folders, plus configurable categories.
- SHA-256, 64-bit pHash and semantic/text evidence; protected canonical copies.
- Journaled moves, SQLite migrations/backups, persisted consent and UTC deadlines.
- Native Windows toast buttons via a per-user registered URI protocol.
- Six hours **from approval**, hourly reminders and a final 15-minute reminder.
- Keep/Cancel restores and protects files. No response retains Garbage indefinitely.
- Recycle Bin by default; no permanent-delete fallback.
- Hidden pythonw execution and interactive-user Task Scheduler startup.

```mermaid
flowchart TD
    A[Windows Screenshots / OneDrive] --> B[Initial scan + Watchdog + rescan]
    B --> C[Deduplicated processing queue]
    C --> D[Stable file + Pillow validation + SHA-256 / pHash]
    D --> E[CPU EasyOCR + local MiniLM embeddings]
    E --> F[Semantic and keyword classifier]
    F --> G[Journaled move into category]
    G --> H[Conservative hybrid duplicate / explicit temporary rules]
    H --> I[Journaled Garbage quarantine]
    I --> J[Native actionable Windows notification]
    J --> K[Registered clawsweep-ai URI → SQLite action inbox]
    K --> L{User decision}
    L -->|Keep / Cancel| M[Restore + Protect]
    L -->|Approve| N[Persist UTC deadline + reminders]
    L -->|No response| I
    N --> O[Consent + hash + identity + path + canonical verification]
    O --> P[Recycle Bin]
    Q[(SQLite WAL metadata / cache / move journal)] --- C
    Q --- I
    Q --- N
```

Python 3.11, Watchdog, EasyOCR/PyTorch CPU, Pillow, ImageHash, NumPy,
Sentence Transformers, SQLite, Windows-Toasts/WinRT, Send2Trash, PyYAML and pytest.
No paid services, cloud inference, API keys, Docker or n8n are required.

## Windows installation

Use 64-bit Python 3.11. Run these commands in PowerShell from the repository:

```powershell
cd D:\clawsweep
Copy-Item .\config.yaml .\config.local.yaml
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\install.ps1
```

The installer creates `.venv`, installs CPU PyTorch and dependencies, downloads
models, registers notifications, and registers login startup for the current user.
It does not start processing. Normal installation does not need administrator access.
If Task Scheduler is restricted by an organization policy, use `-SkipStartup` and
start manually; do not run the app under SYSTEM, which cannot show user toasts.

If Python is installed without the `py` launcher:

```powershell
.\scripts\install.ps1 -PythonExecutable 'D:\conda\envs\clawsweep\python.exe'
```

Manual environment setup:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe main.py --download-models
.\.venv\Scripts\python.exe main.py --register-windows
```

An internet connection is needed for initial packages/model downloads. EasyOCR
weights are stored in `models/easyocr`; MiniLM weights in `models/semantic`.
Normal inference disables downloads, uses local model files and disables Hugging
Face telemetry. Models are initialized once per worker, not once per file.
If missing models prevent startup processing, download them first; originals remain.
Normal runtime never uploads images or OCR to a remote service.

## Configuration

`config.local.yaml` takes precedence when present; `--config C:\path\config.yaml`
selects an explicit file. Paths are resolved relative to the configuration file.
Stop the service before changing configuration, then restart it. Re-register startup
and the notification protocol when changing the config file location or interpreter.

```yaml
screenshot_directory: 'C:\Users\YOUR_NAME\OneDrive\Pictures\Screenshots'
dry_run: true
```

Leave `screenshot_directory: null` to discover the Windows Screenshots known folder,
redirected Pictures registry setting, or available OneDrive Pictures directories.
The Garbage setting is a single folder name inside the managed directory, never an
external path. Data/model directories must be kept separate from screenshots.

| Setting | Default / purpose |
| --- | --- |
| `dry_run` | `true`: database-only classification and candidate logging; no image moves/deletes |
| `data_directory`, `model_directory` | `data`, `models`; private local state and downloaded weights |
| `categories` | Description, keywords and optional `confidence_threshold` for each category |
| `ocr_languages` | `[en]`; download matching models after changing languages |
| `semantic_model` | `sentence-transformers/all-MiniLM-L6-v2` |
| `classification_threshold` | `0.42`; lower confidence maps to General |
| `phash_distance` | `5` bits out of 64; experimental, not sufficient alone |
| `semantic_threshold`, `text_threshold`, `combined_threshold` | `0.96`, `0.98`, `0.94` |
| `duplicate_weights` | Visual `0.60`, semantic `0.30`, normalized text `0.10` |
| `dimension_ratio` | `0.95`; both dimensions must be sufficiently close |
| `temporary_rules` | `[]`; no automatic age-based cleanup |
| `grace_seconds` | `21600` (six hours from explicit approval) |
| `reminder_interval_seconds`, `final_reminder_seconds` | `3600`, `900` |
| `restart_grace_seconds` | `3600` extra time for overdue requests at restart |
| `max_deletion_retries`, `deletion_retry_seconds` | `3`, `60` |
| `poll_seconds`, `rescan_seconds` | `5`, `60` |
| `file_ready_timeout`, `stability_seconds` | `60`, `1`; two stable samples plus image verification |
| `recycle_bin`, `allow_permanent_deletion` | `true`, `false` |
| `logging_level` | `INFO` |

To enable actual organization and approved cleanup, change **only after reviewing
the sample workflow**:

```yaml
dry_run: false
```

Dry-run uses `data/dry-run.db`. Live mode uses the original `data/screenshots.db`,
so previews cannot make the app believe unmoved files have already been organized.
Category folders are created once when live mode starts. Filenames and original
file metadata are preserved by same-volume rename; collisions receive a random
suffix and never overwrite an existing file. Subfolder junctions and symbolic links
are rejected. Arbitrary nested directories are not recursively imported.

Custom category example:

```yaml
  Recipes:
    description: 'Cooking recipes, ingredients, preparation instructions and meals.'
    keywords: [recipe, ingredients, cooking]
    confidence_threshold: 0.45
```

Add it under `categories`, retaining General. Names must be valid unique Windows
folder names. Explicit temporary cleanup example (disabled by default):

```yaml
temporary_rules:
  - category: General
    filename_glob: 'temp_*'
    retention_days: 7
```

Only matching names in the designated category become candidates at that age.
Age alone is never a default cleanup reason. Temporary candidates still require
approval and the same grace period. Protected files are excluded.
Permanent deletion requires **both** `recycle_bin: false` and
`allow_permanent_deletion: true`; it remains subject to every consent/integrity guard.

## Start, stop, status and automatic startup

```powershell
.\scripts\start.ps1
.\scripts\status.ps1
.\scripts\stop.ps1
.\scripts\register_startup.ps1
.\scripts\remove_startup.ps1
.\scripts\uninstall.ps1
```

Each accepts `-ConfigPath`. `start.ps1` starts pythonw hidden. The task runs at user
login, restarts on failure up to three times and has no execution time limit.
Graceful shutdown lets in-flight inference/moves finish. A file lock prevents two
instances using the same data directory. Do not configure overlapping managed roots
with different data directories. Uninstall removes startup and URI/AUMID registration;
it retains screenshots, Garbage, database, models and source files.

For diagnostics in an existing terminal:

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe main.py --status
.\.venv\Scripts\python.exe main.py --stop
```

## Classification and hybrid duplicates

EasyOCR extracts visible text; normalization and CPU MiniLM embeddings compare it
with category descriptions. Classification blends 70% semantic cosine evidence with
30% keyword evidence. Confidence is an evidence score, not a calibrated probability.
Low-confidence or text-poor screenshots go to General. OCR failure never means garbage.
The original text and embeddings are cached by SHA-256, language and semantic model.

Exact duplicates require identical SHA-256. Visual candidates require pHash Hamming
distance at most five and similar dimensions. Near-duplicates additionally require
substantial OCR, high semantic and text agreement, and the weighted combined score.
For safety, OCR content including case, punctuation and code indentation must agree;
numbers, dates, IDs, identifiers and account details must agree. Semantic similarity
alone and pHash alone cannot quarantine a non-identical file.

Protected screenshots take priority as canonical; otherwise larger pixel area,
more OCR content, file size and earlier ID rank copies. A canonical supporting an
active cleanup cannot itself be quarantined. Every quarantined copy has a database
record, reason, scores and canonical reference. Synthetic pHash/semantic tests cover
brightness variants and important changes. The thresholds have **not** been validated
against a representative personal screenshot corpus; tune cautiously. Conservative
content agreement intentionally leaves some real near-duplicates organized.

## Garbage, notifications and six-hour lifecycle

1. A cleanup intent and restore location are persisted before the move to Garbage.
2. A request-specific native toast offers **Approve Deletion**, **Keep Files**, and
   **Open Garbage Folder**. Each candidate currently has its own independent request.
3. Approval snapshots SHA-256, size, mtime and file identity, records UTC approval,
   and starts the full six-hour deadline. Dismissal and timeout never approve.
4. Scheduling notice appears immediately; reminders follow at hours 1–5 and 15
   minutes before deletion. Each contains count, remaining time, estimated size,
   **Cancel Deletion** and **Open Garbage Folder**.
5. Keep/Cancel first revokes consent and protects files, then restores them to the
   original category, choosing a fresh filename on collision. Locked restores retry.
6. After the deadline, independent deletion guards recheck request and screenshot
   states, consent, cancellation, protection, resolved Garbage path, file identity,
   hash, mtime, size and the unchanged canonical copy. Windows handles deny concurrent
   writes; canonical handles also deny deletion during the operation.
7. Send2Trash moves eligible files to Recycle Bin. Failure leaves them in place and
   retries within limits. No permanent-delete fallback exists. Missing files are
   never counted as successfully recycled/deleted. Recycle Bin transfers are reported
   separately from permanent deletion; they do not guarantee reclaimed disk space.

Buttons are protocol actions, not in-memory callbacks. Installation registers
`clawsweep-ai://action` under HKCU with the environment's pythonw and exact config
path. A request ID plus random capability token goes through strict URI validation
into SQLite. The daemon applies the decision. Approval rotates the token, rejecting
stale notifications; a persisted cancel wins over a due deletion. No HTTP listener
is used for consent. If the daemon is stopped, the action remains queued until restart.
Anyone already able to read your private database can impersonate local decisions;
use the normal Windows user profile/drive protections for it.

SQLite timestamps survive app/Windows restarts. Missed reminder slots are coalesced,
not replayed in a burst. Overdue requests on restart get a fresh notice and additional
`restart_grace_seconds`; lack of successful scheduling notice extends retention.
Windows cannot keep a toast popup continuously visible for six hours; reminders and
Notification Center are used. Focus Assist / Windows policy can suppress display;
successful submission cannot prove a user saw a toast. Failure to submit the initial
request never counts as approval.

Terminal fallback for retained requests:

```powershell
.\.venv\Scripts\python.exe main.py --list-requests
.\.venv\Scripts\python.exe main.py --decision keep --request REQUEST_ID
.\.venv\Scripts\python.exe main.py --decision approve --request REQUEST_ID
.\.venv\Scripts\python.exe main.py --decision cancel --request REQUEST_ID
```

These commands queue real user decisions and require the daemon to apply them.

## Safe sample workflow

Generate artificial screenshots and an isolated configuration (choose a new empty
directory each time). The sample's 60-second grace period never applies to production.

```powershell
.\.venv\Scripts\python.exe scripts\create_samples.py --directory D:\clawsweep\samples\trial1 --live
.\scripts\start.ps1 -ConfigPath D:\clawsweep\samples\trial1\sample-config.yaml
.\scripts\status.ps1 -ConfigPath D:\clawsweep\samples\trial1\sample-config.yaml
```

Open `samples/trial1/Screenshots` in Explorer. Coding, Education, Finance and General
should fill; one coding copy should enter Garbage. Both different-amount finance
screenshots must remain. Approve the coding duplicate in its toast: reminders appear
at 15-second intervals and at 10 seconds remaining; after 60 seconds it is recycled.
In a new trial, choose Keep or Cancel and verify restore/protection. In another trial,
ignore the initial approval and verify Garbage persists beyond 60 seconds. Copy a
new synthetic image into the root to exercise live watching. Stop and restart during
approval to check persistence; overdue restart gets 30 extra seconds in sample mode.

```powershell
.\scripts\stop.ps1 -ConfigPath D:\clawsweep\samples\trial1\sample-config.yaml
# Rebind protocol to your normal configuration after testing:
.\.venv\Scripts\python.exe main.py --register-windows
```

Only one configuration can own the per-user protocol registration at a time. Do not
run a sample and production instance simultaneously. `create_samples.py` refuses
nonempty sample directories. Generated images and databases are Git-ignored.

## Tests and Windows validation

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\validate_local_models.py
.\scripts\windows_smoke.ps1
.\.venv\Scripts\python.exe scripts\validate_windows_background.py
.\scripts\validate_startup.ps1
```

Pytest uses temporary directories and deterministic OCR/semantic doubles, real
Pillow/pHash, real SQLite, a real Watchdog integration, and mocked recycle/toast
backends. It covers classification, exact/near duplicates, important differences,
canonical/protected copies, consent, countdown/reminders, restart extensions,
changes/locks/missing paths, cancellation, collisions, event loops, malformed/stale
actions and crashes between filesystem and DB operations.

`validate_local_models.py` uses the downloaded real OCR/MiniLM models **offline** on
temporary synthetic screenshots and verifies actual classification/organization.
`windows_smoke.ps1` registers the normal configuration, sends a native harmless toast
and waits 60 seconds for you to press **Verify Action**. It succeeds only when the
registered protocol writes the action into SQLite. No files are deleted. Re-run this
after moving the repository or replacing the virtual environment.

Validation results and environment-specific limits are in [VALIDATION.md](VALIDATION.md).
Native button activation, hidden background execution, real Recycle Bin cleanup and
Task Scheduler registration passed separately on this machine. Re-run those smoke
tests in the target user's session after installation changes; unit mocks alone
cannot prove native integrations. The background validation creates only synthetic
temporary images, uses a 60-second deadline, and restores normal URI registration.

## Data, migration, privacy and recovery

The existing `data/screenshots.db` remains the live database. Version 1 migration
backs it up to `screenshots.pre-v1.db`, adds columns/tables transactionally, preserves
legacy IDs/OCR/paths/history and records old status. KEEP becomes protected; historical
DELETE becomes MISSING; other rows are safely reprocessed. No old status is consent.
Do not delete database state while there are files in Garbage: it contains restore
locations and decisions. Back up the database and screenshots together while stopped.

The screenshot state machine is NEW → PROCESSING → ORGANIZED → GARBAGE →
PENDING_APPROVAL → APPROVED → RECYCLED/DELETED, with PROTECTED, RESTORED,
CANCELLED, FAILED and MISSING recovery states. Queue states retain restoration and
cancellation history. Move journals reconcile interrupted renames before scanning.
Ambiguous conflicts are logged and preserved; no file is guessed safe to remove.
Unrecognized files in Garbage are never automatically deleted. Renamed protected
files can be matched by an unambiguous prior SHA-256 record. Unsupported external
manual moves and ambiguous renames may require manual recovery.

Ordinary logs and notifications contain counts, category names and generic errors,
not OCR text or screenshots. SQLite intentionally contains OCR/embeddings and private
paths. It is local, not encrypted by the app; protect it with your Windows account
and disk encryption. `.gitignore` excludes state, images, caches, logs and credentials.
The original repository tracked a database, `.env` and bytecode. These have been
removed from the Git index with `git rm --cached`; all on-disk files were preserved.
Those index removals are staged, and no commit was created. Review historical
repository exposure before sharing it; past commits may still contain the old data.

## Troubleshooting and known limits

| Symptom | Action |
| --- | --- |
| Files do not move | Default is dry-run. Set `dry_run: false`, restart, check `--status` and `data/logs/clawsweep.log`. |
| General for everything | Verify models/languages; run real-model validation. Low text and low confidence intentionally use General. |
| No notifications | Run `--register-windows` from the same environment/config; enable ClawSweep notifications in Windows, check Focus Assist and run the smoke test in the logged-in session. |
| Button does nothing | Re-register after moving Python/repo; verify daemon is running and config matches. Actions persist while stopped. |
| Permission / cloud lock | Wait for OneDrive download or release the file; rescan/retries preserve it. |
| Failed cleanup | Hash/identity/canonical checks or retry limits blocked it. Use Keep; don't edit SQLite to force approval. |
| Restore pending | Release the file lock and keep the service running; protection is already enabled. |
| Overdue but retained | Restart grace or failed scheduling notice extended retention. |
| Dependency/model download fails | Check connectivity/proxy; rerun provisioning. CPU PyTorch wheels must match Python. |
| Stale status JSON | `--status` checks the OS lock; heartbeat is diagnostic. A stale PID is not used to kill a process. |

One inference worker bounds model memory; large initial collections may take time.
Near-duplicate comparisons are currently linear in organized screenshot count.
OCR/model caches and activity history currently have no automatic pruning. There is
no screenshot-content visual classifier beyond OCR/semantic evidence; text-poor
images stay General unless byte-identical. The current notification unit is one
candidate per request, which can create many initial toasts for a large backlog.
Cloud providers, antivirus and disk errors can still block operations. Recycle Bin
support depends on the volume/provider. Crash after a recycle operation but before
SQLite commit is conservatively recorded as MISSING on restart, never falsely
reported as successful cleanup. Avoid external processes changing the managed
directory concurrently with cleanup. No software can guarantee recovery after disk
failure; maintain backups of valuable screenshots.

## Optional integration and repository changes

The old FastAPI/n8n entry point remains optional and no longer exposes OCR or direct
deletion. Install and bind it to loopback only:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-optional.txt
.\.venv\Scripts\python.exe -m uvicorn api_server:app --host 127.0.0.1 --port 8000
```

`POST /process` queues a scan; `GET /health` describes the adapter. Existing workflows
must migrate away from legacy `/reviews/delete` and filename-based decisions. No
Docker/n8n project files were present to preserve. Neither integration is started by
the normal launcher. The original GUI and PyQt6 dependency were removed, along with
schedule, plyer, python-dotenv and unnecessary direct OpenCV dependencies. EasyOCR
supplies its own required vision dependencies. FastAPI/uvicorn moved to optional.
ImageHash (previously imported but undeclared), Sentence Transformers, NumPy,
PyYAML, Send2Trash, Windows-Toasts and pytest are now declared.

Reused/refactored modules: `services/screenshot_service.py`, `database/database.py`,
`watcher/screenshot_watcher.py`, `scanner/scanner.py`, `ocr/extractor.py`,
`ocr/categorizer.py`, `utils/file_utils.py`, `utils/hash_utils.py`, compatibility
entry points and optional API. Added modules live in `core`, `processing`,
`detection`, `organization`, `notifications`, `cleanup`, `scripts` and `tests`.

Implementation references: [Microsoft toast protocol actions](https://learn.microsoft.com/en-us/uwp/schemas/tiles/toastschema/element-action),
[Windows-Toasts protocol activation](https://windows-toasts.readthedocs.io/en/stable/activation.html),
[custom AUMID registration](https://windows-toasts.readthedocs.io/en/latest/custom_aumid.html),
[EasyOCR reader options](https://www.jaided.ai/easyocr/documentation/), and
[SentenceTransformer local model loading](https://www.sbert.net/docs/package_reference/sentence_transformer/model.html).
