"""Sinov so'rovlarini bajaradi va natijalarni Markdown jadval ko'rinishida chiqaradi
(README uchun). Shuningdek, kosinus qiymatlari taqsimotini ko'rsatadi — COS_LOW /
COS_HIGH kalibrlash chegaralarini tanlashga yordam beradi.

    python manage.py demo_queries                      # standart so'rovlar
    python manage.py demo_queries -q "so'rov 1" -q "so'rov 2" --top 5 --out natijalar.md
"""
import numpy as np
from django.core.management.base import BaseCommand

from docsearch import search

DEFAULT_QUERIES = [
    "ish haqi qanday hisoblanadi",
    "dam olishga necha kun beriladi",
    "kasal bo'lib qolsam pul to'lanadimi",
    "begona odam akkauntimga kira olmasligi uchun nima qilish kerak",
    "qand ko'p yeyishning zarari",
    "yakka tadbirkor qanday soliq to'laydi",
    "ишдан ҳайдаш",
    "kredit olish uchun nima kerak",
]


class Command(BaseCommand):
    help = "Sinov so'rovlari natijalarini Markdown ko'rinishida chiqaradi"

    def add_arguments(self, parser):
        parser.add_argument("-q", "--query", action="append", dest="queries")
        parser.add_argument("--top", type=int, default=3)
        parser.add_argument("--out", default="")

    def handle(self, queries=None, top=3, out="", **opts):
        queries = queries or DEFAULT_QUERIES
        lines = []
        top1, rest = [], []
        for q in queries:
            data = search.search(q, top_k=10)
            res = data["results"]
            lines.append(f"\n**So'rov:** `{q}`  ({data['took_ms']} ms)\n")
            lines.append("| # | Fayl | Sahifa | O'xshashlik | Parcha |")
            lines.append("|---|---|---|---|---|")
            for i, r in enumerate(res[:top], 1):
                snippet = r["text"].replace("\n", " ").replace("|", "/")[:140]
                lines.append(f"| {i} | {r['document']} | {r['page']} | {r['score']:.0f}% | {snippet}… |")
            if res:
                top1.append(res[0]["cosine"])
                rest += [r["cosine"] for r in res[3:]]
        if top1:
            lines.append(
                f"\nKosinus: 1-o'rindagilar o'rtachasi = {np.mean(top1):.3f}, "
                f"4-10 o'rindagilar o'rtachasi = {np.mean(rest) if rest else 0:.3f}"
            )
        text = "\n".join(lines)
        self.stdout.write(text)
        if out:
            with open(out, "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
            self.stdout.write(self.style.SUCCESS(f"\nYozildi: {out}"))
