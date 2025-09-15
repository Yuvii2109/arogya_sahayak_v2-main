"""Services package for STT, OCR, and NLU functionality.

Avoid importing heavy submodules at package import time to prevent raising
errors when optional dependencies are missing. Import modules explicitly
from callers as needed.
"""

__all__ = [
    "stt_service",
    "ocr_service",
    "nlu_service",
]
