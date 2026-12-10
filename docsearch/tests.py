"""Testlar. Model yuklamaslik uchun "hashing" embedder ishlatiladi:
    EMBEDDING_MODEL=hashing python manage.py test
"""
import shutil
import tempfile
from unittest import mock

import pymupdf
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from . import embeddings, indexer, search
from .indexer import process_document
from .models import Document
from .text import chunk_page, clean_text, cyr_to_lat, stem, stems_of, tokenize


class TextTests(TestCase):
    def test_apostrophes_unified(self):
        self.assertEqual(clean_text("oʻqish o‘qish o`qish o’qish"), "o'qish o'qish o'qish o'qish")

    def test_cyrillic_to_latin(self):
        self.assertEqual(cyr_to_lat("Ўзбекистон"), "O'zbekiston")
        self.assertEqual(cyr_to_lat("ғалла ҳаёт ейиш Ер"), "g'alla hayot yeyish Yer")
        self.assertEqual(cyr_to_lat("шакар чой"), "shakar choy")

    def test_stemming_groups_word_forms(self):
        self.assertEqual(stem("hisoblanadi"), stem("hisoblash"))
        self.assertEqual(stem("maoshni"), stem("maoshlar"))
        self.assertEqual(stem("soliqlarni"), "soliq")
        self.assertEqual(stem("ta'tilga"), "ta'til")

    def test_tokenize_drops_stopwords(self):
        self.assertEqual(tokenize("Ish haqi qanday hisoblanadi?"), ["ish", "haqi", "hisoblanadi"])

    def test_cyrillic_and_latin_give_same_stems(self):
        self.assertEqual(stems_of("солиқ тўлаш"), stems_of("soliq to'lash"))

    def test_chunking_overlap_and_coverage(self):
        words = [f"w{i}." if i % 20 == 19 else f"w{i}" for i in range(400)]
        chunks = chunk_page(" ".join(words), size=110, overlap=35)
        self.assertGreater(len(chunks), 3)
        self.assertTrue(all(len(c.split()) <= 150 for c in chunks))
        joined = set(" ".join(chunks).split())
        self.assertEqual(joined, set(words))  # hech bir so'z yo'qolmaydi

    def test_short_page_single_chunk(self):
        self.assertEqual(chunk_page("bir ikki uch"), ["bir ikki uch"])


def make_pdf(pages):
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        page.insert_textbox(pymupdf.Rect(50, 50, 550, 800), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


@override_settings(EMBEDDING_MODEL="hashing", OCR_ENABLED=False)
class PipelineTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media)
        self.override.enable()
        embeddings._embedder = None
        embeddings.cached_query_vector.cache_clear()
        search.invalidate()
        # Testda fon oqimi ishlamaydi — hujjatlar sinxron indekslanadi
        self.patches = [mock.patch.object(indexer, "start_worker"), mock.patch.object(indexer, "enqueue")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def _upload(self, name, pages=None, data=None):
        f = SimpleUploadedFile(name, data or make_pdf(pages), content_type="application/pdf")
        return self.client.post("/api/documents/upload/", {"files": f})

    def test_upload_index_search_delete(self):
        r = self._upload("mehnat.pdf", [
            "Yillik mehnat ta'tili kamida yigirma bir kalendar kun.",
            "Oylik maoshni chiqarish tartibi: oklad ishlangan kunlarga ko'paytiriladi.",
        ])
        self.assertEqual(r.status_code, 201)
        doc = Document.objects.get()
        process_document(doc.id)  # testda sinxron
        doc.refresh_from_db()
        self.assertEqual(doc.status, Document.Status.READY)
        self.assertEqual(doc.page_count, 2)

        data = self.client.get("/api/search/", {"q": "maoshni hisoblash"}).json()
        top = data["results"][0]
        self.assertEqual(top["page"], 2)
        self.assertEqual(top["document"], "mehnat.pdf")
        self.assertIn("<mark>", top["snippet_html"])
        scores = [x["score"] for x in data["results"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(all(0 <= s <= 100 for s in scores))

        r = self.client.post(f"/api/documents/{doc.id}/delete/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get("/api/search/", {"q": "maosh"}).json()["results"], [])

    def test_rejects_non_pdf_and_duplicates(self):
        bad = SimpleUploadedFile("a.pdf", b"not a pdf", content_type="application/pdf")
        self.assertEqual(self.client.post("/api/documents/upload/", {"files": bad}).status_code, 400)
        data = make_pdf(["matn bor bu yerda yetarlicha uzun"])
        self.assertEqual(self._upload("x.pdf", data=data).status_code, 201)
        r = self._upload("y.pdf", data=data)
        self.assertEqual(r.status_code, 400)
        self.assertIn("allaqachon", r.json()["errors"][0])

    def test_empty_pdf_marked_failed(self):
        self._upload("bosh.pdf", [""])
        doc = Document.objects.get()
        process_document(doc.id)
        doc.refresh_from_db()
        self.assertEqual(doc.status, Document.Status.FAILED)
        self.assertTrue(doc.error)

    def test_reupload_of_failed_document_retries(self):
        data = make_pdf([""])
        self._upload("bosh.pdf", data=data)
        doc = Document.objects.get()
        process_document(doc.id)
        doc.refresh_from_db()
        self.assertEqual(doc.status, Document.Status.FAILED)
        r = self._upload("bosh.pdf", data=data)
        self.assertEqual(r.status_code, 201)
        doc.refresh_from_db()
        self.assertEqual(doc.status, Document.Status.PENDING)
        self.assertIn("model", self.client.get("/api/documents/").json())

    def test_highlight_escapes_html(self):
        html = search.highlight("<script> soliq </script>", ["soliq"])
        self.assertNotIn("<script>", html)
        self.assertIn("<mark>soliq</mark>", html)
