#!/usr/bin/env bash
# Ishlab turgan ilovaga qarshi tutun testi (smoke test): sahifa ochiladimi,
# PDF yuklanib "Tayyor" bo'ladimi, qidiruv natija qaytaradimi.
# Ishlatish: scripts/smoke_test.sh http://localhost:8000 sample_docs/Mehnat_munosabatlari_qollanma.pdf
set -euo pipefail
BASE="${1:-http://localhost:8000}"
PDF="${2:-sample_docs/Mehnat_munosabatlari_qollanma.pdf}"
JAR="$(mktemp)"

echo "1) Sahifa ochilishini kutish: $BASE"
for i in $(seq 1 60); do
  if curl -fs -c "$JAR" "$BASE/" -o /dev/null; then break; fi
  [ "$i" = 60 ] && { echo "Ilova ishga tushmadi"; exit 1; }
  sleep 2
done
TOKEN="$(awk '/csrftoken/ {print $7}' "$JAR")"

echo "2) PDF yuklash: $PDF"
curl -fsS -b "$JAR" -H "X-CSRFToken: $TOKEN" -H "Referer: $BASE/" -F "files=@$PDF" "$BASE/api/documents/upload/" >/dev/null

echo "3) Indekslash tugashini kutish"
for i in $(seq 1 90); do
  STATUS="$(curl -fsS "$BASE/api/documents/" | python3 -c 'import json,sys; d=json.load(sys.stdin)["documents"]; print(d[0]["status"] if d else "none")')"
  echo "   holat: $STATUS"
  [ "$STATUS" = "ready" ] && break
  [ "$STATUS" = "failed" ] && { echo "Indekslash xato bilan tugadi"; exit 1; }
  [ "$i" = 90 ] && { echo "Indekslash juda uzoq davom etdi"; exit 1; }
  sleep 2
done

echo "4) Qidiruv"
curl -fsS -G "$BASE/api/search/" --data-urlencode "q=maoshni hisoblash" | python3 -c '
import json, sys
r = json.load(sys.stdin)["results"]
assert r, "natija yo`q"
scores = [x["score"] for x in r]
assert scores == sorted(scores, reverse=True), "foizlar kamayish tartibida emas"
assert all(k in r[0] for k in ("document", "page", "text", "score")), "maydonlar yetishmaydi"
print("   natijalar:", len(r), "| 1-o`rin:", r[0]["document"], r[0]["page"], "-sahifa,", r[0]["score"], "%")
'
rm -f "$JAR"
echo "Tutun testi muvaffaqiyatli o'tdi ✔"
