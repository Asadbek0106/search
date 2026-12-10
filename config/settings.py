"""Django sozlamalari.

Barcha muhim parametrlar muhit o'zgaruvchilari (environment variables) orqali
o'zgartiriladi, shuning uchun Docker'da kodni o'zgartirmasdan sozlash mumkin.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes", "on")


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-secret-key-change-me")
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "*").split(",")
CSRF_TRUSTED_ORIGINS = [
    o for o in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o
]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "docsearch",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# SQLite: alohida server o'rnatish shart emas, 6-7 ta hujjat (bir necha ming
# bo'lak) uchun yetarli. "timeout" — fon oqimi va veb so'rovlar bir vaqtda
# yozganda "database is locked" xatosining oldini oladi.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA_DIR / "db.sqlite3",
        "OPTIONS": {"timeout": 30},
    }
}

LANGUAGE_CODE = "uz"
TIME_ZONE = os.environ.get("TZ", "Asia/Tashkent")
USE_I18N = False
USE_TZ = True

STATIC_URL = "static/"
MEDIA_ROOT = DATA_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Katta PDF'lar uchun yuklash chegarasi (MB)
MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "100"))
DATA_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_MB * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

# ---------------------------------------------------------------- Qidiruv ---
# Embedding modeli. Ochiq manbali, ko'p tilli (o'zbek tili ham o'qitilgan).
# "hashing" — modelsiz, internetsiz ishlaydigan zaxira rejim (faqat test uchun).
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "intfloat/multilingual-e5-base")
EMBEDDING_BATCH_SIZE = int(os.environ.get("EMBEDDING_BATCH_SIZE", "16"))

# Bo'laklash (chunking): har bir bo'lak ~N so'z, qo'shnisi bilan M so'z ustma-ust.
CHUNK_WORDS = int(os.environ.get("CHUNK_WORDS", "110"))
CHUNK_OVERLAP = int(os.environ.get("CHUNK_OVERLAP", "35"))

# O'xshashlik foizi = SEMANTIC_WEIGHT * semantik_ball + (1 - SEMANTIC_WEIGHT) * kalit_so'z_ball
SEMANTIC_WEIGHT = float(os.environ.get("SEMANTIC_WEIGHT", "0.8"))
# Kosinus o'xshashlikni 0..1 oralig'iga kalibrlash chegaralari (README'ga qarang).
COS_LOW = float(os.environ.get("COS_LOW", "0.72"))
COS_HIGH = float(os.environ.get("COS_HIGH", "0.90"))
TOP_K = int(os.environ.get("TOP_K", "10"))

# Skanerlangan (matnsiz) sahifalar uchun Tesseract OCR (o'rnatilgan bo'lsa).
OCR_ENABLED = env_bool("OCR_ENABLED", True)
OCR_LANGS = os.environ.get("OCR_LANGS", "uzb+uzb_cyrl")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
