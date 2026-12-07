import json
import random
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordChangeView
from django.db.models import Count, Sum
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST

from rest_framework import generics
from rest_framework.permissions import IsAuthenticatedOrReadOnly

from .content import (
    GRAMMAR,
    MOTIVATIONS,
    RADICALS,
    READING,
    RECOMMENDED,
    SPEAKING,
)
from .forms import (
    AccountSettingsForm,
    LearningGoalsForm,
    OnboardingForm,
    ProfileForm,
    SignUpForm,
)
from .models import (
    Favorite,
    HSK_CHOICES,
    LearningEvent,
    Review,
    UserProfile,
    VocabularyItem,
)
from .progress import build_page, log_event, sync_daily_quests
from .serializers import VocabularySerializer

LEVEL_INFO = {
    1: {"name": "مبتدی", "desc": "شروع از صفر"},
    2: {"name": "ابتدایی", "desc": "گفتوگوی روزمره"},
    3: {"name": "متوسط", "desc": "موقعیتهای آشنا"},
    4: {"name": "متوسط به بالا", "desc": "بحث و بیان نظر"},
    5: {"name": "پیشرفته", "desc": "متون، اخبار و کار"},
    6: {"name": "تسلط", "desc": "زبان رسمی و ادبی"},
}

CATEGORIES = [
    ("characters", "汉字学习", "کاراکترها", "🈶", "lavender", "از تک تک کاراکترها و ترتیب قلم زدنشان شروع کن."),
    ("word-list", "词汇学习", "واژهها", "📖", "pink", "۱۰۹ واژه با پینین، معنی و جملهی نمونه."),
    ("grammar", "语法学习", "دستور زبان", "🧩", "blue", "ساختارهای پایهای چینی را قدم به قدم یاد بگیر."),
    ("listening", "听力练习", "شنیدن", "🎧", "mint", "گوش بده، بشناس و معنی را انتخاب کن."),
    ("speaking", "口语练习", "گفتار", "💬", "peach", "جملات کاربردی را تلفظ کن و ضبط خودت را بشنو."),
    ("reading", "阅读练习", "خواندن", "📜", "lavender", "جملههای کوتاه بخوان و ترجمهشان را چک کن."),
    ("characters", "写作练习", "نوشتن", "✍️", "pink", "روی تختهی نویسنده، کاراکترها را با دست تمرین کن."),
    ("hsk", "HSK备考", "آمادگی HSK", "🏆", "blue", "شش سطح، مسیر مشخص و پیشرفت قابل اندازهگیری."),
]

DECK_SIZE = 12
STREAK_TO_LEARN = 2
DAILY_GOAL = 10

PROFILE_SECTIONS = [
    ("overview", "پروفایل من", "我的资料", "🐼", "profile"),
    ("progress", "پیشرفت من", "我的进度", "📈", "profile-progress"),
    ("achievements", "دستاوردها", "成就", "🏅", "profile-achievements"),
    ("history", "تاریخچه یادگیری", "学习记录", "📜", "profile-history"),
    ("goals", "اهداف یادگیری", "学习目标", "🎯", "profile-goals"),
    ("favorites", "علاقه‌مندی‌ها", "收藏", "💗", "profile-favorites"),
    ("settings", "تنظیمات حساب", "账户设置", "⚙️", "profile-settings"),
]
PROFILE_SECTION_KEYS = {section[0] for section in PROFILE_SECTIONS}


def parse_level(raw):
    return int(raw) if raw and raw.isdigit() and 1 <= int(raw) <= 6 else None


def level_stats():
    counts = {
        row["hsk_level"]: row["n"]
        for row in VocabularyItem.objects.values("hsk_level").annotate(n=Count("id"))
    }
    total = sum(counts.values())
    peak = max(counts.values(), default=0) or 1

    levels = []
    for number, _label in HSK_CHOICES:
        count = counts.get(number, 0)
        levels.append(
            {
                "number": number,
                "name": LEVEL_INFO[number]["name"],
                "desc": LEVEL_INFO[number]["desc"],
                "count": count,
                "percent": round(count / peak * 100),
            }
        )
    return levels, total


def mark_favorites(words, user):
    if not user.is_authenticated:
        return list(words)
    favorite_ids = set(Favorite.objects.filter(user=user).values_list("word_id", flat=True))
    result = []
    for word in words:
        word.is_favorite = word.id in favorite_ids
        result.append(word)
    return result


def user_stats(user):
    if not user.is_authenticated:
        return {
            "learned": 0, "reviewed": 0, "favorites": 0, "points": 0,
            "streak_days": 0, "today_count": 0, "goal_percent": 0,
            "goal_remaining": DAILY_GOAL, "activity_days": set(),
        }

    reviews = Review.objects.filter(user=user)
    learned = reviews.filter(is_known=True).count()
    reviewed = reviews.count()
    correct = reviews.aggregate(total=Sum("times_known"))["total"] or 0
    today = timezone.localdate()
    today_count = reviews.filter(last_reviewed__date=today).count()
    activity_days = set(reviews.values_list("last_reviewed__date", flat=True))

    streak_days = 0
    cursor = today if today in activity_days else today - timedelta(days=1)
    while cursor in activity_days:
        streak_days += 1
        cursor -= timedelta(days=1)

    return {
        "learned": learned,
        "reviewed": reviewed,
        "favorites": Favorite.objects.filter(user=user).count(),
        "points": learned * 50 + correct * 5,
        "streak_days": streak_days,
        "today_count": today_count,
        "goal_percent": min(100, round(today_count / DAILY_GOAL * 100)),
        "goal_remaining": max(0, DAILY_GOAL - today_count),
        "activity_days": activity_days,
    }


def daily_word(user):
    pool = list(VocabularyItem.objects.exclude(english=""))
    if not pool:
        pool = list(VocabularyItem.objects.all())
    if not pool:
        return None
    word = pool[timezone.localdate().toordinal() % len(pool)]
    mark_favorites([word], user)
    word.radical = RADICALS.get(word.hanzi, "—")
    return word


def build_quiz(level=None, mode="meaning", size=5):
    queryset = VocabularyItem.objects.all()
    if level:
        queryset = queryset.filter(hsk_level=level)

    words = list(queryset.order_by("?")[:size])
    all_translations = list(
        VocabularyItem.objects.exclude(id__in=[w.id for w in words]).values_list("translation", flat=True)
    )
    random.shuffle(all_translations)

    questions = []
    for index, word in enumerate(words):
        distractors = []
        for translation in all_translations:
            if translation != word.translation and translation not in distractors:
                distractors.append(translation)
            if len(distractors) == 3:
                break
        choices = distractors + [word.translation]
        random.shuffle(choices)
        questions.append(
            {
                "number": index + 1,
                "id": word.id,
                "hanzi": word.hanzi,
                "pinyin": word.pinyin,
                "answer": word.translation,
                "choices": choices,
                "example": word.example or "",
                "level": word.hsk_level,
            }
        )
    return questions


class VocabularyListAPIView(generics.ListCreateAPIView):
    serializer_class = VocabularySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        queryset = VocabularyItem.objects.all()
        level = parse_level(self.request.query_params.get("level", ""))
        if level:
            queryset = queryset.filter(hsk_level=level)
        query = self.request.query_params.get("q", "").strip()
        if query:
            queryset = queryset.filter(translation__icontains=query) | queryset.filter(
                hanzi__icontains=query
            ) | queryset.filter(pinyin__icontains=query)
        return queryset


def signup(request):
    if request.user.is_authenticated:
        return redirect("home")
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend="vocabularies.backends.EmailOrUsernameBackend")
            return redirect("onboarding")
    else:
        form = SignUpForm()
    return render(request, "registration/signup.html", {"form": form})


@login_required
def onboarding(request):
    profile, _created = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={"onboarding_completed": request.user.is_staff},
    )
    if profile.onboarding_completed:
        return redirect("home")

    if request.method == "POST" and request.POST.get("skip"):
        profile.onboarding_completed = True
        profile.save()
        messages.info(request, "می‌توانی هر وقت خواستی از بخش پروفایل، مسیرت را دقیق‌تر کنی.")
        return redirect("home")

    if request.method == "POST":
        form = OnboardingForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            profile.onboarding_completed = True
            profile.save()
            messages.success(
                request,
                f"خوش آمدی {profile.name}! مسیر HSK {profile.target_hsk} برایت آماده است.",
            )
            return redirect("home")
    else:
        form = OnboardingForm(instance=profile)

    steps = [
        {
            "name": "prior_study",
            "field": form["prior_study"],
            "title": "پیش از این چقدر چینی خوانده‌ای؟",
            "subtitle": "از همان‌جایی شروع کن که هستی.",
        },
        {
            "name": "current_level",
            "field": form["current_level"],
            "title": "الان خودت را در کدام سطح می‌بینی؟",
            "subtitle": "سطح را بعداً هم می‌توانی عوض کنی.",
        },
        {
            "name": "goal",
            "field": form["goal"],
            "title": "چرا چینی یاد می‌گیری؟",
            "subtitle": "هدفت را می‌گذاریم کنار مسیرت.",
        },
        {
            "name": "daily_minutes",
            "field": form["daily_minutes"],
            "title": "هر روز چقدر وقت داری؟",
            "subtitle": "برنامه‌ی روزانه‌ات را با همین تنظیم می‌کنیم.",
        },
        {
            "name": "target_hsk",
            "field": form["target_hsk"],
            "title": "تا کدام HSK می‌خواهی بروی؟",
            "subtitle": "آخرین قدمِ این مسیر.",
        },
    ]
    return render(
        request,
        "vocabularies/onboarding.html",
        {"form": form, "profile": profile, "steps": steps},
    )


@login_required
def profile(request, section="overview"):
    """داشبورد شخصی بازیکن؛ هر بخش فرم و داده‌ی واقعی خودش را دارد."""
    if section not in PROFILE_SECTION_KEYS:
        raise Http404("بخش پروفایل پیدا نشد.")

    profile_obj, _created = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={"onboarding_completed": request.user.is_staff},
    )
    form = None

    if request.method == "POST":
        if section == "overview":
            form = ProfileForm(
                request.POST,
                request.FILES,
                instance=profile_obj,
                user=request.user,
            )
            if form.is_valid():
                form.save()
                messages.success(request, "پروفایلت ذخیره شد.")
                return redirect("profile")
        elif section == "goals":
            form = LearningGoalsForm(request.POST, instance=profile_obj)
            if form.is_valid():
                form.save()
                messages.success(request, "اهداف یادگیری‌ات به‌روز شد.")
                return redirect("profile-goals")
        elif section == "settings":
            form = AccountSettingsForm(request.POST, user=request.user)
            if form.is_valid():
                form.save()
                messages.success(request, "تنظیمات حساب ذخیره شد.")
                return redirect("profile-settings")
        else:
            messages.error(request, "این بخش فقط برای مشاهده است.")
            return redirect(f"profile-{section}")

    if form is None:
        if section == "overview":
            form = ProfileForm(instance=profile_obj, user=request.user)
        elif section == "goals":
            form = LearningGoalsForm(instance=profile_obj)
        elif section == "settings":
            form = AccountSettingsForm(user=request.user)

    stats = user_stats(request.user)
    game = build_page(request.user, stats, daily=daily_word(request.user))
    sections = [
        {
            "key": key,
            "label": label,
            "zh": zh,
            "icon": icon,
            "url": reverse(url_name),
            "active": key == section,
        }
        for key, label, zh, icon, url_name in PROFILE_SECTIONS
    ]
    active_section = next(item for item in sections if item["active"])
    target_level = next(
        (
            level
            for level in game["hsk_levels"]
            if level["number"] == profile_obj.target_hsk
        ),
        None,
    )

    context = {
        "form": form,
        "profile": profile_obj,
        "profile_section": section,
        "section_title": active_section["label"],
        "section_template": f"vocabularies/profile/sections/{section}.html",
        "sections": sections,
        "stats": stats,
        "game": game,
        "player": game["player"],
        "metrics": game["metrics"],
        "target_display": profile_obj.get_target_hsk_display(),
        "current_level_display": profile_obj.get_current_level_display(),
        "goal_display": profile_obj.get_goal_display(),
        "prior_study_display": profile_obj.get_prior_study_display(),
        "daily_minutes_display": profile_obj.get_daily_minutes_display(),
        "target_level": target_level,
    }

    if section == "history":
        context["reviews"] = list(
            Review.objects.filter(user=request.user).select_related("word")[:60]
        )
        context["events"] = list(
            LearningEvent.objects.filter(user=request.user).select_related("word")[:40]
        )
    elif section == "favorites":
        favorite_words = [
            favorite.word
            for favorite in Favorite.objects.filter(user=request.user).select_related(
                "word"
            )
        ]
        context["favorites"] = mark_favorites(favorite_words, request.user)

    return render(request, "vocabularies/profile.html", context)


class AccountPasswordChangeView(PasswordChangeView):
    template_name = "registration/password_change_form.html"
    success_url = reverse_lazy("profile")

    def form_valid(self, form):
        messages.success(self.request, "رمز عبور به‌روز شد.")
        return super().form_valid(form)


@login_required
def home(request):
    levels, total = level_stats()
    stats = user_stats(request.user)
    word = daily_word(request.user)
    preview = mark_favorites(
        list(VocabularyItem.objects.order_by("hsk_level", "id")[:8]), request.user
    )

    lessons = []
    for title, icon, difficulty, duration, url_name, query in RECOMMENDED:
        lessons.append(
            {
                "title": title,
                "icon": icon,
                "difficulty": difficulty,
                "duration": duration,
                "url": reverse(url_name) + query,
                "done": stats["reviewed"] > 0 and url_name == "study",
            }
        )

    context = {
        "levels": levels,
        "total": total,
        "stats": stats,
        "daily": word,
        "preview": preview,
        "lessons": lessons,
        "categories": CATEGORIES,
        "motivation": MOTIVATIONS[timezone.localdate().toordinal() % len(MOTIVATIONS)],
        "today": timezone.localdate(),
    }
    return render(request, "vocabularies/home.html", context)


@login_required
def word_list(request):
    levels, total = level_stats()
    current_level = parse_level(request.GET.get("level", ""))
    query = request.GET.get("q", "").strip()
    favorites_only = request.GET.get("fav") == "1"

    words = VocabularyItem.objects.all()
    if current_level:
        words = words.filter(hsk_level=current_level)
    if query:
        words = words.filter(translation__icontains=query) | words.filter(
            hanzi__icontains=query
        ) | words.filter(pinyin__icontains=query) | words.filter(english__icontains=query)
    if favorites_only:
        words = words.filter(favorites__user=request.user)

    words = mark_favorites(list(words), request.user)
    context = {
        "words": words,
        "levels": levels,
        "total": total,
        "current_level": current_level,
        "current_info": LEVEL_INFO.get(current_level) if current_level else None,
        "query": query,
        "favorites_only": favorites_only,
        "stats": user_stats(request.user),
    }
    return render(request, "vocabularies/word_list.html", context)


@login_required
def study(request):
    levels, total = level_stats()
    current_level = parse_level(request.GET.get("level", ""))
    queryset = VocabularyItem.objects.all()
    if current_level:
        queryset = queryset.filter(hsk_level=current_level)

    all_ids = list(queryset.values_list("id", flat=True))
    reviews = Review.objects.filter(user=request.user)
    known_ids = set(reviews.filter(is_known=True).values_list("word_id", flat=True))
    reviewed_ids = set(reviews.values_list("word_id", flat=True))

    fresh = [wid for wid in all_ids if wid not in reviewed_ids]
    learning = [wid for wid in all_ids if wid in reviewed_ids and wid not in known_ids]
    known = [wid for wid in all_ids if wid in known_ids]
    for bucket in (fresh, learning, known):
        random.shuffle(bucket)

    chosen = (fresh + learning + known)[:DECK_SIZE]
    fresh_set = set(fresh)
    words_by_id = VocabularyItem.objects.in_bulk(chosen)
    favorite_ids = set(
        Favorite.objects.filter(user=request.user, word_id__in=chosen).values_list(
            "word_id", flat=True
        )
    )
    deck = []
    for word_id in chosen:
        word = words_by_id[word_id]
        deck.append(
            {
                "id": word.id,
                "hanzi": word.hanzi,
                "pinyin": word.pinyin,
                "translation": word.translation,
                "english": word.english or "",
                "example": word.example or "",
                "level": word.hsk_level,
                "favorite": word.id in favorite_ids,
            }
        )

    context = {
        "deck": deck,
        "levels": levels,
        "total": total,
        "available": len(all_ids),
        "fresh_shown": sum(1 for wid in chosen if wid in fresh_set),
        "current_level": current_level,
        "current_info": LEVEL_INFO.get(current_level) if current_level else None,
        "stats": user_stats(request.user),
    }
    return render(request, "vocabularies/study.html", context)


@login_required
def characters(request):
    words = list(VocabularyItem.objects.order_by("hsk_level", "id")[:40])
    selected = None
    radical = "—"
    if words:
        requested = request.GET.get("word", "")
        selected = next((w for w in words if str(w.id) == requested), None) or words[0]
        mark_favorites([selected], request.user)
        selected.radical = RADICALS.get(selected.hanzi, "—")
        radical = selected.radical

    context = {
        "words": words,
        "selected": selected,
        "radical": radical,
        "stats": user_stats(request.user),
        "all_words": VocabularyItem.objects.count(),
    }
    return render(request, "vocabularies/characters.html", context)


@login_required
def learning_center(request):
    categories = []
    for url_name, zh, fa, icon, color, desc in CATEGORIES:
        categories.append(
            {"url": reverse(url_name), "zh": zh, "fa": fa, "icon": icon, "color": color, "desc": desc}
        )

    stats = user_stats(request.user)
    word = daily_word(request.user)
    game = build_page(request.user, stats, daily=word)

    context = {
        **game,
        "categories": categories,
        "stats": stats,
        "daily": word,
        "levels": game["hsk_levels"],
    }
    return render(request, "vocabularies/learning_center.html", context)


@login_required
def grammar(request):
    return render(
        request,
        "vocabularies/grammar.html",
        {"points": GRAMMAR, "stats": user_stats(request.user)},
    )


@login_required
def speaking(request):
    return render(
        request,
        "vocabularies/speaking.html",
        {"phrases": SPEAKING, "stats": user_stats(request.user)},
    )


@login_required
def reading(request):
    return render(
        request,
        "vocabularies/reading.html",
        {"sentences": READING, "stats": user_stats(request.user)},
    )


@login_required
def listening(request):
    level = parse_level(request.GET.get("level", ""))
    return render(
        request,
        "vocabularies/quiz.html",
        {
            "questions": build_quiz(level, "listening", 5),
            "mode": "listening",
            "current_level": level,
            "stats": user_stats(request.user),
        },
    )


@login_required
def quiz(request):
    level = parse_level(request.GET.get("level", ""))
    return render(
        request,
        "vocabularies/quiz.html",
        {
            "questions": build_quiz(level, "meaning", 5),
            "mode": "meaning",
            "current_level": level,
            "stats": user_stats(request.user),
        },
    )


@login_required
def games(request):
    games_list = [
        {"title": "پنج کلمه", "zh": "词汇小测", "icon": "🧠", "desc": "معنی درست را از چهار گزینه پیدا کن.", "url": reverse("quiz"), "color": "lavender"},
        {"title": "گوش کن و پیدا کن", "zh": "听力游戏", "icon": "🎧", "desc": "صدا را بشنو و معنیاش را انتخاب کن.", "url": reverse("listening"), "color": "blue"},
        {"title": "ورق زدن سریع", "zh": "快速卡片", "icon": "🃏", "desc": "۱۲ کارت، میدونم / نمیدونم.", "url": reverse("study"), "color": "pink"},
        {"title": "نویسندهی کوچک", "zh": "写字游戏", "icon": "✍️", "desc": "کاراکتر را با انگشت یا ماوس بنویس.", "url": reverse("characters"), "color": "mint"},
    ]
    return render(
        request,
        "vocabularies/games.html",
        {"games": games_list, "stats": user_stats(request.user)},
    )


@login_required
def hsk(request):
    levels, total = level_stats()
    reviews = Review.objects.filter(user=request.user)
    learned_ids = set(reviews.filter(is_known=True).values_list("word_id", flat=True))
    progress = {}
    for level in levels:
        level_ids = set(
            VocabularyItem.objects.filter(hsk_level=level["number"]).values_list("id", flat=True)
        )
        done = len(level_ids & learned_ids)
        level["learned"] = done
        level["progress"] = round(done / level["count"] * 100) if level["count"] else 0
        progress[level["number"]] = level["progress"]
    return render(
        request,
        "vocabularies/hsk.html",
        {
            "levels": levels,
            "total": total,
            "progress": progress,
            "stats": user_stats(request.user),
        },
    )


@login_required
def my_learning(request):
    stats = user_stats(request.user)
    reviews = list(
        Review.objects.filter(user=request.user).select_related("word")[:40]
    )
    favorite_words = [
        fav.word for fav in Favorite.objects.filter(user=request.user).select_related("word")
    ]
    favorites = mark_favorites(favorite_words, request.user)
    return render(
        request,
        "vocabularies/my_learning.html",
        {"stats": stats, "reviews": reviews, "favorites": favorites},
    )


@login_required
def submit_review(request):
    try:
        payload = json.loads(request.body or "{}")
        word_id = int(payload["word_id"])
        known = bool(payload["known"])
    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        return JsonResponse({"ok": False, "error": "invalid payload"}, status=400)

    word = VocabularyItem.objects.filter(pk=word_id).first()
    if word is None:
        return JsonResponse({"ok": False, "error": "word not found"}, status=404)

    review, _created = Review.objects.get_or_create(user=request.user, word=word)
    review.times_seen += 1
    if known:
        review.times_known += 1
        review.streak += 1
        review.is_known = review.streak >= STREAK_TO_LEARN
    else:
        review.streak = 0
        review.is_known = False
    review.save()

    mode = payload.get("mode", "")
    kind = {
        "listening": LearningEvent.KIND_LISTENING,
        "quiz": LearningEvent.KIND_QUIZ,
    }.get(mode, LearningEvent.KIND_STUDY)
    log_event(request.user, kind, ref=str(word.id), word=word)
    awarded = sync_daily_quests(request.user)

    return JsonResponse(
        {
            "ok": True,
            "streak": review.streak,
            "is_known": review.is_known,
            "times_seen": review.times_seen,
            "awarded": awarded,
        }
    )


ALLOWED_EVENT_KINDS = {
    LearningEvent.KIND_GRAMMAR,
    LearningEvent.KIND_CHARACTER,
    LearningEvent.KIND_SPEAKING,
    LearningEvent.KIND_READING,
    LearningEvent.KIND_STUDY_DONE,
    LearningEvent.KIND_QUIZ_DONE,
    LearningEvent.KIND_LISTENING_DONE,
}
REF_REQUIRED_KINDS = {
    LearningEvent.KIND_GRAMMAR,
    LearningEvent.KIND_CHARACTER,
    LearningEvent.KIND_SPEAKING,
    LearningEvent.KIND_READING,
}


@login_required
@require_POST
def record_event(request):
    """ثبت رویداد واقعی یادگیری؛ پاداش و XP فقط در سرور محاسبه می‌شود."""
    try:
        payload = json.loads(request.body or "{}")
        kind = payload.get("kind", "")
        ref = str(payload.get("ref", "")).strip()[:80]
    except (TypeError, ValueError, json.JSONDecodeError):
        return JsonResponse({"ok": False, "error": "invalid payload"}, status=400)

    if kind not in ALLOWED_EVENT_KINDS:
        return JsonResponse({"ok": False, "error": "invalid kind"}, status=400)
    if kind in REF_REQUIRED_KINDS and not ref:
        return JsonResponse({"ok": False, "error": "missing ref"}, status=400)

    event = log_event(request.user, kind, ref=ref)
    awarded = sync_daily_quests(request.user)
    return JsonResponse(
        {
            "ok": True,
            "logged": event is not None,
            "awarded": awarded,
        }
    )


@login_required
@require_POST
def toggle_favorite(request):
    try:
        payload = json.loads(request.body or "{}")
        word_id = int(payload["word_id"])
    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        return JsonResponse({"ok": False, "error": "invalid payload"}, status=400)

    word = VocabularyItem.objects.filter(pk=word_id).first()
    if word is None:
        return JsonResponse({"ok": False, "error": "word not found"}, status=404)

    favorite = Favorite.objects.filter(user=request.user, word=word).first()
    if favorite:
        favorite.delete()
        favorited = False
    else:
        Favorite.objects.create(user=request.user, word=word)
        favorited = True

    return JsonResponse(
        {
            "ok": True,
            "favorited": favorited,
            "count": Favorite.objects.filter(user=request.user).count(),
        }
    )
