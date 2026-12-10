"""CPU OCR with explicit offline model provisioning and Unicode path support."""
import logging
import numpy as np
from PIL import Image, ImageOps


class OCRExtractor:
    def __init__(self, config, download=False):
        import easyocr
        storage = config._path(config['model_directory']) / 'easyocr'
        self.reader = easyocr.Reader(config['ocr_languages'], gpu=False,
                                     model_storage_directory=str(storage),
                                     user_network_directory=str(storage / 'user_network'),
                                     download_enabled=download, verbose=False)

    def extract_text(self, image_path):
        try:
            with Image.open(image_path) as image:
                pixels = np.array(ImageOps.exif_transpose(image).convert('RGB'))
            # Preserve line structure so code changes can be compared conservatively.
            return '\n'.join(self.reader.readtext(pixels, detail=0, paragraph=False))
        except Exception:
            logging.getLogger('clawsweep.ocr').warning('OCR unavailable for one image; preserving in General')
            return ''
