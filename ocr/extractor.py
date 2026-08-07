# ocr/extractor.py

import easyocr


class OCRExtractor:

    def __init__(self):
        print("Loading EasyOCR model... (first run may take a minute)")
        self.reader = easyocr.Reader(['en'], gpu=False)

    def extract_text(self, image_path):

        try:
            results = self.reader.readtext(image_path)

            text = " ".join([result[1] for result in results])

            return text.strip()

        except Exception as e:
            print(f"OCR Error: {e}")
            return ""