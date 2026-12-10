"""Barcha hujjatlarni qayta indekslaydi (masalan, model yoki bo'laklash o'zgarganda).

    python manage.py reindex
"""
from django.core.management.base import BaseCommand

from docsearch.indexer import process_document
from docsearch.models import Document


class Command(BaseCommand):
    help = "Barcha hujjatlarni qayta indekslash"

    def handle(self, **opts):
        for doc in Document.objects.all():
            Document.objects.filter(id=doc.id).update(status=Document.Status.PENDING, progress=0)
            process_document(doc.id)
            doc.refresh_from_db()
            self.stdout.write(f"{doc.title}: {doc.get_status_display()} {doc.error}")
