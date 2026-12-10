"""Hujjatlarni fonda indekslash.

Yuklangan PDF darhol navbatga qo'yiladi; alohida oqim (thread) uni o'qiydi,
bo'laklarga ajratadi, vektorlarini hisoblaydi va bazaga yozadi. Foydalanuvchi
sahifani kutib qolmaydi — holat (Navbatda / Ishlanmoqda N% / Tayyor / Xato)
interfeysda avtomatik yangilanadi.

Nega Celery/Redis emas: bitta server, 6-7 ta hujjat uchun alohida broker
ortiqcha murakkablik. Ilova qayta ishga tushsa, tugallanmagan hujjatlar
avtomatik qayta navbatga qo'yiladi (start_worker).
"""
import logging
import queue
import threading
import time

from django.conf import settings
from django.db import close_old_connections, transaction

from . import search
from .embeddings import get_embedder
from .models import Chunk, Document
from .pdf import extract_pages
from .text import chunk_page, clean_text, stems_of, to_search_form

log = logging.getLogger(__name__)

_queue: "queue.Queue[int]" = queue.Queue()
_started = False
_start_lock = threading.Lock()


def enqueue(doc_id: int):
    _queue.put(doc_id)


def start_worker():
    """Fon oqimini (bir marta) ishga tushiradi va to'xtab qolganlarni tiklaydi."""
    global _started
    if _started:
        return
    with _start_lock:
        if _started:
            return
        _started = True
        unfinished = list(
            Document.objects.filter(
                status__in=[Document.Status.PENDING, Document.Status.PROCESSING]
            ).order_by("created_at").values_list("id", flat=True)
        )
        for doc_id in unfinished:
            _queue.put(doc_id)
        threading.Thread(target=_loop, name="indexer", daemon=True).start()
        log.info("Indekser ishga tushdi, navbatda: %d", len(unfinished))


def _loop():
    # Modelni oldindan xotiraga yuklaymiz: birinchi qidiruv yoki hujjat kutib qolmaydi.
    try:
        get_embedder()
    except Exception:
        log.exception("Modelni yuklab bo'lmadi (keyingi hujjatda qayta uriniladi)")
    while True:
        doc_id = _queue.get()
        close_old_connections()
        try:
            process_document(doc_id)
        except Exception:  # pragma: no cover - oqim hech qachon o'lmasligi kerak
            log.exception("Kutilmagan xato (hujjat %s)", doc_id)
        finally:
            close_old_connections()


def _update(doc_id, **fields):
    Document.objects.filter(id=doc_id).update(**fields)


def process_document(doc_id: int):
    doc = Document.objects.filter(id=doc_id).first()
    if doc is None or doc.status == Document.Status.READY:
        return
    t0 = time.time()
    _update(doc_id, status=Document.Status.PROCESSING, progress=1, error="")
    try:
        embedder = get_embedder()

        # 1) Matnni ajratish va bo'laklash (jarayonning ~30%)
        pieces = []  # (page, order, text)
        ocr_pages = 0
        total_pages = 0

        def on_page(i, total):
            if i % 5 == 0 or i == total:
                _update(doc_id, progress=1 + int(29 * i / total), page_count=total)

        for page in extract_pages(doc.file.path, on_page=on_page):
            total_pages = page.number
            ocr_pages += page.ocr
            text = clean_text(page.text)
            for order, chunk in enumerate(
                chunk_page(text, settings.CHUNK_WORDS, settings.CHUNK_OVERLAP)
            ):
                if len(chunk) >= 20:
                    pieces.append((page.number, order, chunk))

        if not pieces:
            raise ValueError(
                "PDF ichidan matn topilmadi. Fayl skanerlangan bo'lsa, OCR "
                "(Tesseract, uzb tili) o'rnatilganini tekshiring."
            )

        # 2) Vektorlarni hisoblash (~70%)
        bs = settings.EMBEDDING_BATCH_SIZE
        objs = []
        for i in range(0, len(pieces), bs):
            batch = pieces[i : i + bs]
            vecs = embedder.encode_passages([to_search_form(t) for _, _, t in batch], bs)
            for (page_no, order, text), vec in zip(batch, vecs, strict=True):
                objs.append(
                    Chunk(
                        document_id=doc_id, page=page_no, order=order, text=text,
                        stems=" ".join(stems_of(text)), embedding=vec.tobytes(),
                    )
                )
            _update(doc_id, progress=30 + int(69 * min(len(pieces), i + bs) / len(pieces)))

        # 3) Saqlash (hujjat shu orada o'chirilgan bo'lishi mumkin)
        with transaction.atomic():
            if not Document.objects.filter(id=doc_id).exists():
                return
            Chunk.objects.filter(document_id=doc_id).delete()
            Chunk.objects.bulk_create(objs, batch_size=500)
            _update(
                doc_id, status=Document.Status.READY, progress=100,
                page_count=total_pages, ocr_pages=ocr_pages, chunk_count=len(objs),
            )
        search.invalidate()
        log.info("Tayyor: %s — %d sahifa, %d bo'lak, %.1fs", doc.title, total_pages, len(objs), time.time() - t0)
    except Exception as exc:
        log.exception("Indekslashda xato: %s", doc.title)
        _update(doc_id, status=Document.Status.FAILED, error=str(exc)[:500])
