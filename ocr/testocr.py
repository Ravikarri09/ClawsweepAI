from ocr.extractor import OCRExtractor

ocr = OCRExtractor()

text = ocr.extract_text(
    r"YOUR_SCREENSHOT_PATH"
)

print(text)