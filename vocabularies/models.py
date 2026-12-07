from django.conf import settings
from django.db import models
from django.utils import timezone

HSK_CHOICES = [(level, f"HSK {level}") for level in range(1, 7)]

HSK_LEVEL_NAMES = {
    1: "مبتدی",
    2: "ابتدایی",
    3: "متوسط",
    4: "متوسط به بالا",
    5: "پیشرفته",
    6: "تسلط",
}

PROFILE_HSK_CHOICES = [
    (level, f"HSK {level} · {HSK_LEVEL_NAMES[level]}") for level in range(1, 7)
]

AVATAR_CHOICES = [
    ("🐼", "پاندای ماجراجو"),
    ("🐱", "گربه‌ی کافه‌ای"),
    ("🐰", "خرگوش ماه"),
    ("🦊", "روباه جادویی"),
    ("🐸", "قورباغه‌ی بامبو"),
    ("🐥", "جوجه‌ی طلایی"),
    ("🐯", "ببر کوچک"),
    ("🐧", "پنگوئن قطبی"),
]

PRIOR_STUDY_CHOICES = [
    ("none", "🌱 تازه شروع می‌کنم"),
    ("basics", "📖 چند واژه و جمله می‌دانم"),
    ("hsk", "🏅 قبلاً HSK خوانده‌ام"),
]

GOAL_CHOICES = [
    ("travel", "✈️ سفر و مکالمه‌ی روزمره"),
    ("exam", "🎯 آمادگی آزمون HSK"),
    ("work", "💼 کار و تجارت"),
    ("culture", "🎬 فیلم، موسیقی و فرهنگ"),
    ("fun", "🎮 برای سرگرمی"),
]

DAILY_MINUTES_CHOICES = [
    (10, "⏱ ۱۰ دقیقه"),
    (15, "⏱ ۱۵ دقیقه"),
    (20, "⏱ ۲۰ دقیقه"),
    (30, "⏱ ۳۰ دقیقه"),
    (45, "⏱ ۴۵ دقیقه"),
    (60, "⏱ ۶۰ دقیقه"),
]


class VocabularyItem(models.Model):
    hanzi = models.CharField(max_length=10, verbose_name="کاراکتر چینی")
    pinyin = models.CharField(max_length=100, verbose_name="پین این")
    translation = models.CharField(max_length=200, verbose_name="ترجمه")
    english = models.CharField(
        max_length=200, blank=True, default="", verbose_name="ترجمه انگلیسی"
    )
    example = models.TextField(blank=True, null=True, verbose_name="جمله")
    hsk_level = models.PositiveSmallIntegerField(
        choices=HSK_CHOICES,
        default=1,
        db_index=True,
        verbose_name="سطح HSK",
    )

    def __str__(self):
        return f"{self.hanzi} ({self.pinyin}) — HSK {self.hsk_level}"

    class Meta:
        verbose_name = "واژه"
        verbose_name_plural = "واژه‌ها"
        ordering = ["hsk_level", "id"]


class UserProfile(models.Model):
    """تنظیمات یادگیری و مشخصات قابل ویرایش هر کاربر."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="کاربر",
    )
    display_name = models.CharField(
        max_length=60, blank=True, default="", verbose_name="نام نمایشی"
    )
    avatar = models.CharField(
        max_length=8,
        choices=AVATAR_CHOICES,
        default="🐼",
        verbose_name="آواتار",
    )
    avatar_image = models.ImageField(
        upload_to="avatars/%Y/%m/",
        blank=True,
        null=True,
        verbose_name="عکس آواتار",
    )
    bio = models.CharField(
        max_length=160, blank=True, default="", verbose_name="درباره‌ی من"
    )
    prior_study = models.CharField(
        max_length=12,
        choices=PRIOR_STUDY_CHOICES,
        default="none",
        verbose_name="پیشینه‌ی یادگیری",
    )
    current_level = models.PositiveSmallIntegerField(
        choices=PROFILE_HSK_CHOICES,
        default=1,
        verbose_name="سطح فعلی",
    )
    goal = models.CharField(
        max_length=12,
        choices=GOAL_CHOICES,
        default="fun",
        verbose_name="هدف یادگیری",
    )
    daily_minutes = models.PositiveSmallIntegerField(
        choices=DAILY_MINUTES_CHOICES,
        default=15,
        verbose_name="زمان روزانه",
    )
    target_hsk = models.PositiveSmallIntegerField(
        choices=PROFILE_HSK_CHOICES,
        default=1,
        verbose_name="هدف HSK",
    )
    onboarding_completed = models.BooleanField(
        default=False,
        verbose_name="آنبوردینگ کامل شده",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ساخت")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="آخرین تغییر")

    class Meta:
        verbose_name = "پروفایل کاربر"
        verbose_name_plural = "پروفایل‌های کاربران"

    def __str__(self):
        return f"{self.display_name or self.user.username} · HSK {self.target_hsk}"

    @property
    def name(self):
        return self.display_name or self.user.username


class Review(models.Model):
    """پیشرفت کاربر روی هر واژه (برای تمرین فلش‌کارت)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="کاربر",
    )
    word = models.ForeignKey(
        VocabularyItem,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="واژه",
    )
    times_seen = models.PositiveIntegerField(default=0, verbose_name="تعداد مرور")
    times_known = models.PositiveIntegerField(default=0, verbose_name="تعداد پاسخ درست")
    streak = models.PositiveIntegerField(default=0, verbose_name="زنجیره‌ی درست")
    is_known = models.BooleanField(default=False, verbose_name="یاد گرفته شده")
    last_reviewed = models.DateTimeField(auto_now=True, verbose_name="آخرین مرور")

    class Meta:
        verbose_name = "مرور"
        verbose_name_plural = "مرورها"
        constraints = [
            models.UniqueConstraint(fields=["user", "word"], name="unique_review_per_user_word"),
        ]
        ordering = ["-last_reviewed"]

    def __str__(self):
        return f"{self.user} → {self.word.hanzi} ({'✓' if self.is_known else '✗'})"


class Favorite(models.Model):
    """واژه‌های ذخیره‌شده توسط هر کاربر."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorites",
        verbose_name="کاربر",
    )
    word = models.ForeignKey(
        VocabularyItem,
        on_delete=models.CASCADE,
        related_name="favorites",
        verbose_name="واژه",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ذخیره")

    class Meta:
        verbose_name = "علاقه‌مندی"
        verbose_name_plural = "علاقه‌مندی‌ها"
        constraints = [
            models.UniqueConstraint(fields=["user", "word"], name="unique_favorite_per_user_word"),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} ♥ {self.word.hanzi}"


class LearningEvent(models.Model):
    """یک رویداد واقعی یادگیری؛ پایه‌ی مأموریت‌ها، دستاوردها و نقشه.

    فقط سرور این رویدادها را می‌سازد و هیچ مقدار XP از سمت مرورگر پذیرفته نمی‌شود.
    """

    KIND_STUDY = "study"
    KIND_QUIZ = "quiz"
    KIND_LISTENING = "listening"
    KIND_GRAMMAR = "grammar"
    KIND_CHARACTER = "character"
    KIND_SPEAKING = "speaking"
    KIND_READING = "reading"
    KIND_STUDY_DONE = "study_done"
    KIND_QUIZ_DONE = "quiz_done"
    KIND_LISTENING_DONE = "listening_done"

    KIND_CHOICES = [
        (KIND_STUDY, "مرور فلش‌کارت"),
        (KIND_QUIZ, "پاسخ کوییز"),
        (KIND_LISTENING, "پاسخ شنیداری"),
        (KIND_GRAMMAR, "درس دستور"),
        (KIND_CHARACTER, "تمرین کاراکتر"),
        (KIND_SPEAKING, "تمرین گفتار"),
        (KIND_READING, "تمرین خواندن"),
        (KIND_STUDY_DONE, "پایان مرور"),
        (KIND_QUIZ_DONE, "پایان کوییز"),
        (KIND_LISTENING_DONE, "پایان شنیداری"),
    ]

    WORD_KINDS = (KIND_STUDY, KIND_QUIZ, KIND_LISTENING)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="learning_events",
        verbose_name="کاربر",
    )
    kind = models.CharField(max_length=24, choices=KIND_CHOICES, verbose_name="نوع رویداد")
    word = models.ForeignKey(
        VocabularyItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="learning_events",
        verbose_name="واژه",
    )
    ref = models.CharField(max_length=80, blank=True, default="", verbose_name="شناسه محتوا")
    day = models.DateField(default=timezone.localdate, db_index=True, verbose_name="روز")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان")

    class Meta:
        verbose_name = "رویداد یادگیری"
        verbose_name_plural = "رویدادهای یادگیری"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "day", "kind"], name="event_user_day_kind_idx"),
        ]

    def __str__(self):
        return f"{self.user} · {self.get_kind_display()} · {self.ref or self.word_id or '—'}"


class QuestCompletion(models.Model):
    """پاداش مأموریت روزانه؛ برای هر کاربر/مأموریت/روز فقط یک‌بار."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="quest_completions",
        verbose_name="کاربر",
    )
    quest_key = models.CharField(max_length=30, verbose_name="کلید مأموریت")
    day = models.DateField(default=timezone.localdate, db_index=True, verbose_name="روز")
    xp = models.PositiveIntegerField(default=0, verbose_name="پاداش XP")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان")

    class Meta:
        verbose_name = "مأموریت کامل‌شده"
        verbose_name_plural = "مأموریت‌های کامل‌شده"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "quest_key", "day"],
                name="unique_quest_award_per_user_day",
            ),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} · {self.quest_key} · {self.day}"
