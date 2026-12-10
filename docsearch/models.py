from django.db import models


class Document(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Navbatda"
        PROCESSING = "processing", "Ishlanmoqda"
        READY = "ready", "Tayyor"
        FAILED = "failed", "Xato"

    title = models.CharField("Fayl nomi", max_length=255)
    file = models.FileField(upload_to="pdfs/")
    sha256 = models.CharField(max_length=64, unique=True)
    size = models.PositiveBigIntegerField(default=0)
    page_count = models.PositiveIntegerField(default=0)
    ocr_pages = models.PositiveIntegerField(default=0)
    chunk_count = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    progress = models.PositiveSmallIntegerField(default=0)  # 0..100
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def as_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "size": self.size,
            "page_count": self.page_count,
            "ocr_pages": self.ocr_pages,
            "chunk_count": self.chunk_count,
            "status": self.status,
            "status_label": self.get_status_display(),
            "progress": self.progress,
            "error": self.error,
            "created_at": self.created_at.isoformat(),
        }


class Chunk(models.Model):
    """Hujjatning bitta sahifasidagi matn bo'lagi va uning vektori."""

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="chunks")
    page = models.PositiveIntegerField()  # 1 dan boshlanadi
    order = models.PositiveIntegerField()  # sahifa ichidagi tartib
    text = models.TextField()  # foydalanuvchiga ko'rsatiladigan asl matn
    stems = models.TextField()  # kalit so'z qidiruvi uchun normallashtirilgan o'zaklar
    embedding = models.BinaryField()  # float32, L2-normallashtirilgan

    class Meta:
        ordering = ["document_id", "page", "order"]
        indexes = [models.Index(fields=["document", "page"])]
