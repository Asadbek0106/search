"""Matnni vektorga aylantirish (embedding).

Asosiy model: intfloat/multilingual-e5-base — ochiq manbali (MIT), 100 ga yaqin
tilda, jumladan o'zbek tilida o'qitilgan, CPU'da ham yetarlicha tez.
E5 modellari "query: " va "passage: " prefikslarini talab qiladi.

EMBEDDING_MODEL=hashing — internet/model talab qilmaydigan zaxira rejim
(harf n-gramlari xeshi). Ma'noni tushunmaydi, faqat test va CI uchun.
"""
import hashlib
import logging
import os
import threading
from functools import lru_cache

import numpy as np
from django.conf import settings

log = logging.getLogger(__name__)


class SentenceTransformerEmbedder:
    def __init__(self, name: str):
        import torch
        from sentence_transformers import SentenceTransformer

        torch.set_num_threads(max(1, os.cpu_count() or 1))
        log.info("Embedding modeli yuklanmoqda: %s", name)
        self.name = name
        self.model = SentenceTransformer(name, device="cpu")
        is_e5 = "e5" in name.lower()
        self.query_prefix = "query: " if is_e5 else ""
        self.passage_prefix = "passage: " if is_e5 else ""

    def _encode(self, texts, batch_size):
        vecs = self.model.encode(
            texts, batch_size=batch_size, normalize_embeddings=True,
            convert_to_numpy=True, show_progress_bar=False,
        )
        return vecs.astype(np.float32)

    def encode_passages(self, texts, batch_size=16):
        return self._encode([self.passage_prefix + t for t in texts], batch_size)

    def encode_query(self, text):
        return self._encode([self.query_prefix + text], 1)[0]


class HashingEmbedder:
    """Modelsiz zaxira: harf 3-4 gramlarini 1024 o'lchamli vektorga xeshlaydi."""

    name = "hashing"
    dim = 1024

    def _vec(self, text):
        from .text import to_search_form

        t = f" {to_search_form(text).lower()} "
        v = np.zeros(self.dim, dtype=np.float32)
        for n in (3, 4):
            for i in range(len(t) - n + 1):
                h = int.from_bytes(hashlib.md5(t[i : i + n].encode()).digest()[:4], "little")
                v[h % self.dim] += 1.0
        norm = np.linalg.norm(v)
        return v / norm if norm else v

    def encode_passages(self, texts, batch_size=16):
        return np.stack([self._vec(t) for t in texts]) if texts else np.zeros((0, self.dim), np.float32)

    def encode_query(self, text):
        return self._vec(text)


_lock = threading.Lock()
_embedder = None
_state = {"status": "idle", "error": ""}  # idle | loading | ready | error


def get_embedder():
    """Model bitta jarayonda faqat bir marta yuklanadi (singleton)."""
    global _embedder
    if _embedder is None:
        with _lock:
            if _embedder is None:
                name = settings.EMBEDDING_MODEL
                _state.update(status="loading", error="")
                try:
                    _embedder = HashingEmbedder() if name == "hashing" else SentenceTransformerEmbedder(name)
                except Exception as exc:
                    _state.update(status="error", error=str(exc)[:300])
                    raise
                _state.update(status="ready")
    return _embedder


def model_state() -> dict:
    """Interfeysga: model yuklanganmi (birinchi ishga tushirishda yuklab olinadi)."""
    return {"name": settings.EMBEDDING_MODEL, **_state}


@lru_cache(maxsize=512)
def cached_query_vector(text: str) -> bytes:
    """Bir xil so'rov qayta yuborilsa, model qayta ishlamaydi."""
    return get_embedder().encode_query(text).tobytes()
