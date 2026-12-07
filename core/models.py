import uuid

from django.contrib.auth.models import User
from django.db import models


def unique_image_filename(instance, filename):
    ext = filename.split('.')[-1].lower()
    unique_id = uuid.uuid4().hex
    return f"avatars/{unique_id}.{ext}"

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    avatar = models.ImageField(upload_to=unique_image_filename, verbose_name="Аватар пользователя", blank=True)
    nickname = models.CharField(max_length=20, verbose_name="Ник пользователя")

    def __str__(self):
        return self.nickname

    class Meta:
        verbose_name = "Профиль"
        verbose_name_plural = "Профили"