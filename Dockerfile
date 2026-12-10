# syntax=docker/dockerfile:1
FROM python:3.12-slim

# Sekin internetda ham build uzilib qolmasligi uchun: uzoq kutish va ko'p qayta urinish
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DEFAULT_TIMEOUT=300 \
    PIP_RETRIES=10 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HUB_DOWNLOAD_TIMEOUT=300 \
    HF_HUB_ETAG_TIMEOUT=60 \
    HF_HOME=/models

# OCR: skanerlangan PDF sahifalari uchun o'zbek (lotin + kirill) tili
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-uzb tesseract-ocr-uzb-cyrl \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# pip keshi build'lar orasida saqlanadi (--mount=type=cache): build uzilsa,
# keyingi urinishda allaqachon yuklangan paketlar qayta yuklanmaydi.
# torch'ning faqat CPU versiyasi (~200 MB, CUDA'li versiya esa ~2.5 GB)
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

# Modelni build paytida yuklab, image ichiga joylaymiz: ishga tushganda
# internet kerak emas va birinchi so'rov kutib qolmaydi. Yuklash ham keshda
# bo'ladi — uzilib qolsa, keyingi build davom ettiradi.
ARG EMBEDDING_MODEL=intfloat/multilingual-e5-base
ENV EMBEDDING_MODEL=${EMBEDDING_MODEL}
RUN --mount=type=cache,target=/hf-cache \
    if [ "$EMBEDDING_MODEL" != "hashing" ]; then \
      HF_HOME=/hf-cache python -c "import os; from sentence_transformers import SentenceTransformer; SentenceTransformer(os.environ['EMBEDDING_MODEL'])" \
      && mkdir -p /models && cp -r /hf-cache/. /models/; \
    fi

COPY . .

ENV DATA_DIR=/data \
    HF_HUB_OFFLINE=1
VOLUME ["/data"]
EXPOSE 8000

# Bitta gunicorn jarayoni (model xotirada bir marta), ko'p oqim (threads).
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn config.wsgi -w 1 --threads 8 -b 0.0.0.0:8000 --timeout 600 --access-logfile -"]
