import uuid
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError


ALLOWED_FORMATS = {"JPEG", "MPO", "PNG", "WEBP"}


class ImageValidationError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def has_allowed_extension(filename, allowed_extensions):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in allowed_extensions
    )


def to_rgb(image):
    if image.mode in ("RGBA", "LA", "P"):
        image = image.convert("RGBA")
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.getchannel("A"))
        return background

    return image.convert("RGB")


def load_image(file, filename, allowed_extensions, max_pixels):
    if not filename:
        raise ImageValidationError("No file was selected")

    if not has_allowed_extension(filename, allowed_extensions):
        raise ImageValidationError(
            "Only JPG, PNG and WEBP images are allowed",
            status=415,
        )

    try:
        image = Image.open(file)

        if image.format not in ALLOWED_FORMATS:
            raise ImageValidationError(
                "The file is not a JPG, PNG or WEBP image",
                status=415,
            )

        if image.width * image.height > max_pixels:
            raise ImageValidationError("The image has too many pixels")

        image.load()

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
    ) as exc:
        raise ImageValidationError(
            "The file is not a valid image"
        ) from exc

    image = ImageOps.exif_transpose(image)

    return to_rgb(image)


def save_image(image, upload_folder):
    image.info.clear()

    filename = f"{uuid.uuid4().hex}.jpg"

    folder = Path(upload_folder)
    folder.mkdir(parents=True, exist_ok=True)

    image.save(folder / filename, "JPEG", quality=85)

    return filename


def process_upload(file, filename):
    from backend.app.core.config import (
        ALLOWED_EXTENSIONS,
        MAX_IMAGE_PIXELS,
        STORED_IMAGE_MAX_SIDE,
        UPLOAD_FOLDER,
    )

    image = load_image(
        file,
        filename,
        ALLOWED_EXTENSIONS,
        MAX_IMAGE_PIXELS,
    )

    image.thumbnail(
        (STORED_IMAGE_MAX_SIDE, STORED_IMAGE_MAX_SIDE)
    )

    saved_name = save_image(image, UPLOAD_FOLDER)

    return image, f"uploads/{saved_name}"