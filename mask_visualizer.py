import cv2
import numpy as np


def decode_rle_mask(rle_mask):
    """Decode Roboflow's compressed COCO-style RLE mask."""

    if not isinstance(rle_mask, dict):
        raise ValueError("Invalid RLE mask")

    height, width = rle_mask["size"]
    encoded = rle_mask["counts"]

    counts = []
    position = 0

    while position < len(encoded):
        value = 0
        shift = 0

        while True:
            char = ord(encoded[position]) - 48
            position += 1

            value |= (char & 0x1F) << (5 * shift)
            more = char & 0x20
            shift += 1

            if not more:
                if char & 0x10:
                    value |= -1 << (5 * shift)
                break

        if len(counts) > 2:
            value += counts[-2]

        counts.append(value)

    total_pixels = height * width
    flat_mask = np.zeros(total_pixels, dtype=np.uint8)

    index = 0
    foreground = False

    for run_length in counts:
        if run_length < 0 or index + run_length > total_pixels:
            raise ValueError("Invalid RLE run length")

        if foreground:
            flat_mask[index:index + run_length] = 1

        index += run_length
        foreground = not foreground

    if index != total_pixels:
        raise ValueError("RLE mask dimensions do not match")

    return flat_mask.reshape((height, width), order="F")


def visualize_masks(image, predictions):
    """Overlay SAM 3 masks on the original image."""

    image = np.array(image.convert("RGB"))
    overlay = image.copy()

    for prediction in predictions:
        rle_mask = prediction.get("rle_mask")

        if not rle_mask:
            continue

        mask = decode_rle_mask(rle_mask)

        if mask.shape != image.shape[:2]:
            mask = cv2.resize(
                mask,
                (image.shape[1], image.shape[0]),
                interpolation=cv2.INTER_NEAREST,
            )

        selected = mask > 0

        overlay[selected] = (
            0.5 * overlay[selected] + 0.5 * 255
        ).astype(np.uint8)

    return overlay