"""Gibrid qidiruv: semantik (vektor) + kalit so'z (o'zak) mosligi.

1. So'rov vektori bilan barcha bo'laklar vektorlari orasidagi kosinus
   o'xshashlik hisoblanadi (vektorlar normallashtirilgan => skalyar ko'paytma).
   6-7 hujjat ≈ bir necha ming bo'lak — numpy bilan bu 1-5 ms, alohida vektor
   bazasi (FAISS, pgvector) shart emas.
2. Eng yaqin nomzodlar + so'rov o'zaklari aynan uchragan bo'laklar uchun
   kalit so'z ball (IDF bilan og'irlangan qamrov) hisoblanadi.
3. Yakuniy ball = w * semantik + (1-w) * kalit_so'z. Bitta sahifadan faqat eng
   yaxshi bo'lak qoldiriladi, shunda 10 ta natija 10 xil joyni ko'rsatadi.
"""
import html
import math
import re
import threading
import time
from dataclasses import dataclass, field

import numpy as np
from django.conf import settings

from .embeddings import cached_query_vector
from .models import Chunk, Document
from .text import stem, stems_of, to_search_form

CANDIDATES = 300


@dataclass
class _Index:
    signature: tuple = ()
    matrix: np.ndarray = None  # (N, dim)
    chunk_ids: list = field(default_factory=list)
    doc_ids: np.ndarray = None
    pages: list = field(default_factory=list)
    texts: list = field(default_factory=list)
    stem_sets: list = field(default_factory=list)
    df: dict = field(default_factory=dict)  # o'zak -> nechta bo'lakda uchraydi
    postings: dict = field(default_factory=dict)  # o'zak -> bo'lak indekslari


_index = _Index()
_lock = threading.Lock()
_version = 0


def invalidate():
    """Hujjat qo'shilsa/o'chirilsa xotiradagi indeks qayta yuklanadi."""
    global _version
    _version += 1


def _signature():
    ready = tuple(
        Document.objects.filter(status=Document.Status.READY)
        .order_by("id").values_list("id", "chunk_count")
    )
    return (_version, ready)


def _load() -> _Index:
    global _index
    sig = _signature()
    if _index.signature == sig:
        return _index
    with _lock:
        if _index.signature == sig:
            return _index
        idx = _Index(signature=sig)
        rows = Chunk.objects.filter(document__status=Document.Status.READY).values_list(
            "id", "document_id", "page", "text", "stems", "embedding"
        )
        vecs = []
        doc_ids = []
        for cid, did, page, text, stems, emb in rows.iterator(chunk_size=1000):
            i = len(idx.chunk_ids)
            idx.chunk_ids.append(cid)
            doc_ids.append(did)
            idx.pages.append(page)
            idx.texts.append(text)
            s = set(stems.split())
            idx.stem_sets.append(s)
            for st in s:
                idx.df[st] = idx.df.get(st, 0) + 1
                idx.postings.setdefault(st, []).append(i)
            vecs.append(np.frombuffer(bytes(emb), dtype=np.float32))
        idx.matrix = np.vstack(vecs) if vecs else np.zeros((0, 1), np.float32)
        idx.doc_ids = np.array(doc_ids, dtype=np.int64)
        _index = idx
        return idx


def _calibrate(cos: np.ndarray) -> np.ndarray:
    lo, hi = settings.COS_LOW, settings.COS_HIGH
    return np.clip((cos - lo) / (hi - lo), 0.0, 1.0)


def _lexical(q_stems, weights, stem_set) -> float:
    """IDF bilan og'irlangan qamrov: so'rovdagi muhim so'zlarning qanchasi bor.
    Aniq o'zak mosligi = 1, prefiks mosligi (masalan "hisob" ~ "hisobchi") = 0.7.
    """
    total = sum(weights)
    if not total:
        return 0.0
    got = 0.0
    for q, w in zip(q_stems, weights, strict=True):
        if q in stem_set:
            got += w
        elif len(q) >= 4 and any(s.startswith(q) or (len(s) >= 4 and q.startswith(s)) for s in stem_set):
            got += 0.7 * w
    return got / total


def search(query: str, top_k: int | None = None, doc_ids=None) -> dict:
    t0 = time.perf_counter()
    top_k = top_k or settings.TOP_K
    query = query.strip()[:500]
    idx = _load()
    n = len(idx.chunk_ids)
    if not query or n == 0:
        return {"results": [], "took_ms": 0, "total_chunks": n}

    qvec = np.frombuffer(cached_query_vector(to_search_form(query)), dtype=np.float32)
    cos = idx.matrix @ qvec

    mask = None
    if doc_ids:
        mask = np.isin(idx.doc_ids, list(doc_ids))
        cos = np.where(mask, cos, -1.0)

    # So'rov o'zaklari (takrorlarsiz) va ularning IDF og'irligi.
    # Korpusda umuman uchramaydigan so'zlar hisobga olinmaydi: aks holda
    # sinonim bilan yozilgan so'rov keraksiz jazolanadi.
    q_stems, weights = [], []
    for s in dict.fromkeys(stems_of(query)):
        df = idx.df.get(s, 0)
        if df == 0 and not any(k.startswith(s) for k in idx.df if len(s) >= 4):
            continue
        q_stems.append(s)
        weights.append(math.log(1 + n / (1 + df)))

    # Nomzodlar: semantik eng yaqinlar + kalit so'z aniq uchraganlar
    k = min(CANDIDATES, n)
    cand = set(np.argpartition(-cos, k - 1)[:k].tolist())
    for s in q_stems:
        posting = idx.postings.get(s, [])
        if len(posting) <= max(CANDIDATES, n // 5):  # "ish" kabi juda umumiy so'zlar emas
            cand.update(posting)
    if mask is not None:
        cand = {i for i in cand if mask[i]}
    cand = list(cand)

    sem = _calibrate(cos[cand])
    lex = np.array([_lexical(q_stems, weights, idx.stem_sets[i]) for i in cand], dtype=np.float32)
    w = settings.SEMANTIC_WEIGHT
    final = w * sem + (1 - w) * lex

    # Bir sahifadan faqat eng yaxshi bo'lak
    best = {}
    for j, i in enumerate(cand):
        key = (int(idx.doc_ids[i]), idx.pages[i])
        if key not in best or final[j] > final[best[key]]:
            best[key] = j
    order = sorted(best.values(), key=lambda j: (-final[j], -cos[cand[j]]))[:top_k]

    titles = dict(Document.objects.filter(id__in={k[0] for k in best}).values_list("id", "title"))
    results = []
    for j in order:
        i = cand[j]
        did = int(idx.doc_ids[i])
        results.append(
            {
                "document_id": did,
                "document": titles.get(did, "?"),
                "page": idx.pages[i],
                "text": idx.texts[i],
                "snippet_html": highlight(idx.texts[i], q_stems),
                "score": round(float(final[j]) * 100, 1),
                "semantic": round(float(sem[j]) * 100, 1),
                "lexical": round(float(lex[j]) * 100, 1),
                "cosine": round(float(cos[i]), 4),
            }
        )
    return {
        "results": results,
        "took_ms": round((time.perf_counter() - t0) * 1000, 1),
        "total_chunks": n,
    }


_TOKEN_RE = re.compile(r"[^\W_]+(?:['ʻʼ‘’`][^\W_]+)*", re.UNICODE)


def highlight(text: str, q_stems) -> str:
    """Parchadagi so'rovga mos so'zlarni <mark> bilan belgilaydi (HTML xavfsiz)."""
    if not q_stems:
        return html.escape(text)
    qs = set(q_stems)
    out, last = [], 0
    for m in _TOKEN_RE.finditer(text):
        out.append(html.escape(text[last : m.start()]))
        word = m.group(0)
        s = stem(to_search_form(word).lower())
        hit = s in qs or any(len(q) >= 4 and (s.startswith(q) or (len(s) >= 4 and q.startswith(s))) for q in qs)
        out.append(f"<mark>{html.escape(word)}</mark>" if hit else html.escape(word))
        last = m.end()
    out.append(html.escape(text[last:]))
    return "".join(out)
