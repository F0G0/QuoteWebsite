from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from mqa.forms import RegisterForm, QuoteForm, QuoteWeightForm, LoginForm, ProfileEditForm
from mqa.models import Quote, Reaction
from django.db.models import Sum, F, Count, Q
import random
from django.contrib import messages
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.http import JsonResponse


@login_required(login_url='/login')
def home(request):
    weighted_quote = None
    quotes_qs = Quote.objects.all()
    total_weight = quotes_qs.aggregate(total=Sum('weight')).get('total') or 0
    if total_weight > 0:
        pick = random.randint(1, total_weight)
        cumulative = 0
        for quote in quotes_qs:
            cumulative += quote.weight
            if pick <= cumulative:
                weighted_quote = quote
                break

    if weighted_quote is not None:
        Quote.objects.filter(pk=weighted_quote.pk).update(views=F('views') + 1)
        try:
            weighted_quote.views = (weighted_quote.views or 0) + 1
        except Exception:
            pass
        user_reaction = Reaction.objects.filter(user=request.user, quote=weighted_quote).first()
    else:
        user_reaction = None

    return render(request, 'mqa/home.html', {'q': weighted_quote, 'user_reaction': user_reaction})


@login_required(login_url='/login')
def quote_detail(request, quote_id):
    Quote.objects.filter(pk=quote_id).update(views=F('views') + 1)

    quote = get_object_or_404(
        Quote.objects
        .select_related('author')
        .annotate(
            likes=Count('reactions', filter=Q(reactions__value=Reaction.Value.LIKE)),
            dislikes=Count('reactions', filter=Q(reactions__value=Reaction.Value.DISLIKE)),
        ),
        pk=quote_id,
    )

    context = {
        "quote": quote,
        "likes": quote.likes,
        "dislikes": quote.dislikes,
    }
    return render(request, "mqa/quote_detail.html", context)


def apply_quotes_sorting(queryset, sort):
    if sort == 'date_desc':
        return queryset.order_by('-update_time', '-id')
    elif sort == 'date_asc':
        return queryset.order_by('update_time', 'id')
    elif sort == 'views_desc':
        return queryset.order_by('-views', '-update_time', '-id')
    elif sort == 'views_asc':
        return queryset.order_by('views', '-update_time', '-id')
    elif sort == 'likes_desc':
        return queryset.order_by('-likes', '-update_time', '-id')
    elif sort == 'likes_asc':
        return queryset.order_by('likes', '-update_time', '-id')
    elif sort == 'dislikes_desc':
        return queryset.order_by('-dislikes', '-update_time', '-id')
    elif sort == 'dislikes_asc':
        return queryset.order_by('dislikes', '-update_time', '-id')
    else:
        return queryset.order_by('-weight', '-views', '-update_time', '-id')


@login_required(login_url='/login')
def quotes_list(request):
    sort = request.GET.get('sort')
    # новый параметр фильтра
    source_type = request.GET.get('source_type') or ''

    per_page = request.GET.get('per_page') or 10
    try:
        per_page = int(per_page)
    except ValueError:
        per_page = 10
    per_page = max(1, min(per_page, 100))

    quotes = (
        Quote.objects
        .select_related('author')
        .annotate(
            likes=Count('reactions', filter=Q(reactions__value=Reaction.Value.LIKE)),
            dislikes=Count('reactions', filter=Q(reactions__value=Reaction.Value.DISLIKE)),
        )
    )

    # ФИЛЬТР по типу источника
    if source_type:
        quotes = quotes.filter(source_type=source_type)

    quotes = apply_quotes_sorting(quotes, sort)

    paginator = Paginator(quotes, per_page)
    page_number = request.GET.get('page')

    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    context = {
        "quotes": page_obj,
        "page_obj": page_obj,
        "paginator": paginator,
        "is_paginated": paginator.num_pages > 1,
        "current_per_page": per_page,

        # добавляем в контекст для шаблона
        "source_types": Quote.SourceType.choices,
        "current_source_type": source_type,
    }
    return render(request, 'mqa/quotes_list.html', context)



@login_required(login_url='/login')
def user_quotes_list(request, user_id):
    sort = request.GET.get('sort')
    per_page = request.GET.get('per_page') or 10
    try:
        per_page = int(per_page)
    except ValueError:
        per_page = 10
    per_page = max(1, min(per_page, 100))

    author = get_object_or_404(User, pk=user_id)

    quotes = (
        Quote.objects
        .select_related('author')
        .filter(author=author)
        .annotate(
            likes=Count('reactions', filter=Q(reactions__value=Reaction.Value.LIKE)),
            dislikes=Count('reactions', filter=Q(reactions__value=Reaction.Value.DISLIKE)),
        )
    )

    quotes = apply_quotes_sorting(quotes, sort)

    paginator = Paginator(quotes, per_page)
    page_number = request.GET.get('page')

    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    return render(
        request,
        'mqa/quotes_list.html',
        {
            "quotes": page_obj,
            "page_obj": page_obj,
            "paginator": paginator,
            "is_paginated": paginator.num_pages > 1,
            "current_per_page": per_page,
            "author": author,
        },
    )


@login_required(login_url='/login')
def my_quotes(request):
    return redirect('user_quotes_list', user_id=request.user.id)


@login_required(login_url='/login')
def delete_quote(request, quote_id):
    if request.method != 'POST':
        return redirect('my_quotes')
    try:
        quote = Quote.objects.get(pk=quote_id, author=request.user)
    except Quote.DoesNotExist:
        messages.error(request, 'Цитата не найдена или у вас нет прав.')
    else:
        quote.delete()
        messages.success(request, 'Цитата удалена.')
    return redirect('my_quotes')


def sign_up(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('/home')
    else:
        form = RegisterForm()
    return render(request, 'registration/sign_up.html', {'form': form})


@login_required(login_url='/login')
def create_quote(request):
    if request.method == 'POST':
        form = QuoteForm(request.POST)
        if form.is_valid():
            quote = form.save(commit=False)
            quote.author = request.user
            try:
                quote.save()
            except DjangoValidationError as e:
                if hasattr(e, 'message_dict'):
                    for field_name, error_list in e.message_dict.items():
                        for error_message in error_list:
                            if field_name == '__all__':
                                form.add_error(None, error_message)
                            else:
                                form.add_error(field_name, error_message)
                else:
                    for error_message in e.messages:
                        form.add_error(None, error_message)
                messages.error(request, 'Цитата не сохранена из-за ограничений. Исправьте ошибки ниже.')
            else:
                messages.success(request, 'Цитата успешно создана.')
                return redirect('/home')
    else:
        form = QuoteForm()
    return render(request, 'mqa/create_post.html', {"form": form})


@login_required(login_url='/login')
def edit_quote_weight(request, quote_id):
    try:
        quote = Quote.objects.get(pk=quote_id, author=request.user)
    except Quote.DoesNotExist:
        messages.error(request, 'Цитата не найдена или у вас нет прав.')
        return redirect('my_quotes')

    if request.method == 'POST':
        form = QuoteWeightForm(request.POST, instance=quote)
        if form.is_valid():
            form.save()
            messages.success(request, 'Вес цитаты обновлён.')
            return redirect('my_quotes')
    else:
        form = QuoteWeightForm(instance=quote)

    return render(request, 'mqa/edit_weight.html', {"form": form, "quote": quote})


@login_required(login_url='/login')
def quote_reaction(request, quote_id):
    if request.method == 'POST':
        action = request.POST.get('reaction')

        if action in {'like', 'dislike'}:
            quote = get_object_or_404(Quote, pk=quote_id)

            desired_value = Reaction.Value.LIKE if action == 'like' else Reaction.Value.DISLIKE
            existing = Reaction.objects.filter(user=request.user, quote=quote).first()

            if existing and existing.value == desired_value:
                existing.delete()
                messages.success(request, 'Реакция удалена.')
            else:
                Reaction.objects.update_or_create(
                    user=request.user,
                    quote=quote,
                    defaults={'value': desired_value},
                )
                messages.success(request, 'Реакция сохранена.')

    return redirect('quote_detail', quote_id=quote_id)

def quote_reaction_users(request, quote_id, reaction_type):
    """
    Возвращает JSON со списком пользователей, которые поставили лайк или дизлайк.
    reaction_type: 'like' или 'dislike'
    """
    if reaction_type not in ("like", "dislike"):
        return JsonResponse({"error": "Unknown reaction type"}, status=400)

    quote = get_object_or_404(Quote, pk=quote_id)
    value = Reaction.Value.LIKE if reaction_type == "like" else Reaction.Value.DISLIKE

    reactions = (
        Reaction.objects
        .filter(quote=quote, value=value)
        .select_related('user')
        .order_by('-created_at')
    )

    users = [
        {"id": r.user_id, "username": r.user.username}
        for r in reactions
    ]

    return JsonResponse({
        "quote_id": quote.id,
        "reaction_type": reaction_type,
        "users": users,
    })

def my_profile(request):
    return render(request, 'mqa/profile.html')


@login_required(login_url='/login')
def edit_profile(request):
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, instance=request.user)  # Bind form to current user
        if form.is_valid():
            try:
                form.save()  # Saves updates to current user instance
                messages.success(request, 'Данные успешно обновлены.')
                return redirect('my_profile')
            except DjangoValidationError:
                messages.error(request, 'Возникла ошибка при сохранении новых данных профиля.')
    else:
        form = ProfileEditForm(instance=request.user)  # Pre-fill form with current user data

    return render(request, 'mqa/profile_edit.html', {"form": form})


def login_view(request):
    if request.method == 'POST':
        form = LoginForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')
    else:
        form = LoginForm()
    return render(request, 'registration/login.html', {'form': form})


def top_quotes(request):
    quotes = (
        Quote.objects
        .select_related('author')
        .annotate(
            likes=Count('reactions', filter=Q(reactions__value=Reaction.Value.LIKE)),
        )
        .order_by('-likes', '-views', '-update_time', '-id')[:10]
    )
    return render(request, 'mqa/top_quotes.html', {"quotes": quotes})

