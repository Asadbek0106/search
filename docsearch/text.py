"""O'zbek matnini qayta ishlash: normallashtirish, kirill->lotin, tokenlash,
yengil o'zak ajratish (stemming) va bo'laklash (chunking).

Nega kerak:
* O'zbek tilida apostrof turlicha yoziladi: o'  oʻ  o‘  o`  o’ — barchasi bitta
  belgiga keltiriladi, aks holda "o'qish" va "oʻqish" har xil so'z bo'lib qoladi.
* Hujjatlar kirill yozuvida ham bo'lishi mumkin. Hujjat ham, so'rov ham lotinga
  o'giriladi — kirilcha so'rov lotin hujjatni topadi va aksincha.
* O'zbek tili agglyutinativ: "hisoblanadi", "hisoblash", "hisobini" — bitta o'zak.
  Kalit so'z mosligini hisoblashda qo'shimchalar olib tashlanadi.
"""
import re
import unicodedata

# ------------------------------------------------------------ apostroflar ---
_APOSTROPHES = "ʻʼ‘’`´ʹ′ʽ‛"
_APOS_TABLE = str.maketrans({c: "'" for c in _APOSTROPHES})

# ---------------------------------------------------------- kirill->lotin ---
_CYR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ё": "yo", "ж": "j",
    "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n",
    "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f",
    "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "'", "ы": "i",
    "ь": "", "э": "e", "ю": "yu", "я": "ya", "ў": "o'", "қ": "q", "ғ": "g'",
    "ҳ": "h",
}
_VOWELS = set("аеёиоуэюяўaeiou")
_CYR_RE = re.compile("[Ѐ-ӿ]")


def cyr_to_lat(text: str) -> str:
    """O'zbek kirill yozuvini lotinga o'giradi (katta-kichik harf saqlanadi)."""
    if not _CYR_RE.search(text):
        return text
    out = []
    prev = ""
    for ch in text:
        low = ch.lower()
        if low == "е":
            # So'z boshida yoki unlidan keyin "ye", aks holda "e"
            lat = "ye" if (not prev.isalpha() or prev.lower() in _VOWELS) else "e"
        elif low in _CYR:
            lat = _CYR[low]
        else:
            out.append(ch)
            prev = ch
            continue
        if ch.isupper() and lat:
            lat = lat[0].upper() + lat[1:]
        out.append(lat)
        prev = ch
    return "".join(out)


def clean_text(text: str) -> str:
    """Ko'rsatish va embedding uchun: Unicode NFC, apostroflar, bo'shliqlar."""
    text = unicodedata.normalize("NFC", text)
    text = text.translate(_APOS_TABLE)
    text = text.replace("­", "")  # yumshoq defis
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)  # qator oxiridagi bo'g'in ko'chirish
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\s*\n\s*", "\n", text)
    return text.strip()


def to_search_form(text: str) -> str:
    """Model uchun yagona shakl: tozalangan + lotin yozuvi."""
    return cyr_to_lat(clean_text(text))


# ----------------------------------------------------------- tokenlash ---
_WORD_RE = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)*|[a-z]'")

STOPWORDS = {
    "va", "bilan", "uchun", "ham", "bu", "u", "shu", "ushbu", "bir", "esa", "yoki",
    "lekin", "ammo", "biroq", "agar", "chunki", "deb", "edi", "emas", "ekan", "kabi",
    "qanday", "qanaqa", "nima", "nimaga", "nega", "qaysi", "qancha", "qachon",
    "qayerda", "kim", "necha", "mi", "da", "ga", "dan", "ni", "ning", "har",
    "hamma", "barcha", "o'z", "men", "sen", "biz", "siz", "ular", "unga", "uni",
    "kerak", "mumkin", "bo'ladi", "bo'lsa", "bo'lgan", "bo'lib", "etiladi",
    "qilinadi", "qilish", "the", "of", "and", "to", "in",
}

# Uzunlik bo'yicha kamayish tartibida (birinchi navbatda uzunlari kesiladi)
_SUFFIXES = sorted(
    {
        # ko'plik + egalik + kelishik birikmalari
        "larimizdan", "laringizdan", "larimizga", "larimiz", "laringiz", "larining",
        "laridan", "lariga", "larini", "larida", "lardan", "larga", "larni", "larda",
        "lari", "lar",
        "imizdan", "ingizdan", "imiz", "ingiz", "ining", "idan", "iga", "ini", "ida",
        "sining", "sidan", "siga", "sini", "sida", "si", "miz", "ngiz",
        "ning", "dagi", "gacha", "dan", "ga", "ka", "qa", "da", "ni", "im",
        "ing", "i",
        # fe'l shakllari
        "lanadigan", "lanmoqda", "lanadi", "langan", "lanishi", "lanish", "lash",
        "ilmoqda", "iladigan", "iladi", "ilgan", "ilishi", "ilish",
        "moqda", "adigan", "ydigan", "ayotgan", "yotgan", "ganda", "gan", "adi",
        "ydi", "ishi", "ish", "ib", "sa", "may", "mas", "masa", "ma", "di", "la",
        # yasovchi qo'shimchalar (ehtiyotkorlik bilan)
        "lik", "liq", "chilik", "chi", "siz", "li",
    },
    key=len,
    reverse=True,
)
_MIN_STEM = 3


def stem(word: str) -> str:
    """Yengil o'zak ajratuvchi. Mukammal emas, lekin hujjat va so'rovga bir xil
    qo'llangani uchun so'z shakllari bir-biriga mos tushadi."""
    w = word.strip("'")
    for _ in range(3):
        for suf in _SUFFIXES:
            if w.endswith(suf):
                rest = w[: -len(suf)]
                if len(rest.replace("'", "")) >= _MIN_STEM and not rest.endswith("'"):
                    w = rest
                    break
        else:
            break
    return w


def tokenize(text: str) -> list[str]:
    """Matn -> kichik harfli lotin so'zlar ro'yxati (to'xtash so'zlarisiz)."""
    text = to_search_form(text).lower()
    words = _WORD_RE.findall(text)
    return [w for w in words if w not in STOPWORDS and len(w) > 1]


def stems_of(text: str) -> list[str]:
    return [stem(w) for w in tokenize(text)]


# ----------------------------------------------------------- bo'laklash ---
def chunk_page(text: str, size: int = 110, overlap: int = 35) -> list[str]:
    """Sahifa matnini so'zlar bo'yicha ustma-ust tushadigan bo'laklarga ajratadi.

    Bo'lak chegarasi iloji boricha gap oxiriga (. ! ? ;) to'g'rilanadi, shunda
    parcha o'qishga qulay bo'ladi va ma'no bo'linib ketmaydi.
    """
    words = text.split()
    if not words:
        return []
    if len(words) <= size + size // 3:
        return [" ".join(words)]

    chunks = []
    start = 0
    step = max(1, size - overlap)
    while start < len(words):
        end = min(len(words), start + size)
        if end < len(words):
            # oxirgi 25% ichida gap oxirini qidiramiz
            for j in range(end, start + int(size * 0.75), -1):
                if words[j - 1].endswith((".", "!", "?", ";", ":")):
                    end = j
                    break
        chunks.append(" ".join(words[start:end]))
        if end >= len(words):
            break
        start = max(start + step, end - overlap)
        # oxirgi juda kichik qoldiqni oldingisiga qo'shib yuboramiz
        if len(words) - start < size // 3:
            tail = " ".join(words[end:])
            if tail:
                chunks[-1] = chunks[-1] + " " + tail
            break
    return chunks
