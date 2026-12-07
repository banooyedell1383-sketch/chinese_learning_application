from django.contrib import admin

from .models import (
    Favorite,
    LearningEvent,
    QuestCompletion,
    Review,
    UserProfile,
    VocabularyItem,
)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "display_name",
        "current_level",
        "target_hsk",
        "goal",
        "daily_minutes",
        "onboarding_completed",
        "updated_at",
    )
    list_filter = ("current_level", "target_hsk", "goal", "onboarding_completed")
    search_fields = ("user__username", "user__email", "display_name", "bio")
    autocomplete_fields = ("user",)
    list_per_page = 50


@admin.register(VocabularyItem)
class VocabularyItemAdmin(admin.ModelAdmin):
    list_display = ("hanzi", "pinyin", "translation", "english", "hsk_level", "example")
    list_filter = ("hsk_level",)
    search_fields = ("hanzi", "pinyin", "translation", "english")
    list_per_page = 50


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("user", "word", "is_known", "streak", "times_seen", "last_reviewed")
    list_filter = ("is_known", "word__hsk_level")
    search_fields = ("user__username", "word__hanzi", "word__translation")
    autocomplete_fields = ("word",)
    list_per_page = 50


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "word", "created_at")
    search_fields = ("user__username", "word__hanzi")
    autocomplete_fields = ("word",)
    list_per_page = 50


@admin.register(LearningEvent)
class LearningEventAdmin(admin.ModelAdmin):
    list_display = ("user", "kind", "ref", "word", "day", "created_at")
    list_filter = ("kind", "day")
    search_fields = ("user__username", "ref", "word__hanzi")
    autocomplete_fields = ("word",)
    list_per_page = 50


@admin.register(QuestCompletion)
class QuestCompletionAdmin(admin.ModelAdmin):
    list_display = ("user", "quest_key", "day", "xp", "created_at")
    list_filter = ("quest_key", "day")
    search_fields = ("user__username", "quest_key")
    list_per_page = 50
