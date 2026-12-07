import calendar
from datetime import date

from django.contrib.auth.models import AnonymousUser
from django.urls import reverse
from django.utils import timezone

from .content import MOTIVATIONS
from .models import VocabularyItem

NAV_ITEMS = [
    ("home", "首页", "خانه", "🏠", "home"),
    ("learn", "学习中心", "مرکز یادگیری", "📚", "learning-center"),
    ("characters", "汉字", "کاراکتر", "🈶", "characters"),
    ("words", "词汇", "واژه", "📖", "word-list"),
    ("grammar", "语法", "دستور", "🧩", "grammar"),
    ("listening", "听力", "شنیدن", "🎧", "listening"),
    ("speaking", "口语", "گفتار", "💬", "speaking"),
    ("hsk", "HSK", "آمادگی", "🏆", "hsk"),
    ("games", "游戏", "بازی", "🎮", "games"),
    ("my", "我的学习", "یادگیری من", "🌱", "my-learning"),
]

PREFIXES = {
    "words": "/words/",
    "characters": "/characters/",
    "learn": "/learn/",
    "my": "/my-learning/",
}

MONTHS_FA = [
    "ژانویه", "فوریه", "مارس", "آوریل", "مه", "ژوئن",
    "ژوئیه", "اوت", "سپتامبر", "اکتبر", "نوامبر", "دسامبر",
]
WEEKDAYS_FA = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
LEVEL_NAMES = {
    1: "مبتدی",
    2: "ابتدایی",
    3: "متوسط",
    4: "متوسط به بالا",
    5: "پیشرفته",
    6: "تسلط",
}
DAILY_GOAL = 10


def _learner_band(learned):
    if learned >= 80:
        return 6
    if learned >= 60:
        return 5
    if learned >= 40:
        return 4
    if learned >= 25:
        return 3
    if learned >= 10:
        return 2
    return 1


def _month_calendar(activity_days):
    today = timezone.localdate()
    first = today.replace(day=1)
    offset = (first.weekday() - 5) % 7
    last = calendar.monthrange(today.year, today.month)[1]
    cells = [{"blank": True} for _ in range(offset)]
    for day in range(1, last + 1):
        current = date(today.year, today.month, day)
        cells.append(
            {
                "blank": False,
                "day": day,
                "active": current in activity_days,
                "today": current == today,
            }
        )
    return {
        "cells": cells,
        "month": MONTHS_FA[today.month - 1],
        "year": today.year,
        "weekday": WEEKDAYS_FA[today.weekday()],
        "day": today.day,
    }


def portal(request):
    """منو، آمار و ابزارک‌های پوسته را برای همه‌ی صفحه‌ها آماده می‌کند."""
    from .views import daily_word, user_stats

    path = request.path
    nav = []
    for key, label, fa_label, icon, url_name in NAV_ITEMS:
        href = reverse(url_name)
        active = path == href or path.startswith(PREFIXES.get(key, href + "/"))
        nav.append(
            {
                "key": key,
                "label": label,
                "fa": fa_label,
                "icon": icon,
                "url": href,
                "active": active,
            }
        )

    user = getattr(request, "user", None) or AnonymousUser()
    profile = getattr(user, "profile", None) if user.is_authenticated else None
    stats = user_stats(user)
    band = _learner_band(stats["learned"])
    today = timezone.localdate()
    motivation = MOTIVATIONS[today.toordinal() % len(MOTIVATIONS)]

    total_words = VocabularyItem.objects.count()
    progress = round(stats["learned"] / total_words * 100) if total_words else 0

    return {
        "nav_items": nav,
        "site_word_count": total_words,
        "site_favorite_count": stats["favorites"],
        "site_learned_count": stats["learned"],
        "portal_progress": progress,
        "portal_stats": stats,
        "portal_profile": profile,
        "portal_display_name": (profile.display_name or user.username) if profile else user.username,
        "portal_avatar": profile.avatar if profile else "🐼",
        "portal_daily": daily_word(user),
        "portal_calendar": _month_calendar(stats["activity_days"]),
        "portal_level": band,
        "portal_level_name": LEVEL_NAMES[band],
        "portal_goal": DAILY_GOAL,
        "portal_motivation": {
            "zh": motivation[0],
            "pinyin": motivation[1],
            "fa": motivation[2],
        },
        "portal_today": {
            "day": today.day,
            "month": MONTHS_FA[today.month - 1],
            "year": today.year,
            "weekday": WEEKDAYS_FA[today.weekday()],
        },
        "portal_search": request.GET.get("q", "").strip(),
    }
