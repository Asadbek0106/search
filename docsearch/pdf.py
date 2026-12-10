"""PDF'dan sahifama-sahifa matn ajratish (PyMuPDF) + skanerlangan sahifalar uchun OCR."""
import logging
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pymupdf
from django.conf import settings

log = logging.getLogger(__name__)

MIN_TEXT_CHARS = 25  # bundan kam matnli sahifa "skanerlangan" deb hisoblanadi


@dataclass
class PageText:
    number: int  # 1 dan boshlanadi
    text: str
    ocr: bool = False


def ocr_available() -> bool:
    return settings.OCR_ENABLED and shutil.which("tesseract") is not None


def _ocr_page(page: "pymupdf.Page") -> str:
    """Sahifani rasmga aylantirib, Tesseract bilan o'qiydi."""
    pix = page.get_pixmap(dpi=250)
    with tempfile.TemporaryDirectory() as tmp:
        img = Path(tmp) / "page.png"
        pix.save(img)
        try:
            res = subprocess.run(
                ["tesseract", str(img), "stdout", "-l", settings.OCR_LANGS],
                capture_output=True, text=True, timeout=120,
            )
            return res.stdout
        except (subprocess.SubprocessError, OSError) as exc:  # pragma: no cover
            log.warning("OCR xatosi: %s", exc)
            return ""


def page_count(path) -> int:
    with pymupdf.open(path) as doc:
        return doc.page_count


def extract_pages(path, on_page=None):
    """Har bir sahifa uchun PageText qaytaradi (generator).

    on_page(i, total) — jarayonni ko'rsatish uchun ixtiyoriy callback.
    """
    use_ocr = ocr_available()
    with pymupdf.open(path) as doc:
        total = doc.page_count
        for i, page in enumerate(doc):
            text = page.get_text("text", sort=True) or ""
            ocr = False
            if len(text.strip()) < MIN_TEXT_CHARS and use_ocr:
                ocr_text = _ocr_page(page)
                if len(ocr_text.strip()) > len(text.strip()):
                    text, ocr = ocr_text, True
            if on_page:
                on_page(i + 1, total)
            yield PageText(number=i + 1, text=text, ocr=ocr)
