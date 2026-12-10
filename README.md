# Hujjatlardan ma'noviy qidiruv (o'zbek tili)

O'zbek tilidagi PDF hujjatlar ichidan **ma'nosi** bo'yicha qidiradigan Django veb-ilova.
Masalan, "ish haqi qanday hisoblanadi" deb yozilsa, matnda aynan shu so'zlar bo'lmasa ham,
*"oylik maoshni chiqarish tartibi"* yozilgan sahifa topiladi.

- PDF yuklash, ro'yxat, o'chirish va har bir faylning holati (Navbatda → Ishlanmoqda → Tayyor / Xato)
- Eng yaqin 10 ta natija: fayl nomi, sahifa raqami, matn parchasi, o'xshashlik foizi
- Pullik API kaliti kerak emas — ochiq manbali model serverning o'zida ishlaydi

![Bosh sahifa](docs/screenshots/01-bosh-sahifa.png)

---

## 1. Ishga tushirish

**Docker bilan** (Python va kutubxonalarni o'rnatish shart emas):

```bash
git clone https://github.com/Asadbek0106/search.git
cd search
docker compose up -d --build
```

Brauzerda: **http://SERVER_IP:8000**

- Birinchi build 5–10 daqiqa oladi: kutubxonalar va model (~1.1 GB) yuklab olinadi. Keyingi ishga tushirishlarda internet kerak emas.
- Yuklangan fayllar va baza `uzsearch_data` volume'da saqlanadi.
- Namunaviy hujjatlarni yuklash: `docker compose exec web python manage.py load_pdfs sample_docs`
- Internet sekin bo'lsa, kichikroq model (~470 MB): `EMBEDDING_MODEL=intfloat/multilingual-e5-small docker compose up -d --build`

**Docker'siz:**

```bash
python -m venv venv
venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu
venv/bin/pip install -r requirements.txt
venv/bin/python manage.py migrate
venv/bin/python manage.py runserver
```

(Windows'da `venv/bin/` o'rniga `venv\Scripts\`.)

**Testlar:** `EMBEDDING_MODEL=hashing python manage.py test docsearch`

---

## 2. Yondashuv va nima uchun

### Qanday ishlaydi

```
PDF yuklanganda (fonda, bir marta):
  sahifalardan matn olish → ~110 so'zlik bo'laklarga ajratish → har bir bo'lakni vektorga aylantirish → bazaga saqlash

Qidiruvda:
  so'rovni vektorga aylantirish → barcha bo'laklar bilan solishtirish → eng yaqin 10 tasini chiqarish
```

**Vektor (embedding)** — matnning ma'nosini ifodalovchi sonlar ro'yxati. Ma'nosi yaqin matnlarning vektorlari
ham yaqin bo'ladi, shuning uchun "maosh" va "ish haqi" bir-birini topadi, garchi so'zlar har xil bo'lsa ham.

### Asosiy qarorlar

| Qaror | Nima uchun |
|---|---|
| **Model: `intfloat/multilingual-e5-base`** | Ochiq manbali, o'zbek tilini ham biladi, aynan qidiruv uchun o'rgatilgan, CPU'da ishlaydi. |
| **Gibrid qidiruv: ma'no + kalit so'z** | Model ma'noni yaxshi tushunadi, lekin aniq atamalarni ba'zan o'tkazib yuboradi. So'rovdagi so'z matnda aynan bo'lsa, bu qo'shimcha ishonch beradi. |
| **O'zbek tiliga moslash** | Apostroflar (o', oʻ, o‘) bir xil qilinadi; kirill yozuvi lotinga o'giriladi (kirilcha so'rov lotin hujjatni topadi va aksincha); so'z qo'shimchalari kesiladi ("hisoblanadi", "hisoblash" → "hisob"). |
| **Bo'laklar sahifa ichida** | Natijada sahifa raqami aniq bo'lishi uchun bo'lak ikki sahifaga bo'linmaydi. |
| **SQLite + numpy** | 7 ta hujjat × 100 sahifa ≈ 3500 bo'lak — bu kichik hajm. Alohida baza serveri yoki vektor bazasi shart emas, solishtirish bir necha millisekund. |
| **Indekslash fonda** | Katta PDF bir necha daqiqa ishlanadi — foydalanuvchi kutib qolmaydi, holati ekranda ko'rinadi. |

---

## 3. O'xshashlik foizi qanday hisoblanadi

Har bir natija uchun ikkita ball olinadi:

1. **Ma'no yaqinligi** — so'rov va parcha vektorlari orasidagi kosinus o'xshashlik.
   Bu modelda hatto aloqasiz matnlar ham taxminan 0.7 atrofida chiqadi, shuning uchun
   0.72 → 0%, 0.90 → 100% qilib cho'ziladi. Aks holda aloqasiz matn ham "75%" ko'rinib qolardi.
2. **Kalit so'z mosligi** — so'rovdagi muhim so'zlarning necha foizi parchada uchraydi
   (kam uchraydigan so'zlar muhimroq hisoblanadi).

```
O'xshashlik = 80% × ma'no yaqinligi + 20% × kalit so'z mosligi
```

Natijalar shu foiz bo'yicha kamayish tartibida chiqadi. Bitta sahifadan faqat eng yaxshi parcha olinadi,
shunda 10 ta natija 10 xil joyni ko'rsatadi. Har bir natija ostida ikkala ball alohida ham ko'rsatiladi.

---

## 4. Sinov natijalari

Sinov uchun `sample_docs/` papkasidagi 4 ta o'zbekcha PDF ishlatildi (biri **kirill** yozuvida).
So'rovlar ataylab hujjatdagidan **boshqa so'zlar** bilan yozilgan:

| # | So'rov | Kutilgan joy | Hujjatdagi so'zlar | Natija |
|---|---|---|---|---|
| 1 | ish haqi qanday hisoblanadi | Mehnat…, 3-sahifa | "oylik maoshni chiqarish tartibi" | 3-o'rin (55%) ⚠️ |
| 2 | dam olishga necha kun beriladi | Mehnat…, 4-sahifa | "yillik mehnat ta'tili", "yigirma bir kalendar kun" | 2-o'rin (59%); 1-o'rinda "Ish vaqti va dam olish" — u ham mos ✅ |
| 3 | kasal bo'lib qolsam pul to'lanadimi | Mehnat…, 5-sahifa | "betob bo'lib", "mehnatga layoqatsizlik nafaqasi" | 2-o'rin (32%, 1-o'rindan 2% farq) ⚠️ |
| 4 | begona odam akkauntimga kira olmasligi uchun nima qilish kerak | Axborot…, 2-sahifa | "ikki bosqichli tasdiqlash" | **1-o'rin** (52%) ✅ |
| 5 | qand ko'p yeyishning zarari | Sog'lom… (**kirill**), 2-sahifa | "Шакар ва ширинликлар" | **1-o'rin** (59%) ✅ |

Qo'shimcha so'rovlar:

| # | So'rov | Kutilgan joy | Natija |
|---|---|---|---|
| 6 | yakka tadbirkor qanday soliq to'laydi | Kichik biznes…, 2-sahifa | **1-o'rin** (58%) ✅ |
| 7 | ишдан ҳайдаш (kirill so'rov) | Mehnat…, 6-sahifa ("shartnomani bekor qilish") | birinchi uchtalikda yo'q ❌ |
| 8 | kredit olish uchun nima kerak | Kichik biznes…, 4-sahifa | **1-o'rin** (64%) ✅ |

**Xulosa:** 8 ta so'rovdan 4 tasida kutilgan sahifa 1-o'rinda, 7 tasida birinchi uchtalikda.
Model: `intfloat/multilingual-e5-base`, Docker'da, CPU. Qidiruv vaqti 55–240 ms
(birinchi so'rovda model xotiraga yuklangani uchun ~10 s).

**Xatolar tahlili:**
- **1-so'rov:** model kerakli sahifaga (kosinus 0.800) qo'shni sahifalardan (0.829, 0.824) pastroq baho berdi —
  "ish haqi" va "maosh" bir xil ma'no ekanini yaxshi ilg'amadi. Kalit so'z qismi bu sahifaga 100% berib,
  uni 3-o'ringa ko'tardi.
- **3-so'rov:** "kasal" va "betob" sinonimligi kuchsiz tanildi; 1- va 2-o'rin orasidagi farq atigi 2%.
- **7-so'rov:** "ҳайдаш" so'zi ikki ma'noli — kalit so'z qismi uni "велосипед **ҳайдаш**" bilan moslab,
  jismoniy faollik sahifasini 1-o'ringa chiqardi. Hujjatda esa ishdan bo'shatish boshqa so'zlar bilan yozilgan.
- **Ijobiy misol:** "suv" (lotin) so'rovida model kirillcha "Сув ичиш тартиби" sahifasini Wi-Fi sahifasidan
  pastroq baholadi (0.762 va 0.767), lekin transliteratsiya + kalit so'z mosligi uni 1-o'ringa chiqardi.

Og'irlik (80/20) shu natijalarga qarab o'zgartirilmadi: kalit so'z ulushini oshirish 1-so'rovni yaxshilaydi,
lekin 7-so'rovni yomonlashtiradi — bir nechta sinov so'rovlariga moslab sozlash boshqa hujjatlarda natija bermaydi.

Natijalarni qayta olish:

```bash
docker compose exec web python manage.py load_pdfs sample_docs
docker compose exec web python manage.py demo_queries --top 3
```

### Skrinshotlar

Hujjatlar yuklangan va tayyor holat (model: e5-base):

![Hujjatlar tayyor](docs/screenshots/01-bosh-sahifa.png)

**1. "ish haqi qanday hisoblanadi"** — 1–2-o'rinlarda qo'shni sahifalar; har natija ostida ma'no va kalit so'z ballari:

![ish haqi](docs/screenshots/q1-ish-haqi.png)

…kerakli "Oylik maoshni chiqarish tartibi" sahifasi 3-o'rinda (kalit so'zlar: 100%, ma'no: 44%):

![ish haqi davomi](docs/screenshots/q1-ish-haqi-davomi.png)

**2. "dam olish kunlari"** — "Ish vaqti va dam olish" 1-o'rinda, so'z shakllari ("kunlik", "kunlar", "olishga") ajratib ko'rsatilgan:

![dam olish](docs/screenshots/q2-dam-olish-kunlari.png)

**3. "parolni qanday himoya qilish"** — hujjatda "parol" emas, "maxfiy so'z" deb yozilgan, lekin ikkala tegishli sahifa ham 1–2-o'rinda:

![parol](docs/screenshots/q3-parol-himoya.png)

**4. "suv" (lotin so'rov → kirill hujjat)** — "Сув ичиш тартиби" sahifasi 1-o'rinda:

![suv](docs/screenshots/q4-suv-kirill.png)

**5. Bitta hujjat ichidan qidirish** ("Qayerdan" filtri):

![filtr](docs/screenshots/q5-hujjat-filtri.png)

---

## 5. Qaysi holatlarda yaxshi ishlamaydi va qanday yaxshilash mumkin

| Muammo | Yaxshilash |
|---|---|
| Model o'zbek tilini ingliz tilidek yaxshi bilmaydi, ayniqsa tor sohaviy atamalarni | Kuchliroq model (`BAAI/bge-m3`) yoki modelni o'z hujjatlarida qo'shimcha o'qitish |
| Juda qisqa so'rov (bitta so'z) — foiz past chiqadi | Qisqa so'rovlarda kalit so'z ulushini oshirish |
| Natijalarni qayta saralash yo'q | Eng yaxshi 30 tasini aniqroq model (reranker) bilan qayta tartiblash |
| So'z qo'shimchalarini kesish oddiy qoidalarga asoslangan, ba'zan adashadi | To'liq morfologik tahlilchi |
| Ko'p ma'noli so'zlar: "ishdan **haydash**" va "velosiped **haydash**" kalit so'z bo'yicha bir xil (7-so'rov) | Reranker yoki kalit so'z mosligini faqat ma'nosi yaqin parchalarda hisobga olish |
| Jadvallar va ikki ustunli sahifalar aralash o'qiladi | Sahifa tuzilishini tushunadigan PDF o'quvchi |
| Skanerlangan PDF'larda OCR xato qilishi mumkin (ayniqsa o' va g') | Skan sifatini oldindan yaxshilash |
| Juda ko'p hujjat (minglab) bo'lsa hammasi xotirada | Vektor bazasi (pgvector, FAISS) |

---

## 6. Qo'shimcha imkoniyatlar

- **Kirill yozuvi** — kirilcha hujjat va so'rovlar ishlaydi
- **OCR** — skanerlangan (matnsiz) sahifalar Tesseract bilan o'qiladi (Docker'da o'rnatilgan)
- **Mos so'zlar sariq rangda** ajratib ko'rsatiladi
- **"PDF'da ochish"** — hujjat aynan topilgan sahifada ochiladi
- **Hujjat bo'yicha filtr** — faqat bitta fayl ichidan qidirish
- **Takroriy faylni aniqlash** va PDF bo'lmagan fayllarni rad etish
- **Testlar** va **GitHub Actions CI/CD** (har push'da testlar va Docker tekshiruvi)
