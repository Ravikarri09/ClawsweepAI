Schema version 1 is applied by `Database.migrate` in one SQLite transaction.
The original database is backed up to `screenshots.pre-v1.db` before migration.
Legacy IDs, OCR, categories, paths and notification history remain. Old status is
copied to `legacy_status`; KEEP becomes protected, DELETE becomes MISSING, other
records await reconciliation. No legacy status grants deletion approval.
Columns and tables are additive; perceptual hashes are not unique.
