from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from vocabularies import views
from vocabularies.forms import LoginForm

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),
    path("onboarding/", views.onboarding, name="onboarding"),
    path("profile/", views.profile, name="profile"),
    path("profile/progress/", views.profile, {"section": "progress"}, name="profile-progress"),
    path(
        "profile/achievements/",
        views.profile,
        {"section": "achievements"},
        name="profile-achievements",
    ),
    path("profile/history/", views.profile, {"section": "history"}, name="profile-history"),
    path("profile/goals/", views.profile, {"section": "goals"}, name="profile-goals"),
    path(
        "profile/favorites/",
        views.profile,
        {"section": "favorites"},
        name="profile-favorites",
    ),
    path(
        "profile/settings/",
        views.profile,
        {"section": "settings"},
        name="profile-settings",
    ),
    path(
        "profile/password/",
        views.AccountPasswordChangeView.as_view(),
        name="password_change",
    ),
    path("learn/", views.learning_center, name="learning-center"),
    path("characters/", views.characters, name="characters"),
    path("words/", views.word_list, name="word-list"),
    path("grammar/", views.grammar, name="grammar"),
    path("listening/", views.listening, name="listening"),
    path("speaking/", views.speaking, name="speaking"),
    path("reading/", views.reading, name="reading"),
    path("hsk/", views.hsk, name="hsk"),
    path("games/", views.games, name="games"),
    path("my-learning/", views.my_learning, name="my-learning"),
    path("study/", views.study, name="study"),
    path("quiz/", views.quiz, name="quiz"),
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html",
            authentication_form=LoginForm,
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="registration/password_reset_form.html",
            email_template_name="registration/password_reset_email.html",
            subject_template_name="registration/password_reset_subject.txt",
            success_url=reverse_lazy("password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "password-reset/sent/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="registration/password_reset_done.html"
        ),
        name="password_reset_done",
    ),
    path(
        "password-reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="registration/password_reset_confirm.html",
            success_url=reverse_lazy("password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "password-reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="registration/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),
    path("api/words/", views.VocabularyListAPIView.as_view(), name="api-word-list"),
    path("api/reviews/", views.submit_review, name="submit-review"),
    path("api/events/", views.record_event, name="record-event"),
    path("api/favorites/", views.toggle_favorite, name="toggle-favorite"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
