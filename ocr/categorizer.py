"""Keyword evidence blended with local category-description embeddings."""
import re
import unicodedata
from processing.semantic_engine import cosine


def normalize(text):
    return ' '.join(unicodedata.normalize('NFKC', text or '').casefold().split())


class ScreenshotCategorizer:
    def __init__(self, config, semantic):
        self.config = config
        self.semantic = semantic
        self.descriptions = {name: semantic.encode(spec['description']) for name, spec in config.categories.items() if name != 'General'}

    def classify(self, text, embedding=None):
        text = normalize(text)
        if len(re.findall(r'\w+', text)) < 3:
            return 'General', 0.0
        if embedding is None:
            embedding = self.semantic.encode(text)
        scores = {}
        for name, description in self.descriptions.items():
            hits = sum(bool(re.search(r'(?<!\w)' + re.escape(normalize(word)) + r'(?!\w)', text))
                       for word in self.config.categories[name]['keywords'])
            keyword = min(1.0, hits / 3)
            similarity = max(0.0, cosine(embedding, description))
            scores[name] = 0.7 * similarity + 0.3 * keyword
        category = max(scores, key=scores.get)
        confidence = scores[category]
        threshold = self.config.categories[category].get('confidence_threshold', self.config['classification_threshold'])
        return (category if confidence >= threshold else 'General'), confidence
