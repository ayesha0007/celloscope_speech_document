"""Real OCR adapter backed by Tesseract (local, no API key).

Applies grayscale + contrast normalisation + a mild deskew before OCR,
since the brief's images are "photographed at an angle, in poor
light, sometimes with part of the page cut off." Imported only when
OCR_PROVIDER=tesseract_local is selected - see api/dependencies.py.
"""
from __future__ import annotations

import io

import cv2
import numpy as np
import pytesseract
from PIL import Image

from adapters.ocr.base import OcrAdapter, OcrLine, OcrResult


class TesseractLocalAdapter(OcrAdapter):
    def __init__(self, lang: str) -> None:
        self._lang = lang

    def extract_text(self, image_bytes: bytes, filename: str) -> OcrResult:
        image = self._decode(image_bytes)
        preprocessed = self._preprocess(image)

        data = pytesseract.image_to_data(
            preprocessed, lang=self._lang, output_type=pytesseract.Output.DICT
        )
        lines = self._group_into_lines(data)
        return OcrResult(lines=lines, provider="tesseract_local")

    def _decode(self, image_bytes: bytes) -> np.ndarray:
        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)

    def _preprocess(self, image: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        # CLAHE evens out poor/uneven lighting better than a flat contrast stretch.
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        contrasted = clahe.apply(gray)
        deskewed = self._deskew(contrasted)
        thresh = cv2.adaptiveThreshold(
            deskewed, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
        )
        return thresh

    def _deskew(self, gray: np.ndarray) -> np.ndarray:
        """Estimate skew from dark-pixel geometry and correct mild tilts only.

        A wrong deskew is worse than none, so angles outside a plausible
        photographed-page range are ignored rather than "corrected".
        """
        coords = np.column_stack(np.where(gray < 200))
        if coords.shape[0] < 50:
            return gray
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        if abs(angle) < 0.5 or abs(angle) > 15:
            return gray
        (h, w) = gray.shape
        matrix = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
        return cv2.warpAffine(
            gray, matrix, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
        )

    def _group_into_lines(self, data: dict) -> list[OcrLine]:
        lines: dict[tuple[int, int, int], list[tuple[str, float]]] = {}
        n = len(data["text"])
        for i in range(n):
            text = data["text"][i].strip()
            if not text:
                continue
            key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
            conf = float(data["conf"][i]) if data["conf"][i] not in ("-1", -1) else 0.0
            lines.setdefault(key, []).append((text, conf))

        result: list[OcrLine] = []
        for key in sorted(lines.keys()):
            words = lines[key]
            line_text = " ".join(w for w, _ in words)
            avg_conf = sum(c for _, c in words) / len(words)
            result.append(OcrLine(text=line_text, confidence=avg_conf))
        return result