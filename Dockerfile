FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/models

# OCR: skanerlangan PDF sahifalari uchun o'zbek (lotin + kirill) tili
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-uzb tesseract-ocr-uzb-cyrl \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# torch'ning faqat CPU versiyasi (~200 MB, CUDA'li versiya esa ~2.5 GB)
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install -r requirements.txt

# Modelni build paytida yuklab, image ichiga joylaymiz: ishga tushganda
# internet kerak emas va birinchi so'rov kutib qolmaydi.
ARG EMBEDDING_MODEL=intfloat/multilingual-e5-base
ENV EMBEDDING_MODEL=${EMBEDDING_MODEL}
RUN if [ "$EMBEDDING_MODEL" != "hashing" ]; then \
      python -c "import os; from sentence_transformers import SentenceTransformer; SentenceTransformer(os.environ['EMBEDDING_MODEL'])"; \
    fi

COPY . .

ENV DATA_DIR=/data \
    HF_HUB_OFFLINE=1
VOLUME ["/data"]
EXPOSE 8000

# Bitta gunicorn jarayoni (model xotirada bir marta), ko'p oqim (threads).
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn config.wsgi -w 1 --threads 8 -b 0.0.0.0:8000 --timeout 600 --access-logfile -"]
