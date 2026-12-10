"""Papkadagi PDF'larni brauzersiz yuklab, darhol (sinxron) indekslaydi.

    python manage.py load_pdfs sample_docs
"""
import hashlib
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand

from docsearch.indexer import process_document
from docsearch.models import Document


class Command(BaseCommand):
    help = "Papkadagi PDF fayllarni yuklaydi va indekslaydi"

    def add_arguments(self, parser):
        parser.add_argument("folder")

    def handle(self, folder, **opts):
        for path in sorted(Path(folder).glob("*.pdf")):
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            doc = Document.objects.filter(sha256=digest).first()
            if doc is None:
                with path.open("rb") as fh:
                    doc = Document.objects.create(
                        title=path.name, file=File(fh, name=path.name), sha256=digest, size=len(data)
                    )
            process_document(doc.id)
            doc.refresh_from_db()
            self.stdout.write(f"{doc.title}: {doc.get_status_display()} ({doc.page_count} sahifa, {doc.chunk_count} bo'lak) {doc.error}")
