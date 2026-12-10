CREATE TABLE IF NOT EXISTS screenshots (
 id INTEGER PRIMARY KEY AUTOINCREMENT, filename TEXT NOT NULL,
 filepath TEXT NOT NULL, original_path TEXT, current_path TEXT,
 category TEXT DEFAULT 'General', classification_confidence REAL DEFAULT 0,
 ocr_text TEXT, semantic_embedding TEXT, sha256_hash TEXT, perceptual_hash TEXT,
 file_size INTEGER DEFAULT 0, image_width INTEGER DEFAULT 0, image_height INTEGER DEFAULT 0,
 created_at TEXT NOT NULL, processed_at TEXT, status TEXT DEFAULT 'NEW',
 is_protected INTEGER NOT NULL DEFAULT 0, organized_path TEXT, mtime_ns INTEGER, legacy_status TEXT
);
CREATE TABLE IF NOT EXISTS duplicate_groups (
 id INTEGER PRIMARY KEY, canonical_screenshot_id INTEGER NOT NULL REFERENCES screenshots(id),
 duplicate_screenshot_id INTEGER NOT NULL REFERENCES screenshots(id),
 visual_similarity REAL, semantic_similarity REAL, text_similarity REAL, combined_similarity REAL,
 detection_reason TEXT NOT NULL, detected_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cleanup_requests (
 id TEXT PRIMARY KEY, token TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'PENDING_APPROVAL',
 created_at TEXT NOT NULL, approved_at TEXT, delete_after TEXT,
 last_notified_at TEXT, next_notification_at TEXT, cancelled_at TEXT,
 restart_extended_at TEXT, notification_failures INTEGER NOT NULL DEFAULT 0, completion_notified_at TEXT
);
CREATE TABLE IF NOT EXISTS cleanup_queue (
 id INTEGER PRIMARY KEY, screenshot_id INTEGER NOT NULL REFERENCES screenshots(id),
 request_id TEXT NOT NULL REFERENCES cleanup_requests(id),
 original_category TEXT NOT NULL, restore_path TEXT NOT NULL, garbage_path TEXT NOT NULL,
 cleanup_reason TEXT NOT NULL, canonical_screenshot_id INTEGER REFERENCES screenshots(id),
 visual_similarity REAL, semantic_similarity REAL, text_similarity REAL, combined_similarity REAL,
 approval_status TEXT NOT NULL DEFAULT 'PENDING_APPROVAL', approved_file_hash TEXT,
 approved_size INTEGER, approved_mtime_ns INTEGER, approved_identity TEXT,
 moved_to_garbage_at TEXT NOT NULL, approved_at TEXT, delete_after TEXT,
 last_notified_at TEXT, next_notification_at TEXT, cancelled_at TEXT, deleted_at TEXT,
 retry_count INTEGER NOT NULL DEFAULT 0, retry_after TEXT, error_message TEXT
);
CREATE TABLE IF NOT EXISTS activity_logs (
 id INTEGER PRIMARY KEY, event_type TEXT NOT NULL, screenshot_id INTEGER,
 message TEXT NOT NULL, timestamp TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS file_moves (
 id INTEGER PRIMARY KEY, screenshot_id INTEGER NOT NULL REFERENCES screenshots(id),
 source TEXT NOT NULL, destination TEXT NOT NULL, expected_hash TEXT NOT NULL,
 purpose TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'PREPARED', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS action_inbox (
 id INTEGER PRIMARY KEY, request_id TEXT, action TEXT NOT NULL, token TEXT,
 created_at TEXT NOT NULL, handled_at TEXT, result TEXT, UNIQUE(request_id, action, token)
);
CREATE TABLE IF NOT EXISTS model_cache (
 sha256_hash TEXT NOT NULL, model_key TEXT NOT NULL, ocr_text TEXT NOT NULL,
 embedding TEXT, PRIMARY KEY(sha256_hash, model_key)
);
CREATE INDEX IF NOT EXISTS ix_screenshots_sha ON screenshots(sha256_hash);
CREATE INDEX IF NOT EXISTS ix_screenshots_path ON screenshots(current_path);
CREATE INDEX IF NOT EXISTS ix_screenshots_phash ON screenshots(perceptual_hash);
CREATE INDEX IF NOT EXISTS ix_screenshots_status ON screenshots(status);
CREATE INDEX IF NOT EXISTS ix_cleanup_due ON cleanup_queue(approval_status, delete_after);
CREATE INDEX IF NOT EXISTS ix_cleanup_request ON cleanup_queue(request_id);
CREATE INDEX IF NOT EXISTS ix_request_due ON cleanup_requests(status, next_notification_at);
