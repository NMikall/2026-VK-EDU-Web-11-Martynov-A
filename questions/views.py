from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.db.models import BooleanField, OuterRef, Subquery, Value
from django.http import JsonResponse

from questions.forms import QuestionForm, AnswerForm
from questions.models import Question, Answer, Tag, QuestionLike, AnswerLike

from django.shortcuts import render, get_object_or_404, redirect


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

def index(request):
    questions = with_my_vote(Question.objects.new(), request.user)
    page_obj = paginate(questions, request)
    return render(request, 'questions/index.html', {
        'Questions': page_obj.object_list,
        'page_obj': page_obj,
    })


def hot(request):
    questions = with_my_vote(Question.objects.best(), request.user)
    page_obj = paginate(questions, request)
    return render(request, 'questions/hot.html', {
        'Questions': page_obj.object_list,
        'page_obj': page_obj,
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
    return render(request, 'questions/ask.html', context={'form': form})


def search(request):
    query = request.GET.get('query', '')
    questions = with_my_vote(Question.objects.search(query), request.user)
    page_obj = paginate(questions, request)
    return render(request, 'questions/index.html', {
        'Questions': page_obj.object_list,
        'page_obj': page_obj,
        'query': query,
    })


def tags(request, tag_name):
    get_object_or_404(Tag, name_tag=tag_name)
    questions = with_my_vote(Question.objects.by_tag(tag_name), request.user)
    page_obj = paginate(questions, request)
    return render(request, 'questions/tags.html', {
        'Questions': page_obj.object_list,
        'page_obj': page_obj,
        'tag': tag_name,
    })

def question(request, question_id):
    questions = with_my_vote(Question.objects.new(), request.user)
    question_cur = get_object_or_404(questions, pk=question_id)
    if request.method == 'POST' and request.user.is_authenticated:
        form = AnswerForm(request.POST)
        if form.is_valid():
            answer = form.save(request.user, question_cur)
            page = Answer.objects.page_of(answer)
            return redirect(f"{question_cur.get_absolute_url()}?page={page}#answer-{answer.id}")
    else:
        form = AnswerForm()
    answers = with_my_vote(Answer.objects.for_question(question_id), request.user)
    page_obj = paginate(answers, request, per_page=30)
    return render(request, 'questions/question.html', {
        'question': question_cur,
        'Questions': page_obj.object_list,
        'page_obj': page_obj,
        'form': form,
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