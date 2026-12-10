# Hujjatlardan ma'noviy qidiruv (o'zbek tili)

O'zbek tilidagi PDF kitob va qo'llanmalar ichidan **ma'nosi** bo'yicha qidiradigan Django veb-ilova.
"ish haqi qanday hisoblanadi" deb yozilsa, matnda aynan shu so'zlar bo'lmasa ham, *"oylik maoshni
chiqarish tartibi"* yozilgan sahifa topiladi.

- PDF yuklash (bir nechta, drag & drop), ro'yxat, o'chirish, har bir faylning holati (Navbatda → Ishlanmoqda N% → Tayyor / Xato)
- Markazda qidiruv maydoni, eng yaqin 10 ta natija: **fayl nomi, sahifa raqami, matn parchasi, o'xshashlik foizi** (kamayish tartibida)
- Pullik API kaliti kerak emas — ochiq manbali model (`intfloat/multilingual-e5-base`) serverning o'zida ishlaydi
- Bitta buyruq bilan ishga tushadi: `docker compose up -d --build`

![Bosh sahifa](docs/screenshots/01-bosh-sahifa.png)

---

## 1. Ishga tushirish

### Docker bilan (tavsiya etiladi)

Talab: Docker va Docker Compose. Python, kutubxonalar yoki baza qo'lda o'rnatilmaydi.

```bash
git clone <repo-url> uzsearch && cd uzsearch
docker compose up -d --build
```

Brauzerda: **http://SERVER_IP:8000**

- Birinchi build ~5-10 daqiqa davom etadi: torch (CPU) va model (~1.1 GB) yuklab olinib, image ichiga joylanadi. Keyingi ishga tushirishlarda internet kerak emas.
- Ma'lumotlar (SQLite baza va PDF'lar) `uzsearch_data` volume'da saqlanadi — konteyner qayta yaratilsa ham yo'qolmaydi.
- Internet sekin bo'lsa, kichikroq model (~470 MB, sifati biroz pastroq):
  `EMBEDDING_MODEL=intfloat/multilingual-e5-small docker compose up -d --build`
  (Windows PowerShell: `$env:EMBEDDING_MODEL="intfloat/multilingual-e5-small"; docker compose up -d --build`)
- Port boshqa bo'lsa: `PORT=8080 docker compose up -d --build`
- Loglar: `docker compose logs -f`
- Namunaviy hujjatlarni brauzersiz yuklash: `docker compose exec web python manage.py load_pdfs sample_docs`

Server talabi: 2+ CPU yadro, ~3 GB RAM. GPU kerak emas.

### Docker'siz (ishlab chiqish uchun)

```bash
python3 -m venv venv && source venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver        # yoki: gunicorn config.wsgi -w 1 --threads 8 -b 0.0.0.0:8000
```

Windows (PowerShell) uchun xuddi shu:

```powershell
python -m venv venv
venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python manage.py migrate
venv\Scripts\python manage.py runserver 8000
```

Birinchi ishga tushirishda model HuggingFace'dan avtomatik yuklab olinadi (~1.1 GB); interfeysda
"Qidiruv modeli yuklanmoqda" degan yozuv chiqadi. Yuklash uzilsa, keyingi safar davom ettiriladi.

Skanerlangan PDF'lar uchun ixtiyoriy: `sudo apt install tesseract-ocr tesseract-ocr-uzb tesseract-ocr-uzb-cyrl`.

### Testlar

```bash
EMBEDDING_MODEL=hashing python manage.py test docsearch     # model yuklamasdan, ~1 soniya
```

---

## 2. Tanlangan yondashuv va sabablari

### Umumiy sxema

```
PDF ─► sahifama-sahifa matn (PyMuPDF; matn bo'lmasa — Tesseract OCR)
    ─► tozalash: apostroflarni birxillash, kirill → lotin, bo'g'in ko'chirishni tiklash
    ─► bo'laklash: ~110 so'zlik bo'laklar, 35 so'z ustma-ust, har bo'lak bitta sahifaga tegishli
    ─► har bo'lak uchun 768 o'lchamli vektor (multilingual-e5-base)   +   so'z o'zaklari ro'yxati
    ─► SQLite (Chunk jadvali)

So'rov ─► xuddi shunday tozalash ─► vektor ─► barcha bo'laklar bilan kosinus o'xshashlik (numpy)
       ─► + kalit so'z (o'zak) mosligi ─► gibrid ball ─► har sahifadan eng yaxshisi ─► TOP-10
```

### Nega aynan shunday

| Qaror | Sabab |
|---|---|
| **Semantik qidiruv (embedding)** | Asosiy talab — boshqa so'zlar bilan yozilgan so'rovni topish. Kalit so'z qidiruvi (LIKE, BM25) "ish haqi" va "maosh"ni bog'lay olmaydi; embedding modeli esa ma'noni vektorga aylantiradi va yaqin ma'noli matnlar yaqin vektorlarga ega bo'ladi. |
| **`intfloat/multilingual-e5-base`** | Ochiq (MIT litsenziya), ~100 tilda, jumladan o'zbek tilida o'qitilgan (XLM-RoBERTa asosida), aynan qidiruv (query → passage) vazifasi uchun o'rgatilgan, CPU'da ham tez. Alternativalar: `paraphrase-multilingual-MiniLM` — tezroq, lekin o'zbek tili o'quv to'plamida yo'q; `BAAI/bge-m3` — sifati yuqoriroq bo'lishi mumkin, lekin 2 baravar katta va sekin. Model bitta sozlama bilan almashtiriladi (`EMBEDDING_MODEL`). |
| **Gibrid: semantik + kalit so'z** | Faqat embedding ba'zan aniq atamalar, raqamlar, nomlarni "xiralashtiradi". So'rovdagi so'z matnda aynan uchrasa, bu kuchli signal. Shuning uchun yakuniy ball 80% semantik + 20% kalit so'z. |
| **O'zbek tiliga xos tozalash** | o' / oʻ / o‘ / o` / o’ — bitta belgiga keltiriladi; kirill yozuvidagi hujjat/so'rov lotinga o'giriladi (kirilcha so'rov lotin hujjatni topadi va aksincha); yengil o'zak ajratuvchi qo'shimchalarni kesadi (`hisoblanadi`, `hisoblash`, `hisobini` → `hisob`). |
| **Sahifa ichida bo'laklash, ustma-ust** | Natijada sahifa raqami aniq bo'lishi uchun bo'lak hech qachon ikki sahifaga bo'linmaydi. ~110 so'z — model kontekstiga (512 token) bemalol sig'adi va bitta fikrni qamraydi; ustma-ustlik fikr chegarada bo'linib ketmasligi uchun. Chegara iloji boricha gap oxiriga to'g'rilanadi. |
| **SQLite + numpy, vektor bazasiz** | 7 hujjat × 100 sahifa ≈ 2-3 ming bo'lak. Hammasi bilan kosinusni hisoblash bitta matritsa ko'paytmasi — bir necha millisekund. FAISS/pgvector/Qdrant bu hajmda faqat murakkablik qo'shadi. Vektorlar `BinaryField`da saqlanadi va birinchi qidiruvda xotiraga yuklanadi (keyin keshlanadi). |
| **Fon oqimi (thread), Celery'siz** | 100 sahifalik PDF ~1-2 daqiqa indekslanadi — foydalanuvchi kutib qolmasligi kerak. Lekin bitta server uchun Redis + Celery ortiqcha. Ilova qayta ishga tushsa, tugallanmagan hujjatlar avtomatik qayta navbatga qo'yiladi. |
| **gunicorn: 1 worker, 8 thread** | Model xotirada bir marta (~1 GB) turadi; bir nechta worker har biri o'z nusxasini yuklardi. |
| **Model image ichida** | Ishga tushirishda internet kerak emas, birinchi so'rov tez. |

---

## 3. O'xshashlik foizi qanday hisoblanadi

Har bir bo'lak uchun ikkita ball hisoblanadi:

**1) Semantik ball.** So'rov va bo'lak vektorlari normallashtirilgan, shuning uchun kosinus o'xshashlik
`cos = q · p`. E5 modelida kosinus deyarli hech qachon 0.7 dan pastga tushmaydi (hatto bog'liq bo'lmagan
matnlar uchun ham), shuning uchun xom `cos × 100` foydalanuvchini chalg'itadi (aloqasiz matn ham "75%"
ko'rinadi). Shu sababli u chiziqli kalibrlanadi:

```
semantik = clip( (cos − COS_LOW) / (COS_HIGH − COS_LOW), 0, 1 )      COS_LOW = 0.72, COS_HIGH = 0.90
```

ya'ni `cos ≤ 0.72` → 0% (aloqasiz), `cos ≥ 0.90` → 100% (deyarli bir xil ma'no).

**2) Kalit so'z balli** — so'rovdagi muhim so'zlarning qancha qismi bo'lakda uchraydi:

```
kalit = Σ (idf(s) × moslik(s)) / Σ idf(s)       s — so'rovdagi so'z o'zaklari
moslik = 1 (o'zak aynan bor), 0.7 (prefiks mos: "hisob" ~ "hisobchi"), 0 (yo'q)
idf(s) = ln(1 + N / (1 + df(s)))                 kam uchraydigan so'z muhimroq
```

To'xtash so'zlari (`va`, `qanday`, `uchun`, ...) hisobga olinmaydi; hujjatlarda umuman uchramaydigan
so'zlar ham hisobga olinmaydi — aks holda sinonim bilan yozilgan so'rov nohaq jazolanadi.

**3) Yakuniy foiz:**

```
o'xshashlik = 100 × ( 0.8 × semantik + 0.2 × kalit )
```

Natijalar shu foiz bo'yicha kamayish tartibida chiqadi; bitta sahifadan faqat eng yaxshi bo'lak olinadi,
shunda 10 ta natija 10 xil joyni ko'rsatadi. Har bir natija ostida tarkibiy qismlar ham ko'rsatiladi
(*ma'no yaqinligi · kalit so'zlar · kosinus*) — foiz qayerdan kelganini tushuntirish oson.

`COS_LOW`, `COS_HIGH`, `SEMANTIC_WEIGHT` muhit o'zgaruvchilari orqali o'zgartiriladi. Ularni o'z
hujjatlaringizga moslash uchun `python manage.py demo_queries` 1-o'rindagi va 4-10-o'rindagi natijalar
kosinuslarining o'rtachasini chiqaradi.

---

## 4. Sinov natijalari

Sinov uchun `sample_docs/` papkasidagi 4 ta o'zbekcha PDF ishlatildi (20 sahifa; biri **kirill**
yozuvida). Har bir bo'lim alohida sahifada — to'g'ri sahifa topilganini tekshirish oson.
Natijalarni qayta hosil qilish:

```bash
docker compose exec web python manage.py load_pdfs sample_docs
docker compose exec web python manage.py demo_queries --top 3
```

So'rovlar ataylab hujjatdagidan **boshqa so'zlar** bilan tuzilgan:

| # | So'rov | Kutilgan joy | Hujjatdagi so'zlar |
|---|---|---|---|
| 1 | ish haqi qanday hisoblanadi | Mehnat…, 3-sahifa | "oylik maoshni chiqarish tartibi", "daromadi … aniqlanadi" |
| 2 | dam olishga necha kun beriladi | Mehnat…, 4-sahifa | "yillik mehnat ta'tili", "yigirma bir kalendar kun" |
| 3 | kasal bo'lib qolsam pul to'lanadimi | Mehnat…, 5-sahifa | "betob bo'lib", "mehnatga layoqatsizlik nafaqasi" |
| 4 | begona odam akkauntimga kira olmasligi uchun nima qilish kerak | Axborot…, 2-sahifa | "ikki bosqichli tasdiqlash", "begona shaxs profilingizga kira olmaydi" |
| 5 | qand ko'p yeyishning zarari (lotin so'rov) | Sog'lom… (**kirill**), 2-sahifa | "Шакар ва ширинликлар", "ҳаддан ташқари кўп ейиш" |
| 6 | yakka tadbirkor qanday soliq to'laydi | Kichik biznes…, 2-sahifa | "aylanmadan olinadigan soddalashtirilgan soliq" |
| 7 | ишдан ҳайдаш (kirill so'rov) | Mehnat…, 6-sahifa | "mehnat shartnomasini bekor qilish" |
| 8 | kredit olish uchun nima kerak | Kichik biznes…, 4-sahifa | "bank … biznes-reja, garov yoki kafillik … so'raydi" |

### Olingan natijalar

<!-- `python manage.py demo_queries --top 3` chiqishini shu yerga qo'ying -->
_(natijalar jadvali)_

### Skrinshotlar

| | |
|---|---|
| ![1](docs/screenshots/q1.png) | ![2](docs/screenshots/q2.png) |
| ![3](docs/screenshots/q3.png) | ![4](docs/screenshots/q4.png) |
| ![5](docs/screenshots/q5.png) | ![7](docs/screenshots/q7.png) |

### Tezlik (yuklama sinovi)

Topshiriqdagi eng katta hajm — 7 ta hujjat × 100 sahifa (≈3500 bo'lak) bilan o'lchandi: vektorlar
ustida qidiruv + kalit so'z balli + saralash **10–75 ms** (birinchi so'rovda indeks xotiraga yuklanadi).
Bunga so'rovni model orqali vektorga aylantirish qo'shiladi (CPU'da odatda bir necha o'n ms).
Indekslash vaqtining asosiy qismi — bo'laklarni vektorga aylantirish; u CPU quvvatiga bog'liq.

---

## 5. Qaysi holatlarda yaxshi ishlamaydi va qanday yaxshilash mumkin

| Muammo | Nima uchun | Yechim |
|---|---|---|
| **Juda qisqa so'rov** (1 so'z, masalan "soliq") | Bitta so'z vektori kontekstsiz, foiz pastroq chiqadi; natijalar to'g'ri bo'lsa ham "ishonch" past ko'rinadi | Kalit so'z og'irligini qisqa so'rovlarda oshirish (dinamik `SEMANTIC_WEIGHT`) |
| **O'zbek tili modelda kam vakillangan** | E5 o'quv ma'lumotlarida o'zbek matni ingliz/rus tiliga qaraganda ancha kam; tor sohaviy atamalar (huquq, tibbiyot) yomonroq tushuniladi | `BAAI/bge-m3`ni sinab ko'rish; o'z hujjatlaridan (savol, javob-parcha) juftliklar yig'ib modelni fine-tune qilish |
| **Qayta saralash yo'q** | Bi-encoder so'rov va parchani alohida kodlaydi — nozik farqlarni o'tkazib yuborishi mumkin | TOP-30 ni cross-encoder (masalan, `BAAI/bge-reranker-v2-m3`) bilan qayta saralash: sifat oshadi, lekin har bir so'rov CPU'da ~1-2 s ga sekinlashadi |
| **O'zak ajratuvchi oddiy** | Qoidaga asoslangan: ba'zan ortiqcha kesadi ("haqidagi" → "haq" va "haqi" mos tushadi) yoki kesmaydi | Morfologik tahlilchi (masalan, Apertium uzb) yoki kalit so'z qismini embedding bilan almashtirish |
| **Jadvallar, ikki ustunli sahifalar, sarlavha/kolontitullar** | PDF'dan matn qatorma-qator olinadi, jadval katakchalari aralashib ketadi; har sahifadagi kolontitul shovqin qo'shadi | Layout-aware ajratish (`pymupdf4llm`, `unstructured`), takrorlanuvchi kolontitullarni olib tashlash |
| **Skanerlangan PDF sifati** | OCR (Tesseract `uzb`) xira skanlarda xato qiladi, `o'`/`g'` ko'pincha noto'g'ri taniladi; OCR sekin (~3-5 s/sahifa) | Skanni oldindan ishlov berish (kontrast, burchakni to'g'rilash), kuchliroq OCR modeli |
| **Foiz — kalibrlangan, lekin ehtimollik emas** | `COS_LOW/HIGH` chegaralari tajribaviy tanlangan; boshqa model yoki boshqa turdagi hujjatlarda foizlar siljishi mumkin | O'z hujjatlarida `demo_queries` bilan chegaralarni qayta tanlash; yoki cross-encoder ballini (sigmoid) foiz sifatida ishlatish |
| **Juda katta hajm** (yuzlab hujjat, 100 ming+ bo'lak) | Hammasi xotirada, chiziqli qidiruv | `pgvector`/`FAISS (HNSW)`, indekslashni Celery'ga ko'chirish |
| **Sinonim bilan, lekin boshqa tilda** | Masalan, ruscha so'rov — model qisman tushunadi, kalit so'z qismi ishlamaydi | Ko'p tilli model shundoq ham yordam beradi; kerak bo'lsa so'rovni tarjima qilish |

---

## 6. Qo'shimcha imkoniyatlar

- **Kirill yozuvi**: kirilcha hujjat va so'rovlar to'liq qo'llab-quvvatlanadi (avtomatik transliteratsiya).
- **OCR**: matni yo'q (skanerlangan) sahifalar Tesseract (`uzb` + `uzb_cyrl`) bilan o'qiladi; qaysi sahifalar OCR qilingani ko'rsatiladi.
- **Mos so'zlarni ajratib ko'rsatish** parcha ichida (`<mark>`), so'z shakllari hisobga olinadi.
- **"PDF'da ochish"** — natija bosilganda hujjat aynan o'sha sahifada ochiladi (`#page=N`).
- **Hujjat bo'yicha filtr** — faqat tanlangan fayl ichidan qidirish.
- **Takroriy fayllarni aniqlash** (SHA-256) va noto'g'ri fayllarni rad etish (PDF sarlavhasi tekshiriladi).
  Xato bilan tugagan faylni qayta yuklash uni qayta indekslaydi.
- **Model holati** interfeysda ko'rinadi (yuklanmoqda / xato); model fon oqimida oldindan yuklanadi, birinchi qidiruv kutib qolmaydi.
- **Indekslash jarayoni foizda** ko'rinadi, sahifa avtomatik yangilanadi; xato bo'lsa sababi yoziladi.
- **Foiz tarkibi**: har natijada semantik ball, kalit so'z balli va xom kosinus ko'rsatiladi.
- **So'rov URL'da** saqlanadi (`?q=...`) — natijani havola sifatida ulashish mumkin.
- **Buyruqlar**: `load_pdfs <papka>`, `reindex` (model almashtirilganda), `demo_queries`.
- **Testlar**: normallashtirish, transliteratsiya, o'zak, bo'laklash, yuklash → indekslash → qidiruv → o'chirish.

## 7. CI/CD (GitHub Actions)

**CI** — `.github/workflows/ci.yml`, har bir push va pull request'da:
1. **Lint** — `ruff check` (sozlamalari `pyproject.toml`'da);
2. **Django tekshiruvlari** — `manage.py check` va migratsiyalar unutilmaganini tekshirish (`makemigrations --check`);
3. **Testlar** — Python 3.10 va 3.12'da (modelsiz `hashing` rejimida, bir necha soniya);
4. **Docker** — image quriladi, konteyner ishga tushiriladi va `scripts/smoke_test.sh` haqiqiy HTTP so'rovlar bilan
   tekshiradi: sahifa ochiladi → PDF yuklanadi → "Tayyor" bo'ladi → qidiruv natijalari to'g'ri tartibda qaytadi.
   So'ng testlar konteyner ichida ham ishga tushiriladi.

**CD** — `.github/workflows/cd.yml`, versiya tegi qo'yilganda (`git tag v1.0.0 && git push --tags`):
1. To'liq image (model ichida) quriladi va **GitHub Container Registry**'ga nashr qilinadi:
   `ghcr.io/<foydalanuvchi>/<repo>:1.0.0` va `:latest`. Serverda build qilmasdan ishga tushirish:
   `docker run -d -p 8000:8000 -v uzsearch_data:/data ghcr.io/<foydalanuvchi>/<repo>:latest`
2. **Ixtiyoriy avtomatik o'rnatish**: repozitoriya sozlamalarida `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`
   (va ixtiyoriy `DEPLOY_PATH`) secret'lari qo'shilsa, server SSH orqali yangi versiyaga o'tkaziladi
   (`git checkout <teg>` + `docker compose up -d --build`). Secret'lar bo'lmasa, bu qadam o'tkazib yuboriladi.

Tutun testini qo'lda ham ishlatish mumkin: `scripts/smoke_test.sh http://localhost:8000`

## 8. API

| Metod | URL | Tavsif |
|---|---|---|
| GET | `/api/documents/` | hujjatlar ro'yxati va holati |
| POST | `/api/documents/upload/` | `files` (multipart, bir nechta) |
| POST | `/api/documents/<id>/delete/` | o'chirish |
| GET | `/api/search/?q=...&doc=<id>&k=10` | qidiruv |
| GET | `/documents/<id>/file/` | asl PDF |

## 9. Sozlamalar (muhit o'zgaruvchilari)

| O'zgaruvchi | Standart | Tavsif |
|---|---|---|
| `EMBEDDING_MODEL` | `intfloat/multilingual-e5-base` | Docker'da build argumenti sifatida o'zgartiring; `hashing` — modelsiz test rejimi |
| `SEMANTIC_WEIGHT` | `0.8` | yakuniy ballda semantik qismning ulushi |
| `COS_LOW` / `COS_HIGH` | `0.72` / `0.90` | kosinusni foizga kalibrlash chegaralari |
| `CHUNK_WORDS` / `CHUNK_OVERLAP` | `110` / `35` | bo'lak hajmi (o'zgartirilgach `reindex`) |
| `TOP_K` | `10` | natijalar soni |
| `OCR_ENABLED` / `OCR_LANGS` | `1` / `uzb+uzb_cyrl` | OCR |
| `MAX_UPLOAD_MB` | `100` | bitta fayl chegarasi |
| `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` | | xavfsizlik (domen orqali ochilsa `CSRF_TRUSTED_ORIGINS=https://domen.uz`) |

## 10. Loyiha tuzilmasi

```
config/                 Django sozlamalari
docsearch/
  text.py               normallashtirish, kirill→lotin, o'zak, bo'laklash
  pdf.py                PDF'dan matn + OCR
  embeddings.py         model (singleton), so'rov vektorlari keshi
  indexer.py            fon oqimida indekslash, holat/foiz
  search.py             gibrid qidiruv, foiz, ajratib ko'rsatish
  views.py, urls.py     sahifa va JSON API
  templates/            interfeys (bitta sahifa, oddiy JS)
  management/commands/ load_pdfs, reindex, demo_queries
  tests.py
.github/workflows/      ci.yml (lint, testlar, Docker tutun testi), cd.yml (ghcr.io'ga nashr, deploy)
scripts/smoke_test.sh   ishlab turgan ilovani uchidan-uchigacha tekshirish
sample_docs/            sinov PDF'lari;  tools/make_sample_pdfs.py — ularni yaratuvchi skript
Dockerfile, docker-compose.yml
```
