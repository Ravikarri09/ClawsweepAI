import os
import numpy as np


def cosine(first, second):
    if first is None or second is None:
        return 0.0
    first, second = np.asarray(first, dtype=float), np.asarray(second, dtype=float)
    if first.shape != second.shape:
        return 0.0
    denominator = np.linalg.norm(first) * np.linalg.norm(second)
    return float(np.dot(first, second) / denominator) if denominator else 0.0


class SemanticEngine:
    def __init__(self, config, download=False):
        os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
        if not download:
            os.environ['HF_HUB_OFFLINE'] = '1'
            os.environ['TRANSFORMERS_OFFLINE'] = '1'
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(config['semantic_model'], device='cpu',
                                         cache_folder=str(config._path(config['model_directory']) / 'semantic'),
                                         local_files_only=not download, trust_remote_code=False)

    def encode(self, text):
        if not text.strip():
            return None
        # Include all content rather than silently truncating long screenshots.
        chunks = [text[index:index + 800] for index in range(0, min(len(text), 32000), 800)]
        vectors = self.model.encode(chunks, normalize_embeddings=True, show_progress_bar=False)
        vector = np.mean(vectors, axis=0)
        norm = np.linalg.norm(vector)
        return (vector / norm).tolist() if norm else None
