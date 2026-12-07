"""موتور بازی‌سازی مرکز یادگیری.

همه‌ی XP، سطح بازیکن، مأموریت‌ها، دستاوردها و درصد مناطق از داده‌ی واقعی
کاربر ساخته می‌شوند. مرورگر فقط «رویداد» می‌فرستد؛ مقدار پاداش را سرور تعیین
می‌کند و برای هر مأموریت در هر روز فقط یک‌بار XP می‌دهد.
"""

from django.db import transaction
from django.db.models import Count, Sum
from django.urls import reverse
from django.utils import timezone

from .content import GRAMMAR, RECOMMENDED, SPEAKING
from .models import LearningEvent, QuestCompletion, Review, VocabularyItem

LEVEL_NAMES = [
    "مسافر تازه‌کار",
    "کاوشگر کوچک",
    "رهرو پاندا",
    "ماجراجوی واژه‌ها",
    "ستاره‌ی کاراکترها",
    "استاد باغ چینی",
    "افسانه‌ی جاده‌ی ابریشم",
    "نگهبان معبد واژه‌ها",
    "قهرمان هزار سلام",
    "امپراتور یادگیری",
]

HSK_NAMES = {
    1: "مبتدی",
    2: "ابتدایی",
    3: "متوسط",
    4: "متوسط به بالا",
    5: "پیشرفته",
    6: "تسلط",
}

# مأموریت‌های روزانه؛ target بر اساس رویدادهای واقعی همان روز سنجیده می‌شود.
QUESTS = [
    {
        "key": "words",
        "zh": "词汇",
        "title": "۵ واژه را مرور کن",
        "desc": "با فلش‌کارت، کوییز یا شنیدن، پنج واژه‌ی امروز را ببین.",
        "icon": "📖",
        "target": 5,
        "xp": 20,
        "color": "pink",
    },
    {
        "key": "characters",
        "zh": "汉字",
        "title": "۵ کاراکتر ببین",
        "desc": "در واژه‌های امروزت پنج کاراکتر چینی یکتا مرور کن.",
        "icon": "🈶",
        "target": 5,
        "xp": 15,
        "color": "lavender",
    },
    {
        "key": "quiz",
        "zh": "小测",
        "title": "۵ سؤال کوییز",
        "desc": "پنج سؤال词汇小测 را جواب بده.",
        "icon": "🧠",
        "target": 5,
        "xp": 20,
        "color": "blue",
    },
    {
        "key": "listening",
        "zh": "听力",
        "title": "۳ پاسخ شنیداری",
        "desc": "سه سؤال از تمرین شنیدن را کامل کن.",
        "icon": "🎧",
        "target": 3,
        "xp": 25,
        "color": "mint",
    },
    {
        "key": "grammar",
        "zh": "语法",
        "title": "یک درس دستور",
        "desc": "یک درس از آکادمی دستور را باز کن و بخوان.",
        "icon": "🧩",
        "target": 1,
        "xp": 15,
        "color": "peach",
    },
]

ACTIVITIES = [
    {
        "key": "flashcards",
        "title": "فلش‌کارت واژه",
        "zh": "词汇卡",
        "desc": "۱۲ کارت با تکرار فاصله‌دار",
        "icon": "🃏",
        "color": "pink",
        "url_name": "study",
        "anchor": "",
    },
    {
        "key": "writing",
        "title": "تمرین نوشتن",
        "zh": "写字",
        "desc": "روی تخته‌ی کاراکتر بنویس",
        "icon": "✍️",
        "color": "lavender",
        "url_name": "characters",
        "anchor": "",
    },
    {
        "key": "word",
        "title": "واژه‌ی امروز",
        "zh": "每日一词",
        "desc": "یک واژه با جمله و تلفظ",
        "icon": "🌼",
        "color": "peach",
        "url_name": "",
        "anchor": "#daily-word",
    },
    {
        "key": "grammar",
        "title": "چالش دستور",
        "zh": "语法挑战",
        "desc": "ساختارهای کاربردی چینی",
        "icon": "🧩",
        "color": "blue",
        "url_name": "grammar",
        "anchor": "",
    },
    {
        "key": "listening",
        "title": "تمرین شنیدن",
        "zh": "听力",
        "desc": "صدا را بشنو و معنی را بزن",
        "icon": "🎧",
        "color": "mint",
        "url_name": "listening",
        "anchor": "",
    },
    {
        "key": "reading",
        "title": "داستان‌های کوتاه",
        "zh": "阅读",
        "desc": "جمله بخوان و ترجمه را باز کن",
        "icon": "📜",
        "color": "lavender",
        "url_name": "reading",
        "anchor": "",
    },
    {
        "key": "quiz",
        "title": "کوییز تعاملی",
        "zh": "互动小测",
        "desc": "چهار گزینه با توضیح فوری",
        "icon": "🧠",
        "color": "pink",
        "url_name": "quiz",
        "anchor": "",
    },
]

REGION_DEFS = [
    {
        "key": "characters",
        "zh": "汉字城",
        "fa": "پادشاهی کاراکترها",
        "desc": "کاراکتر، رادیکال و ترتیب قلم را کشف کن.",
        "features": ["کاراکترهای پایه", "ریشه‌شناسی", "تمرین نوشتن"],
        "icon": "🏯",
        "color": "lavender",
        "url_name": "characters",
        "x": 15,
        "y": 70,
    },
    {
        "key": "vocabulary",
        "zh": "词汇花园",
        "fa": "باغ واژه‌ها",
        "desc": "واژه‌های تازه را با فلش‌کارت و تکرار فاصله‌دار بکار.",
        "features": ["فلش‌کارت", "واژه‌ی روز", "کوییز واژه"],
        "icon": "🌸",
        "color": "pink",
        "url_name": "word-list",
        "x": 31,
        "y": 38,
    },
    {
        "key": "grammar",
        "zh": "语法学院",
        "fa": "آکادمی دستور",
        "desc": "ساختار جمله‌ها را قدم به قدم یاد بگیر.",
        "features": ["درس‌های ساختاری", "جمله‌ی نمونه", "توضیح فارسی"],
        "icon": "📜",
        "color": "blue",
        "url_name": "grammar",
        "x": 47,
        "y": 69,
    },
    {
        "key": "listening",
        "zh": "听力森林",
        "fa": "جنگل شنیدن",
        "desc": "در سکوت بامبو، گوش دادن را تمرین کن.",
        "features": ["صوت پرسش", "چهار گزینه", "ثبت پیشرفت"],
        "icon": "🌲",
        "color": "mint",
        "url_name": "listening",
        "x": 63,
        "y": 37,
    },
    {
        "key": "speaking",
        "zh": "口语村",
        "fa": "دهکده گفتار",
        "desc": "جمله‌های روزمره را بگو و صدای خودت را بشنو.",
        "features": ["تلفظ الگو", "ضبط صدا", "جمله‌های کاربردی"],
        "icon": "🏘️",
        "color": "peach",
        "url_name": "speaking",
        "x": 79,
        "y": 68,
    },
    {
        "key": "hsk",
        "zh": "HSK城堡",
        "fa": "قلعه‌ی HSK",
        "desc": "شش ایستگاه آمادگی آزمون با پیشرفت واقعی.",
        "features": ["HSK ۱ تا ۶", "واژه‌های هر سطح", "گزارش پیشرفت"],
        "icon": "🏰",
        "color": "lavender",
        "url_name": "hsk",
        "x": 84,
        "y": 30,
    },
]

_KIND_LABEL = dict(LearningEvent.KIND_CHOICES)


def log_event(user, kind, ref="", word=None, day=None):
    """یک رویداد واقعی را ثبت می‌کند؛ رویداد تکراری همان روز نادیده گرفته می‌شود."""
    if kind not in _KIND_LABEL:
        return None
    day = day or timezone.localdate()
    ref = (ref or "")[:80]
    if ref and LearningEvent.objects.filter(
        user=user, kind=kind, day=day, ref=ref
    ).exists():
        return None
    return LearningEvent.objects.create(
        user=user, kind=kind, ref=ref, word=word, day=day
    )


def _is_hanzi(char):
    return "\u4e00" <= char <= "\u9fff"


def _band(learned):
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


def daily_event_progress(user, day=None):
    """پیشرفت خام مأموریت‌های امروز از رویدادهای ثبت‌شده."""
    day = day or timezone.localdate()
    events = LearningEvent.objects.filter(user=user, day=day)
    word_events = list(
        events.filter(kind__in=LearningEvent.WORD_KINDS).select_related("word")
    )

    word_ids = {event.word_id for event in word_events if event.word_id}
    seen_chars = set()
    for event in word_events:
        if event.word:
            seen_chars.update(ch for ch in event.word.hanzi if _is_hanzi(ch))

    def _distinct(kind):
        return (
            events.filter(kind=kind)
            .exclude(ref="")
            .values("ref")
            .distinct()
            .count()
        )

    return {
        "words": len(word_ids),
        "characters": len(seen_chars),
        "quiz": _distinct(LearningEvent.KIND_QUIZ),
        "listening": _distinct(LearningEvent.KIND_LISTENING),
        "grammar": _distinct(LearningEvent.KIND_GRAMMAR),
    }


def sync_daily_quests(user, day=None):
    """مأموریت‌های کامل‌شده را یک‌بار ثبت و پاداششان را قطعی می‌کند."""
    day = day or timezone.localdate()
    progress = daily_event_progress(user, day)
    awarded = []
    with transaction.atomic():
        for quest in QUESTS:
            if progress.get(quest["key"], 0) < quest["target"]:
                continue
            completion, created = QuestCompletion.objects.get_or_create(
                user=user,
                quest_key=quest["key"],
                day=day,
                defaults={"xp": quest["xp"]},
            )
            if created:
                awarded.append(
                    {
                        "key": quest["key"],
                        "title": quest["title"],
                        "xp": completion.xp,
                        "icon": quest["icon"],
                    }
                )
    return awarded


def daily_quests(user, day=None):
    day = day or timezone.localdate()
    progress = daily_event_progress(user, day)
    completed = set(
        QuestCompletion.objects.filter(user=user, day=day).values_list(
            "quest_key", flat=True
        )
    )
    quests = []
    for quest in QUESTS:
        done = quest["key"] in completed
        current = min(progress.get(quest["key"], 0), quest["target"])
        if done:
            current = quest["target"]
        quests.append(
            {
                **quest,
                "progress": current,
                "percent": round(current / quest["target"] * 100),
                "done": done,
            }
        )
    return quests


def learning_metrics(user):
    reviews = Review.objects.filter(user=user)
    learned = reviews.filter(is_known=True).count()
    reviewed = reviews.count()
    correct = reviews.aggregate(total=Sum("times_known"))["total"] or 0
    events = LearningEvent.objects.filter(user=user)

    def _distinct(kind):
        return (
            events.filter(kind=kind)
            .exclude(ref="")
            .values("ref")
            .distinct()
            .count()
        )

    word_events = events.filter(kind__in=LearningEvent.WORD_KINDS).select_related("word")
    seen_chars = set()
    for review in reviews.select_related("word"):
        seen_chars.update(ch for ch in review.word.hanzi if _is_hanzi(ch))
    for event in word_events:
        if event.word:
            seen_chars.update(ch for ch in event.word.hanzi if _is_hanzi(ch))

    return {
        "learned": learned,
        "reviewed": reviewed,
        "correct": correct,
        "favorites": user.favorites.count(),
        "seen_chars": len(seen_chars),
        "grammar_lessons": _distinct(LearningEvent.KIND_GRAMMAR),
        "listening_words": _distinct(LearningEvent.KIND_LISTENING),
        "speaking_phrases": _distinct(LearningEvent.KIND_SPEAKING),
        "reading_sentences": _distinct(LearningEvent.KIND_READING),
        "study_sessions": events.filter(kind=LearningEvent.KIND_STUDY_DONE).count(),
        "quiz_sessions": events.filter(kind=LearningEvent.KIND_QUIZ_DONE).count(),
        "listening_sessions": events.filter(
            kind=LearningEvent.KIND_LISTENING_DONE
        ).count(),
        "quests_completed": QuestCompletion.objects.filter(user=user).count(),
    }


def quest_xp(user):
    return (
        QuestCompletion.objects.filter(user=user).aggregate(total=Sum("xp"))["total"]
        or 0
    )


def compute_xp(user, metrics=None):
    """XP از داده‌ی واقعی مرور + پاداش مأموریت‌های تأییدشده در سرور."""
    metrics = metrics or learning_metrics(user)
    base = metrics["learned"] * 50 + metrics["correct"] * 5
    return base + quest_xp(user)


def player_level(xp):
    """سطح با منحنی نرم؛ هر سطح به‌مرور XP بیشتری می‌خواهد."""
    level = 1
    while 60 * level**2 <= xp:
        level += 1
    floor = 60 * (level - 1) ** 2
    ceiling = 60 * level**2
    into = xp - floor
    step = ceiling - floor
    return {
        "level": level,
        "name": LEVEL_NAMES[min(level, len(LEVEL_NAMES)) - 1],
        "xp": xp,
        "into": into,
        "step": step,
        "percent": round(into / step * 100) if step else 0,
        "to_next": max(0, step - into),
    }


def _level_counts():
    return {
        row["hsk_level"]: row["n"]
        for row in VocabularyItem.objects.values("hsk_level").annotate(n=Count("id"))
    }


def build_hsk_levels(user, metrics):
    counts = _level_counts()
    learned_ids = set(
        Review.objects.filter(user=user, is_known=True).values_list(
            "word_id", flat=True
        )
    )
    learned_by_level = {}
    for word_id, level in VocabularyItem.objects.values_list("id", "hsk_level"):
        if word_id in learned_ids:
            learned_by_level[level] = learned_by_level.get(level, 0) + 1

    levels = []
    for number in range(1, 7):
        total = counts.get(number, 0)
        done = learned_by_level.get(number, 0)
        percent = round(done / total * 100) if total else 0
        if percent >= 100 and total:
            status = "complete"
            status_fa = "تکمیل شده"
        elif done:
            status = "active"
            status_fa = "در حال یادگیری"
        else:
            status = "open"
            status_fa = "باز برای شروع"
        levels.append(
            {
                "number": number,
                "name": HSK_NAMES[number],
                "total": total,
                "learned": done,
                "percent": percent,
                "status": status,
                "status_fa": status_fa,
                "url": reverse("study") + f"?level={number}",
                "words_url": reverse("word-list") + f"?level={number}",
            }
        )
    return levels


def build_regions(metrics, band):
    total_words = VocabularyItem.objects.count() or 1
    total_chars = (
        len(
            {
                char
                for hanzi in VocabularyItem.objects.values_list("hanzi", flat=True)
                for char in hanzi
                if _is_hanzi(char)
            }
        )
        or 1
    )

    pct = {
        "characters": round(metrics["seen_chars"] / total_chars * 100),
        "vocabulary": round(metrics["learned"] / total_words * 100),
        "grammar": round(metrics["grammar_lessons"] / len(GRAMMAR) * 100),
        "listening": round(metrics["listening_words"] / total_words * 100),
        "speaking": round(metrics["speaking_phrases"] / len(SPEAKING) * 100),
        "hsk": round(metrics["learned"] / total_words * 100),
    }

    regions = []
    for region in REGION_DEFS:
        percent = max(0, min(100, pct[region["key"]]))
        if percent >= 100:
            state, state_fa = "complete", "تکمیل شده"
        elif percent > 0:
            state, state_fa = "active", "در حال یادگیری"
        else:
            state, state_fa = "open", "آماده‌ی شروع"

        # قلعه‌ی HSK تا اولین واژه‌ی یادگرفته‌شده قفل است؛ بقیه از ابتدا بازند.
        locked = region["key"] == "hsk" and metrics["learned"] == 0
        regions.append(
            {
                **region,
                "percent": percent,
                "state": state,
                "state_fa": state_fa,
                "locked": locked,
                "lock_reason": "پس از یادگرفتن اولین واژه باز می‌شود."
                if locked
                else "",
                "recommended": region["key"] == {
                    1: "characters",
                    2: "vocabulary",
                    3: "grammar",
                    4: "listening",
                    5: "speaking",
                    6: "hsk",
                }.get(band, "vocabulary"),
                "url": reverse(region["url_name"]),
            }
        )
    return regions


def build_achievements(metrics, stats, hsk_levels):
    completed_levels = sum(1 for level in hsk_levels if level["percent"] >= 100)
    defs = [
        {
            "key": "first_steps",
            "title": "اولین قدم",
            "desc": "اولین مرور واژه‌ات را ثبت کن.",
            "icon": "👣",
            "current": metrics["reviewed"],
            "target": 1,
        },
        {
            "key": "word_collector",
            "title": "جمع‌کننده‌ی واژه",
            "desc": "۵۰ واژه را یاد بگیر.",
            "icon": "📚",
            "current": metrics["learned"],
            "target": 50,
        },
        {
            "key": "character_explorer",
            "title": "کاوشگر کاراکتر",
            "desc": "۵۰ کاراکتر چینی یکتا ببین.",
            "icon": "🈶",
            "current": metrics["seen_chars"],
            "target": 50,
        },
        {
            "key": "grammar_master",
            "title": "استاد دستور",
            "desc": "۵ درس دستور را مطالعه کن.",
            "icon": "🧩",
            "current": metrics["grammar_lessons"],
            "target": 5,
        },
        {
            "key": "listening_hero",
            "title": "قهرمان شنیدن",
            "desc": "۱۰ واژه را در حالت شنیداری پاسخ بده.",
            "icon": "🎧",
            "current": metrics["listening_words"],
            "target": 10,
        },
        {
            "key": "seven_day_streak",
            "title": "هفت‌روزه‌ی پیوسته",
            "desc": "هفت روز پشت سر هم مطالعه کن.",
            "icon": "🔥",
            "current": stats["streak_days"],
            "target": 7,
        },
        {
            "key": "hsk_explorer",
            "title": "کاوشگر HSK",
            "desc": "یک سطح HSK را کامل کن.",
            "icon": "🏆",
            "current": completed_levels,
            "target": 1,
        },
    ]
    achievements = []
    for item in defs:
        current = min(item["current"], item["target"])
        achievements.append(
            {
                **item,
                "current": current,
                "earned": item["current"] >= item["target"],
                "percent": round(current / item["target"] * 100),
            }
        )
    return achievements


def build_garden(metrics, stats):
    flowers = metrics["learned"]
    sprouts = max(0, metrics["reviewed"] - metrics["learned"])
    stars = metrics["quests_completed"]
    lanterns = stats["streak_days"]

    visible = []
    visible += [{"type": "flower", "icon": "🌸"} for _ in range(min(flowers, 10))]
    visible += [{"type": "sprout", "icon": "🌱"} for _ in range(min(sprouts, 6))]
    visible += [{"type": "star", "icon": "⭐"} for _ in range(min(stars, 8))]
    visible += [{"type": "lantern", "icon": "🏮"} for _ in range(min(lanterns, 4))]

    return {
        "flowers": flowers,
        "sprouts": sprouts,
        "stars": stars,
        "lanterns": lanterns,
        "visible": visible,
        "empty": not visible,
    }


def build_continue(user, hsk_levels, band):
    last = (
        Review.objects.filter(user=user)
        .select_related("word")
        .order_by("-last_reviewed")
        .first()
    )
    levels_by_number = {level["number"]: level for level in hsk_levels}

    if last:
        level = last.word.hsk_level
        info = levels_by_number[level]
        title = f"واژه‌های HSK {level}"
        lesson = f"ادامه‌ی مرور «{last.word.hanzi}»"
        region = "باغ واژه‌ها"
        url = reverse("study") + f"?level={level}"
        percent = info["percent"]
        activity = last.last_reviewed
    else:
        title = "اولین ماجراجویی"
        lesson = "با یک دسته فلش‌کارت تازه شروع کن"
        region = "دروازه‌ی آغاز"
        url = reverse("study") + "?level=1"
        percent = 0
        activity = None

    recommended = RECOMMENDED[min(band, len(RECOMMENDED)) - 1]
    return {
        "has_history": bool(last),
        "title": title,
        "lesson": lesson,
        "region": region,
        "url": url,
        "percent": percent,
        "activity": activity,
        "duration": recommended[3],
        "next_title": recommended[0],
    }


def build_activities():
    activities = []
    for item in ACTIVITIES:
        if item["url_name"]:
            url = reverse(item["url_name"])
        else:
            url = ""
        activities.append({**item, "url": url + item["anchor"]})
    return activities


def build_page(user, stats, daily=None, day=None):
    day = day or timezone.localdate()
    awarded = sync_daily_quests(user, day)
    quests = daily_quests(user, day)
    metrics = learning_metrics(user)
    xp = compute_xp(user, metrics)
    player = player_level(xp)
    hsk_levels = build_hsk_levels(user, metrics)
    band = _band(metrics["learned"])

    return {
        "day": day,
        "awarded_quests": awarded,
        "awarded_xp": sum(item["xp"] for item in awarded),
        "quests": quests,
        "quests_done": sum(1 for quest in quests if quest["done"]),
        "metrics": metrics,
        "player": player,
        "regions": build_regions(metrics, band),
        "hsk_levels": hsk_levels,
        "achievements": build_achievements(metrics, stats, hsk_levels),
        "garden": build_garden(metrics, stats),
        "continue_info": build_continue(user, hsk_levels, band),
        "activities": build_activities(),
        "daily": daily,
        "today": day,
    }
