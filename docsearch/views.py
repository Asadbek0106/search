import hashlib
import logging

from django.conf import settings
from django.db import IntegrityError
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET, require_POST

from . import indexer
from . import search as search_engine
from .embeddings import model_state
from .models import Document

log = logging.getLogger(__name__)


def _docs_json():
    return [d.as_dict() for d in Document.objects.all()]


@require_GET
def index(request):
    indexer.start_worker()
    return render(request, "docsearch/index.html", {"max_mb": settings.MAX_UPLOAD_MB})


@require_GET
def documents(request):
    indexer.start_worker()
    return JsonResponse({"documents": _docs_json(), "model": model_state()})


@require_POST
def upload(request):
    indexer.start_worker()
    files = request.FILES.getlist("files")
    if not files:
        return JsonResponse({"error": "Fayl tanlanmagan."}, status=400)
    created, errors = [], []
    for f in files:
        name = f.name
        if not name.lower().endswith(".pdf"):
            errors.append(f"{name}: faqat PDF fayl yuklash mumkin.")
            continue
        if f.size > settings.MAX_UPLOAD_MB * 1024 * 1024:
            errors.append(f"{name}: fayl {settings.MAX_UPLOAD_MB} MB dan katta.")
            continue
        head = f.read(5)
        f.seek(0)
        if head != b"%PDF-":
            errors.append(f"{name}: bu haqiqiy PDF fayl emas.")
            continue
        h = hashlib.sha256()
        for part in f.chunks():
            h.update(part)
        f.seek(0)
        digest = h.hexdigest()
        existing = Document.objects.filter(sha256=digest).first()
        if existing and existing.status == Document.Status.FAILED:
            # Oldin xato bilan tugagan fayl qayta yuklansa — qayta indekslaymiz
            Document.objects.filter(id=existing.id).update(
                status=Document.Status.PENDING, progress=0, error=""
            )
            indexer.enqueue(existing.id)
            existing.refresh_from_db()
            created.append(existing.as_dict())
            continue
        if existing:
            errors.append(f"{name}: bu fayl allaqachon yuklangan («{existing.title}»).")
            continue
        try:
            doc = Document.objects.create(title=name, file=f, sha256=digest, size=f.size)
        except IntegrityError:
            errors.append(f"{name}: bu fayl allaqachon yuklangan.")
            continue
        indexer.enqueue(doc.id)
        created.append(doc.as_dict())
    status = 201 if created else 400
    return JsonResponse(
        {"created": created, "errors": errors, "documents": _docs_json(), "model": model_state()},
        status=status,
    )


@require_POST
def delete(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    storage, path = doc.file.storage, doc.file.name
    doc.delete()  # bo'laklar CASCADE bilan o'chadi
    try:
        storage.delete(path)
    except OSError:
        log.warning("Faylni o'chirib bo'lmadi: %s", path)
    search_engine.invalidate()
    return JsonResponse({"ok": True, "documents": _docs_json()})


@require_GET
def document_file(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    try:
        return FileResponse(doc.file.open("rb"), content_type="application/pdf", filename=doc.title)
    except FileNotFoundError:
        raise Http404("Fayl topilmadi") from None


@require_GET
def search(request):
    q = request.GET.get("q", "").strip()
    if not q:
        return JsonResponse({"error": "So'rov bo'sh."}, status=400)
    doc_ids = [int(x) for x in request.GET.getlist("doc") if x.isdigit()]
    try:
        top_k = min(50, max(1, int(request.GET.get("k", settings.TOP_K))))
    except ValueError:
        top_k = settings.TOP_K
    data = search_engine.search(q, top_k=top_k, doc_ids=doc_ids or None)
    data["query"] = q
    return JsonResponse(data)
