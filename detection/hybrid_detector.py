import json
import re
import unicodedata
from difflib import SequenceMatcher
from ocr.categorizer import normalize
from processing.semantic_engine import cosine
from utils.hash_utils import calculate_similarity


class HybridDetector:
    def __init__(self, config):
        self.config = config

    def compare(self, first, second):
        if first['sha256_hash'] == second['sha256_hash']:
            return dict(visual=1., semantic=1., text=1., combined=1., reason='EXACT_SHA256')
        visual = calculate_similarity(first['perceptual_hash'], second['perceptual_hash'])
        if round((1 - visual) * 64) > self.config['phash_distance']:
            return None
        width = min(first['image_width'], second['image_width']) / max(first['image_width'], second['image_width'], 1)
        height = min(first['image_height'], second['image_height']) / max(first['image_height'], second['image_height'], 1)
        if min(width, height) < self.config['dimension_ratio']:
            return None
        a, b = normalize(first['ocr_text']), normalize(second['ocr_text'])
        # pHash alone is unsafe for text-free images and nearly identical forms.
        if min(len(a), len(b)) < 24:
            return None
        # Preserve code case and indentation, which can change program behavior.
        raw_a = unicodedata.normalize('NFKC', first['ocr_text']).replace('\r\n', '\n').strip()
        raw_b = unicodedata.normalize('NFKC', second['ocr_text']).replace('\r\n', '\n').strip()
        if raw_a != raw_b:
            return None
        # Preserve amounts, dates, IDs, account names, code identifiers and punctuation.
        # All non-whitespace OCR content must agree after Unicode/case normalization.
        if re.findall(r'\d+(?:[.,:/-]\d+)*', a) != re.findall(r'\d+(?:[.,:/-]\d+)*', b):
            return None
        if re.findall(r'[^\s]+', a) != re.findall(r'[^\s]+', b):
            return None
        text = SequenceMatcher(None, a, b, autojunk=False).ratio()
        def vector(value):
            return json.loads(value) if isinstance(value, str) else value
        semantic = max(0., cosine(vector(first['semantic_embedding']), vector(second['semantic_embedding'])))
        weights = self.config['duplicate_weights']
        combined = weights['visual'] * visual + weights['semantic'] * semantic + weights['text'] * text
        if semantic < self.config['semantic_threshold'] or text < self.config['text_threshold'] or combined < self.config['combined_threshold']:
            return None
        return dict(visual=visual, semantic=semantic, text=text, combined=combined, reason='VISUAL_TEXT_SEMANTIC')


def quality(row):
    return (bool(row['is_protected']), row['image_width'] * row['image_height'], len(row['ocr_text'] or ''), row['file_size'], -row['id'])
