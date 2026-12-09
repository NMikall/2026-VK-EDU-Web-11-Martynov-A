import uuid

from dateutil.relativedelta import relativedelta
from django.contrib.auth.models import User
from django.db import models
from django.db.models import Max, Q
from django.db.models.functions import Greatest
from django.utils import timezone


def unique_image_filename(instance, filename):
    ext = filename.split('.')[-1].lower()
    unique_id = uuid.uuid4().hex
    return f"avatars/{unique_id}.{ext}"

class ProfileManager(models.Manager):
    def best_members(self):
        since = timezone.now() - relativedelta(weeks=1)
        return (
            self.annotate(
                best_question=Max('user__question__likes', filter=Q(user__question__created_at__gte=since)),
                best_answer=Max('user__answer__likes', filter=Q(user__answer__created_at__gte=since)),
            )
            .exclude(best_question__isnull=True, best_answer__isnull=True)
            .annotate(score=Greatest('best_question', 'best_answer'))
            .order_by('-score', 'id')[:10]
        )

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    avatar = models.ImageField(upload_to=unique_image_filename, verbose_name="Аватар пользователя", blank=True)
    nickname = models.CharField(max_length=20, verbose_name="Ник пользователя")
    objects = ProfileManager()

    def __str__(self):
        return self.nickname

    class Meta:
        verbose_name = "Профиль"
        verbose_name_plural = "Профили"