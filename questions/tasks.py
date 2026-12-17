from application.celery import app
from django.conf import settings
from django.core.mail import send_mail
from django.core.cache import cache
from .models import Tag, Answer
from core.models import Profile
from cent import Client


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')


@app.task(ignore_result=True)
def refresh_popular_tags():
    tags = list(Tag.objects.popular().values_list('name_tag', flat=True))
    cache.set('popular_tags', tags)
    return tags


def get_popular_tags():
    tags = cache.get('popular_tags')
    if tags is None:
        tags = list(Tag.objects.popular().values_list('name_tag', flat=True))
        cache.set('popular_tags', tags)
    return tags


@app.task(ignore_result=True)
def refresh_best_members():
    members = list(Profile.objects.best_members().values_list('nickname', flat=True))
    cache.set('best_members', members)
    return members


def get_best_members():
    members = cache.get('best_members')
    if members is None:
        members = list(Profile.objects.best_members().values_list('nickname', flat=True))
        cache.set('best_members', members)
    return members


@app.task(ignore_result=True)
def publish_new_answer(answer_id):
    answer = Answer.objects.filter(pk=answer_id).first()
    if answer is None:
        return
    client = Client(settings.CENTRIFUGE_API_URL, api_key=settings.CENTRIFUGE_API_KEY)
    client.publish(
        channel=f'cards:{answer.question_id}',
        data={'answer_id': answer_id},
    )


@app.task(ignore_result=True)
def send_email_to_author(answer_id, answer_url):
    answer = Answer.objects.select_related('question__user').filter(pk=answer_id).first()
    if answer is None:
        return
    author = answer.question.user
    if answer.user_id == author.id or not author.email:
        return
    send_mail('New answers',
              f'You received a new answer to "{answer.question.title}":\n\n'
              f'{answer.text}\n\nView answer: {answer_url}',
              from_email=settings.DEFAULT_FROM_EMAIL,
              recipient_list=[author.email],
              fail_silently=False,
    )