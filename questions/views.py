from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.db.models import BooleanField, OuterRef, Subquery, Value
from django.http import JsonResponse
from django.template.loader import render_to_string

from django.conf import settings
from questions.forms import QuestionForm, AnswerForm
from questions.models import Question, Answer, Tag, QuestionLike, AnswerLike
from django.db import transaction
from questions.tasks import publish_new_answer

from django.shortcuts import render, get_object_or_404, redirect
import jwt
import time
from questions.tasks import get_popular_tags, get_best_members, send_email_to_author



def paginate(objects_list, request, per_page=20):
    paginator = Paginator(objects_list, per_page)
    page_number = request.GET.get('page', 1)
    try:
        page_obj = paginator.page(page_number)
        return page_obj
    except (PageNotAnInteger, EmptyPage):
        page_number = 1
        page_obj = paginator.page(page_number)
        return page_obj


def with_my_vote(objects, user):
    if not user.is_authenticated:
        return objects.annotate(my_vote=Value(None, output_field=BooleanField()))

    if objects.model is Question:
        votes = QuestionLike.objects.filter(user=user, question_id=OuterRef('pk'))
    else:
        votes = AnswerLike.objects.filter(user=user, answer_id=OuterRef('pk'))

    return objects.annotate(
        my_vote=Subquery(votes.values('like_or_dislike')[:1])
    )


def get_connection_token(user):
    claims = {"sub": str(user.id) if user.is_authenticated else "", "exp": int(time.time()) + 10*60}
    token = jwt.encode(claims, settings.CENTRIFUGE_HMAC_SECRET, algorithm="HS256")
    return token

def index(request):
    questions = with_my_vote(Question.objects.new(), request.user)
    page_obj = paginate(questions, request)
    return render(request, 'questions/index.html', {
        'Questions': page_obj.object_list,
        'page_obj': page_obj,
        'popular_tags': get_popular_tags(),
        'best_members': get_best_members(),
    })


def hot(request):
    questions = with_my_vote(Question.objects.best(), request.user)
    page_obj = paginate(questions, request)
    return render(request, 'questions/hot.html', {
        'Questions': page_obj.object_list,
        'page_obj': page_obj,
        'popular_tags': get_popular_tags(),
        'best_members': get_best_members(),
    })

@login_required(login_url='login')
def ask(request):
    if request.method == 'POST':
        form = QuestionForm(request.POST)
        if form.is_valid():
            question = form.save(request.user)
            return redirect(question.get_absolute_url())
    else:
        form = QuestionForm()
    return render(request, 'questions/ask.html', context={'form': form,
                                                          'popular_tags': get_popular_tags(),
                                                          'best_members': get_best_members(),})


def search(request):
    query = request.GET.get('query', '').strip()
    questions = Question.objects.search(query)
    if request.GET.get('suggest') == '1':
        results = [
            {'title': question.title, 'url': question.get_absolute_url()}
            for question in questions[:10]
        ]
        return JsonResponse({'results': results})
    questions = with_my_vote(questions, request.user)
    page_obj = paginate(questions, request)
    return render(request, 'questions/index.html', {
        'Questions': page_obj.object_list,
        'page_obj': page_obj,
        'query': query,
        'popular_tags': get_popular_tags(),
        'best_members': get_best_members(),
    })


def tags(request, tag_name):
    get_object_or_404(Tag, name_tag=tag_name)
    questions = with_my_vote(Question.objects.by_tag(tag_name), request.user)
    page_obj = paginate(questions, request)
    return render(request, 'questions/tags.html', {
        'Questions': page_obj.object_list,
        'page_obj': page_obj,
        'tag': tag_name,
        'popular_tags': get_popular_tags(),
        'best_members': get_best_members(),
    })


def question(request, question_id):
    questions = with_my_vote(Question.objects.new(), request.user)
    question_cur = get_object_or_404(questions, pk=question_id)
    if request.method == 'POST' and request.user.is_authenticated:
        form = AnswerForm(request.POST)
        if form.is_valid():
            answer = form.save(request.user, question_cur)
            page = Answer.objects.page_of(answer)
            answer_path = f"{question_cur.get_absolute_url()}?page={page}#answer-{answer.pk}"
            answer_url = request.build_absolute_uri(answer_path)
            transaction.on_commit(lambda: publish_new_answer.delay(answer.pk))
            transaction.on_commit(lambda: send_email_to_author.delay(answer.pk, answer_url))
            return redirect(answer_path)
    else:
        form = AnswerForm()
    answers = with_my_vote(Answer.objects.for_question(question_id), request.user)
    page_obj = paginate(answers, request, per_page=30)
    return render(request, 'questions/question.html', {
        'question': question_cur,
        'Questions': page_obj.object_list,
        'page_obj': page_obj,
        'form': form,
        'connection_token': get_connection_token(request.user),
        'popular_tags': get_popular_tags(),
        'best_members': get_best_members(),
    })

def answer_card(request, question_id, answer_id):
    if request.method != 'GET':
        return JsonResponse({'error': 'Use GET.'}, status=405, headers={'Allow': 'GET'})
    answers = with_my_vote(Answer.objects.for_question(question_id), request.user)
    answer = answers.select_related('question').filter(pk=answer_id).first()
    if answer is None:
        return JsonResponse({'error': 'Answer not found.'}, status=404)
    page_obj = paginate(answers, request, per_page=30)
    html = render_to_string(
        'questions/partials/answer.html',
        {'answer': answer, 'question': answer.question},
        request=request,
    )
    pagination = render_to_string(
        'questions/partials/pagination.html',
        {'page_obj': page_obj},
        request=request,
    )
    return JsonResponse({
        'html': html,
        'count': page_obj.paginator.count,
        'pagination': pagination,
    })

def like_question(request, question_id, vote_type):
    if request.method != "POST":
        return JsonResponse({'error': 'Use POST.'}, status=405, headers={'Allow': 'POST'})
    if request.user.is_authenticated:
        quest = Question.objects.filter(pk=question_id).first()
        if not quest:
            return JsonResponse({'error': "Question not found."}, status=404)
        count, my_vote = quest.vote(request.user, vote_type == 'like')
        return JsonResponse({'count': count, 'my_vote': my_vote})
    return JsonResponse({'error': 'Please log in to vote.'}, status=401)



def like_answer(request, answer_id, vote_type):
    if request.method != "POST":
        return JsonResponse({'error': 'Use POST.'}, status=405, headers={'Allow': 'POST'})
    if request.user.is_authenticated:
        answer =Answer.objects.filter(pk=answer_id).first()
        if not answer:
            return JsonResponse({'error': "Answer not found."}, status=404)
        count, my_vote = answer.vote(request.user, vote_type == 'like')
        return JsonResponse({'count': count, 'my_vote': my_vote})
    return JsonResponse({'error': 'Please log in to vote.'}, status=401)


def best_answer(request, question_id, answer_id):
    if request.method != "POST":
        return JsonResponse({'error': 'Use POST.'}, status=405, headers={'Allow': 'POST'})
    if request.user.is_authenticated:
        answer = Answer.objects.filter(pk=answer_id, question_id=question_id).first()
        if not answer:
            return JsonResponse({'error': "Answer not found."}, status=404)
        if not answer.answer_best(request.user):
            return JsonResponse({'error': 'Only the author of the question can select the best answer.'}, status=403)
        return JsonResponse({'ok': True})
    return JsonResponse({'error': 'Please log in to select the best answer.'}, status=401)