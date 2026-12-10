"""Sinov uchun o'zbek tilidagi namunaviy PDF'larni yaratadi (sample_docs/).

Matnlar sinov maqsadida yozilgan, rasmiy hujjat emas. Har bir bo'lim alohida
sahifada, shuning uchun qidiruv natijasidagi sahifa raqamini tekshirish oson.
Bitta hujjat ataylab kirill yozuvida — transliteratsiyani sinash uchun.

Ishga tushirish:  pip install reportlab && python tools/make_sample_pdfs.py
"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
OUT = Path(__file__).resolve().parent.parent / "sample_docs"

DOCS = {
    "Mehnat_munosabatlari_qollanma.pdf": (
        "Mehnat munosabatlari bo‘yicha amaliy qo‘llanma",
        [
            ("1. Ishga qabul qilish",
             "Xodimni ishga olishda u bilan yozma ravishda mehnat shartnomasi tuziladi. Shartnomada lavozim, "
             "ish joyi, ish boshlanadigan sana, sinov muddati va oylik maosh miqdori ko‘rsatiladi. Ishga kirayotgan "
             "shaxs pasport, mehnat daftarchasi yoki elektron mehnat daftaridagi ma’lumotlar, ma’lumoti haqidagi "
             "hujjatni taqdim etadi. Sinov muddati odatda uch oydan oshmaydi. Sinov davrida ham xodim boshqa "
             "xodimlar bilan teng huquqlarga ega bo‘ladi. Shartnomaning bir nusxasi xodimga topshiriladi."),
            ("2. Ish vaqti va dam olish",
             "Haftalik ish vaqtining odatiy davomiyligi qirq soatdan oshmasligi lozim. Besh kunlik ish haftasida "
             "xodim shanba va yakshanba kunlari dam oladi, olti kunlik haftada esa bitta umumiy dam olish kuni "
             "bo‘ladi. Kun davomida ovqatlanish va hordiq chiqarish uchun tanaffus beriladi, bu vaqt ish vaqtiga "
             "kiritilmaydi. Belgilangan vaqtdan tashqari ishlash faqat xodimning roziligi bilan amalga oshiriladi "
             "va oshirilgan miqdorda haq to‘lanadi. Bayram kunlari ishga jalb qilingan xodimga kamida ikki "
             "baravar miqdorda haq to‘lanadi yoki boshqa dam olish kuni beriladi."),
            ("3. Oylik maoshni chiqarish tartibi",
             "Xodimning oylik daromadi uning lavozim okladi va haqiqatda ishlagan kunlari asosida aniqlanadi. "
             "Buning uchun oklad oydagi ish kunlari soniga bo‘linadi va ishlangan kunlar soniga ko‘paytiriladi. "
             "Olingan summaga ustamalar, mukofot pullari va qo‘shimcha ishlar uchun haq qo‘shiladi. So‘ngra "
             "jismoniy shaxslardan olinadigan daromad solig‘i ushlab qolinadi va qolgan summa xodimning bank "
             "kartasiga o‘tkaziladi. Buxgalteriya har oy xodimga hisob varaqasini beradi, unda barcha qo‘shilgan "
             "va ushlangan summalar alohida yoziladi. To‘lov oyiga kamida ikki marta amalga oshiriladi."),
            ("4. Yillik mehnat ta’tili",
             "Har bir xodim har yili haq to‘lanadigan asosiy ta’tilga chiqish huquqiga ega. Uning muddati kamida "
             "yigirma bir kalendar kunni tashkil qiladi. Og‘ir va zararli sharoitda ishlovchilar, nogironligi bor "
             "shaxslar hamda o‘n sakkiz yoshga to‘lmaganlar uchun qo‘shimcha kunlar beriladi. Ta’tilga chiqish "
             "navbati jadval asosida belgilanadi va xodimga oldindan ma’lum qilinadi. Ta’til puli xodim dam "
             "olishga ketishidan oldin to‘lanadi. Ishdan bo‘shayotganda foydalanilmagan kunlar uchun pul "
             "kompensatsiyasi beriladi."),
            ("5. Vaqtincha mehnatga layoqatsizlik nafaqasi",
             "Agar xodim betob bo‘lib, shifokor unga mehnatga layoqatsizlik varaqasini bersa, ishga chiqa olmagan "
             "kunlari uchun nafaqa oladi. Nafaqa miqdori xodimning umumiy ish stajiga bog‘liq: staj qancha uzoq "
             "bo‘lsa, o‘rtacha oylik daromadning shuncha katta qismi to‘lanadi. Varaqa ishga qaytgan kuni "
             "kadrlar bo‘limiga topshiriladi. Oila a’zosini, masalan, kichik farzandini parvarish qilish uchun "
             "ham shunday varaqa berilishi mumkin. Ishlab chiqarishda jarohat olgan xodimga nafaqa to‘liq "
             "miqdorda to‘lanadi."),
            ("6. Mehnat shartnomasini bekor qilish",
             "Shartnoma tomonlarning kelishuvi, xodimning o‘z xohishi yoki ish beruvchining tashabbusi bilan "
             "to‘xtatilishi mumkin. O‘z xohishi bilan ketmoqchi bo‘lgan xodim bu haqda ikki hafta oldin yozma "
             "ariza beradi. Ish beruvchi esa faqat qonunda sanab o‘tilgan asoslar bo‘yicha, masalan, xodimlar "
             "sonining qisqarishi yoki mehnat intizomini bir necha bor qo‘pol buzganligi uchun shartnomani "
             "bekor qila oladi. Bunday holatda xodim oldindan ogohlantiriladi va unga ishdan chiqish nafaqasi "
             "to‘lanadi. Noqonuniy ravishda ishdan chiqarilgan shaxs sudga murojaat qilib, ishga tiklanishni "
             "talab qilishi mumkin."),
        ],
    ),
    "Axborot_xavfsizligi_asoslari.pdf": (
        "Axborot xavfsizligi asoslari: foydalanuvchi uchun qo‘llanma",
        [
            ("1. Kuchli maxfiy so‘z tanlash",
             "Hisobingizga kirish uchun ishlatiladigan maxfiy so‘z kamida o‘n ikki belgidan iborat bo‘lishi, "
             "unda katta va kichik harflar, raqamlar hamda maxsus belgilar qatnashishi kerak. Tug‘ilgan kun, "
             "telefon raqami yoki ism kabi osongina taxmin qilinadigan ma’lumotlardan foydalanmang. Har bir "
             "sayt uchun alohida maxfiy so‘z tanlang, aks holda bitta sayt buzilsa, boshqa hisoblaringiz ham "
             "xavf ostida qoladi. Ko‘p maxfiy so‘zlarni eslab qolish qiyin bo‘lsa, ishonchli parol menejeri "
             "dasturidan foydalaning."),
            ("2. Ikki bosqichli tasdiqlash",
             "Faqat maxfiy so‘zning o‘zi bilan himoyalangan hisob yetarlicha xavfsiz emas. Ikki bosqichli "
             "tasdiqlash yoqilganda, tizimga kirish uchun maxfiy so‘zdan tashqari telefoningizga keladigan bir "
             "martalik kod ham talab qilinadi. Shunday qilib, maxfiy so‘zingiz o‘g‘irlangan taqdirda ham "
             "begona shaxs sizning profilingizga kira olmaydi. Bu funksiyani elektron pochta, ijtimoiy tarmoqlar "
             "va bank ilovalarida albatta yoqib qo‘ying. Kodni hech kimga, hatto o‘zini bank xodimi deb "
             "tanishtirgan odamga ham aytmang."),
            ("3. Firibgarlik xabarlarini tanib olish",
             "Firibgarlar ko‘pincha bank, pochta yoki davlat idorasi nomidan soxta xatlar va SMS yuborishadi. "
             "Bunday xabarlarda shoshilinch harakat talab qilinadi: «hisobingiz bloklanadi», «yutuq oldingiz» "
             "kabi. Xabardagi havolani bosishdan oldin jo‘natuvchi manzilini diqqat bilan tekshiring. Rasmiy "
             "tashkilotlar hech qachon karta raqami, amal qilish muddati yoki SMS kodni so‘ramaydi. Shubhali "
             "xatni ochmasdan o‘chirib tashlang va tashkilotning rasmiy telefon raqamiga qo‘ng‘iroq qilib aniqlang."),
            ("4. Ma’lumotlarning zaxira nusxasi",
             "Kompyuter buzilishi, o‘g‘irlanishi yoki zararli dastur fayllarni shifrlab qo‘yishi natijasida "
             "muhim hujjatlar yo‘qolishi mumkin. Shuning uchun fayllarning zaxira nusxasini muntazam ravishda "
             "tashqi diskka yoki bulutli xotiraga saqlab boring. Eng ishonchli usul «3-2-1» qoidasidir: uchta "
             "nusxa, ikki xil turdagi saqlovchida, ulardan bittasi boshqa joyda. Nusxadan fayllarni tiklash "
             "haqiqatan ishlashini vaqti-vaqti bilan tekshirib turing."),
            ("5. Jamoat Wi-Fi tarmoqlaridan foydalanish",
             "Kafe, aeroport va mehmonxonalardagi ochiq simsiz tarmoqlarda uzatilayotgan ma’lumotlarni boshqalar "
             "ushlab olishi mumkin. Bunday tarmoqlarda bank ilovasiga kirish yoki to‘lov qilishdan saqlaning. "
             "Zarurat bo‘lsa, VPN xizmatidan foydalaning va saytning manzili https bilan boshlanishiga e’tibor "
             "bering. Qurilmangizda avtomatik ulanish funksiyasini o‘chirib qo‘ying, aks holda telefon "
             "o‘zi soxta tarmoqqa ulanib qolishi mumkin."),
        ],
    ),
    "Soglom_turmush_tarzi_kirill.pdf": (
        "Соғлом турмуш тарзи бўйича тавсиялар",
        [
            ("1. Сув ичиш тартиби",
             "Катта ёшдаги одам кунига ўртача бир ярим – икки литр суюқлик истеъмол қилиши тавсия этилади. "
             "Иссиқ кунларда ва жисмоний меҳнатдан кейин бу миқдор ортади. Ширин газли ичимликлар ўрнига "
             "оддий сув, кўк чой ёки қанд қўшилмаган компотни танланг. Чанқоқ ҳисси пайдо бўлишини кутмасдан, "
             "кун давомида оз-оздан сув ичиб туриш фойдали."),
            ("2. Шакар ва ширинликлар",
             "Ширинликларни ҳаддан ташқари кўп ейиш вазн ортишига, тишларнинг емирилишига ва қондаги глюкоза "
             "миқдорининг кескин ўзгаришига олиб келади. Узоқ муддатда бу юрак ва қон томир касалликлари хавфини "
             "оширади. Кунлик қўшилган шакарни имкон қадар камайтиринг: печенье ва конфет ўрнига мевалар, "
             "ёнғоқ ва қуруқ мевалардан фойдаланинг. Маҳсулот ёрлиғидаги таркибни ўқишни одат қилинг."),
            ("3. Жисмоний фаоллик",
             "Ҳафтасига камида бир юз эллик дақиқа ўртача жадалликдаги ҳаракат, масалан, тез юриш ёки велосипед "
             "ҳайдаш саломатликни сақлашга ёрдам беради. Узоқ вақт компьютер олдида ўтирадиган одамлар ҳар бир "
             "соатда туриб, бир неча дақиқа баданини чўзиши керак. Зинадан юриш, ишга пиёда бориш каби кичик "
             "одатлар ҳам кун давомидаги фаолликни сезиларли оширади."),
            ("4. Тўйиб ухлаш",
             "Катта ёшдагиларга ҳар кеча етти-тўққиз соат уйқу зарур. Уйқу етишмаслиги диққатнинг пасайишига, "
             "асабийликка ва иммунитетнинг сусайишига сабаб бўлади. Ётишдан бир соат олдин телефон ва "
             "телевизордан узоқлашинг, хонани салқин ва қоронғи қилинг. Ҳар куни бир хил вақтда ётиб, бир хил "
             "вақтда туриш организм учун энг яхши тартибдир."),
        ],
    ),
    "Kichik_biznes_yuritish.pdf": (
        "Kichik biznesni boshlash va yuritish bo‘yicha qo‘llanma",
        [
            ("1. Faoliyatni ro‘yxatdan o‘tkazish",
             "O‘z ishini boshlamoqchi bo‘lgan fuqaro yakka tartibdagi tadbirkor sifatida yoki mas’uliyati "
             "cheklangan jamiyat ochib faoliyat yuritishi mumkin. Ro‘yxatdan o‘tish davlat xizmatlari markazi "
             "yoki maxsus onlayn portal orqali amalga oshiriladi va odatda bir necha kun ichida yakunlanadi. "
             "Ariza bilan birga faoliyat turi, manzil va ta’sischilar haqidagi ma’lumotlar kiritiladi. "
             "Ro‘yxatdan o‘tgach, korxonaga identifikatsiya raqami beriladi va bank hisobvarag‘i ochiladi."),
            ("2. Soliq majburiyatlari",
             "Yillik tushumi belgilangan chegaradan oshmaydigan kichik korxonalar aylanmadan olinadigan "
             "soddalashtirilgan soliqni to‘lashi mumkin. Bu soliq foydadan emas, balki sotuvdan tushgan jami "
             "summadan foiz sifatida hisoblanadi. Tushum chegaradan oshsa, korxona qo‘shilgan qiymat solig‘i "
             "va foyda solig‘ini to‘lashga o‘tadi. Hisobotlar soliq idorasiga elektron shaklda, belgilangan "
             "muddatlarda topshiriladi. Kechiktirilgan to‘lov uchun penya hisoblanadi, shuning uchun to‘lov "
             "jadvalini oldindan rejalashtirish muhim."),
            ("3. Daromad va xarajatlarni yozib borish",
             "Har bir kirim va chiqim hujjat bilan tasdiqlanishi va yozib borilishi kerak: chek, hisob-faktura, "
             "shartnoma. Oddiy jadval yoki maxsus buxgalteriya dasturi yordamida oylik tushum, xarajatlar va "
             "sof foydani kuzatib boring. Shaxsiy pul va biznes pulini aralashtirmang, buning uchun alohida "
             "karta yoki hisobvaraq oching. Muntazam yuritilgan hisob soliq hisobotlarini tayyorlashni "
             "osonlashtiradi va bank kredit so‘raganda ishonch uyg‘otadi."),
            ("4. Moliyalashtirish manbalari",
             "Boshlang‘ich mablag‘ yetmasa, tijorat banklaridan kredit, mikromoliya tashkilotlaridan qarz yoki "
             "davlat dasturlari doirasida imtiyozli moliyalashtirish olish mumkin. Bank odatda biznes-reja, "
             "garov yoki kafillik va daromad haqidagi ma’lumotlarni so‘raydi. Qarz olishdan oldin foiz stavkasi, "
             "qaytarish muddati va oylik to‘lov miqdorini diqqat bilan hisoblab chiqing. Ba’zan qarindoshlar "
             "yoki sheriklar bilan birgalikda sarmoya kiritish arzonroq yo‘l bo‘ladi."),
            ("5. Mijozlarni jalb qilish",
             "Yangi korxona uchun eng arzon reklama — mamnun mijozlarning tavsiyasi. Ijtimoiy tarmoqlarda "
             "sahifa ochib, mahsulot suratlari, narxlar va mijozlar fikrini muntazam joylab boring. Xaritalar "
             "xizmatida manzilingizni ro‘yxatdan o‘tkazing, shunda yaqin atrofdagi xaridorlar sizni oson "
             "topadi. Doimiy mijozlar uchun chegirma yoki bonus tizimi ularni qayta kelishga undaydi."),
        ],
    ),
}


def build():
    pdfmetrics.registerFont(TTFont("DejaVu", FONT))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", FONT_B))
    h1 = ParagraphStyle("h1", fontName="DejaVu-Bold", fontSize=17, leading=22, spaceAfter=10)
    h2 = ParagraphStyle("h2", fontName="DejaVu-Bold", fontSize=13, leading=18, spaceAfter=8)
    body = ParagraphStyle("body", fontName="DejaVu", fontSize=11, leading=16)
    note = ParagraphStyle("note", fontName="DejaVu", fontSize=8.5, leading=11, textColor="#777777")
    OUT.mkdir(exist_ok=True)
    for fname, (title, sections) in DOCS.items():
        story = []
        for i, (head, text) in enumerate(sections):
            if i == 0:
                story += [Paragraph(title, h1),
                          Paragraph("Sinov uchun tayyorlangan namunaviy matn, rasmiy manba emas.", note),
                          Spacer(1, 10)]
            else:
                story.append(PageBreak())
            story += [Paragraph(head, h2), Paragraph(text, body)]
        SimpleDocTemplate(str(OUT / fname), pagesize=A4, title=title).build(story)
        print("yaratildi:", fname, len(sections), "sahifa")


if __name__ == "__main__":
    build()
