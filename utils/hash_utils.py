from PIL import Image
import imagehash


def calculate_perceptual_hash(filepath):

    image = Image.open(filepath)

    # Perceptual hash
    phash = imagehash.phash(image)

    return str(phash)


def calculate_similarity(hash1, hash2):

    h1 = imagehash.hex_to_hash(hash1)
    h2 = imagehash.hex_to_hash(hash2)

    distance = h1 - h2

    # pHash has 64 bits
    similarity = 1 - (distance / 64)

    return similarity