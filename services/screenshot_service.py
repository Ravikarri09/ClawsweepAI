"""The original service boundary, now composing local processing and safe organization."""
import fnmatch
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageOps
from core.config import EXTENSIONS
from core.state_manager import transition
from core.time_utils import utcnow, stamp, parse
from detection.hybrid_detector import HybridDetector, quality
from ocr.categorizer import ScreenshotCategorizer, normalize
from organization.folder_manager import FolderManager
from organization.garbage_manager import GarbageManager
from utils.file_utils import safe_path
from utils.hash_utils import sha256_file, calculate_perceptual_hash


class ScreenshotService:
    def __init__(self, config, database, ocr=None, semantic=None):
        self.config, self.db = config, database
        self.ocr, self.semantic = ocr, semantic
        self.classifier = None
        self.folders = FolderManager(config, database)
        self.garbage = GarbageManager(config, database, self.folders)
        self.detector = HybridDetector(config)
        self.logger = logging.getLogger('clawsweep.processing')

    def initialize_models(self):
        if self.classifier is None:
            if self.ocr is None:
                from ocr.extractor import OCRExtractor
                self.ocr = OCRExtractor(self.config)
            if self.semantic is None:
                from processing.semantic_engine import SemanticEngine
                self.semantic = SemanticEngine(self.config)
            self.classifier = ScreenshotCategorizer(self.config, self.semantic)

    def process_file(self, filepath):
        path = safe_path(filepath, self.config.root)
        if path.suffix.lower() not in EXTENSIONS or path.parent not in {self.config.root, *(self.config.root / name for name in self.config.categories)}:
            return None
        digest = sha256_file(path)
        record = self.db.one('SELECT * FROM screenshots WHERE current_path=? ORDER BY id DESC LIMIT 1', (str(path),))
        if not record:
            # Preserve protection when a user renames a known protected screenshot.
            missing = self.db.all("SELECT * FROM screenshots WHERE sha256_hash=? AND status='MISSING' AND is_protected=1", (digest,))
            if len(missing) == 1:
                record = missing[0]
                self.db.execute('UPDATE screenshots SET current_path=?,filepath=? WHERE id=?', (str(path), str(path), record['id']))
        if record and record['status'] in {'GARBAGE','PENDING_APPROVAL','APPROVED','RECYCLED','DELETED'}:
            return record['id']
        if record and record['sha256_hash'] == digest and record['status'] in {'ORGANIZED','PROTECTED'} and record['processed_at']:
            return record['id']
        # No filesystem mutation occurs until both image validation and models are ready.
        with Image.open(path) as image:
            image.load()
            width, height = ImageOps.exif_transpose(image).size
        self.initialize_models()
        stat = path.stat()
        if record:
            screenshot_id = record['id']
        else:
            screenshot_id = self.db.execute('''INSERT INTO screenshots(filename,filepath,original_path,current_path,created_at,status)
                VALUES(?,?,?,?,?,'NEW')''', (path.name, str(path), str(path), str(path), stamp(datetime.fromtimestamp(stat.st_ctime, timezone.utc))))
            record = self.db.one('SELECT * FROM screenshots WHERE id=?', (screenshot_id,))
        try:
            with self.db.transaction() as connection:
                if record['status'] == 'PROCESSING':
                    pass  # Restart resumes a processing intent.
                else:
                    transition(connection, screenshot_id, 'PROCESSING')
            model_key = json.dumps([self.config['ocr_languages'], self.config['semantic_model'], 1])
            cache = self.db.one('SELECT * FROM model_cache WHERE sha256_hash=? AND model_key=?', (digest, model_key))
            if cache:
                text, embedding = cache['ocr_text'], json.loads(cache['embedding'])
            else:
                text = self.ocr.extract_text(path)
                embedding = self.semantic.encode(normalize(text))
                self.db.execute('INSERT OR REPLACE INTO model_cache VALUES(?,?,?,?)', (digest, model_key, text, json.dumps(embedding)))
            category, confidence = self.classifier.classify(text, embedding)
            phash = calculate_perceptual_hash(path)
            if sha256_file(path) != digest or path.stat().st_mtime_ns != stat.st_mtime_ns:
                raise OSError('Screenshot changed during processing')
            self.db.execute('''UPDATE screenshots SET category=?,classification_confidence=?,ocr_text=?,semantic_embedding=?,
                sha256_hash=?,perceptual_hash=?,file_size=?,image_width=?,image_height=?,processed_at=?,mtime_ns=? WHERE id=?''',
                (category, confidence, text, json.dumps(embedding), digest, phash, stat.st_size, width, height, stamp(), stat.st_mtime_ns, screenshot_id))
            if not self.config['dry_run']:
                folder = self.config.root / category
                destination = path if path.parent == folder else self.folders.destination(folder, path.name)
                self.folders.move(screenshot_id, destination, 'ORGANIZE')
            with self.db.transaction() as connection:
                transition(connection, screenshot_id, 'PROTECTED' if record['is_protected'] else 'ORGANIZED')
            current = self.db.one('SELECT * FROM screenshots WHERE id=?', (screenshot_id,))
            if not current['is_protected']:
                self.detect_duplicates(current)
                current = self.db.one('SELECT * FROM screenshots WHERE id=?', (screenshot_id,))
                if current['status'] == 'ORGANIZED':
                    self.apply_temporary_rules(current)
            self.db.log('DRY_RUN_CLASSIFIED' if self.config['dry_run'] else 'CLASSIFIED', screenshot_id, category)
            return screenshot_id
        except Exception:
            self.db.execute("UPDATE screenshots SET status='FAILED' WHERE id=? AND status='PROCESSING'", (screenshot_id,))
            self.logger.warning('Processing failed for screenshot ID %s; file retained', screenshot_id)
            raise

    def detect_duplicates(self, current):
        matches = []
        for candidate in self.db.all("SELECT * FROM screenshots WHERE id<>? AND status IN ('ORGANIZED','PROTECTED') AND sha256_hash IS NOT NULL", (current['id'],)):
            try:
                path = safe_path(candidate['current_path'], self.config.root)
                if not path.is_file():
                    continue
                evidence = self.detector.compare(current, candidate)
                if evidence and sha256_file(path) == candidate['sha256_hash']:
                    matches.append((candidate, evidence))
            except (OSError, ValueError):
                continue
        if not matches:
            return
        best = max([current, *(row for row, _ in matches)], key=quality)
        if best['id'] == current['id']:
            pairs = [(candidate, current, evidence) for candidate, evidence in matches]
        else:
            evidence = next(e for candidate, e in matches if candidate['id'] == best['id'])
            pairs = [(current, best, evidence)]
        for duplicate, canonical, evidence in pairs:
            request = self.garbage.quarantine(duplicate['id'], evidence['reason'], canonical['id'], evidence)
            if request or self.config['dry_run']:
                self.db.execute('''INSERT INTO duplicate_groups(canonical_screenshot_id,duplicate_screenshot_id,
                    visual_similarity,semantic_similarity,text_similarity,combined_similarity,detection_reason,detected_at)
                    VALUES(?,?,?,?,?,?,?,?)''', (canonical['id'], duplicate['id'], evidence['visual'], evidence['semantic'],
                    evidence['text'], evidence['combined'], evidence['reason'], stamp()))

    def apply_temporary_rules(self, row):
        for rule in self.config['temporary_rules']:
            if row['is_protected'] or row['category'] != rule['category']:
                continue
            if not fnmatch.fnmatchcase(row['filename'], rule.get('filename_glob', '*')):
                continue
            if (utcnow() - parse(row['created_at'])).total_seconds() >= rule.get('retention_days', 0) * 86400:
                return self.garbage.quarantine(row['id'], 'CONFIGURED_TEMPORARY_RULE')
        return None
