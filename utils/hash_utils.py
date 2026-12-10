"""Streaming file integrity and 64-bit perceptual hashes."""
import hashlib
import imagehash
from PIL import Image, ImageOps


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def calculate_perceptual_hash(filepath):
    with Image.open(filepath) as image:
        return str(imagehash.phash(ImageOps.exif_transpose(image).convert('RGB'), hash_size=8))


def calculate_similarity(first, second):
    return 1 - (int(first, 16) ^ int(second, 16)).bit_count() / 64
