# Handles Optical Character Recognition using Tesseract
from typing import Any

try:
    from PIL import Image
    import pytesseract
except Exception:
    Image = None  # type: ignore
    pytesseract = None  # type: ignore


def extract_text_from_image(image_file: Any) -> str:
    """Extract text from an uploaded image using Tesseract.

    Accepts a FastAPI UploadFile-like object or a PIL Image. Returns empty string if OCR is unavailable.
    """
    if Image is None or pytesseract is None:
        return ""

    try:
        # If it's a FastAPI UploadFile, read bytes and open via PIL
        if hasattr(image_file, "file"):
            image = Image.open(image_file.file)
        else:
            image = image_file if isinstance(image_file, Image.Image) else Image.open(image_file)

        text = pytesseract.image_to_string(image)
        return (text or "").strip()
    except Exception:
        return ""
