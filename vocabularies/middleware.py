from django.shortcuts import redirect
from django.urls import reverse

# مسیرهایی که کاربر نیمه‌آنبورد‌شده باید بتواند ببیند.
ALLOWED_PREFIXES = (
    "/onboarding/",
    "/profile/",
    "/login/",
    "/signup/",
    "/logout/",
    "/password-reset/",
    "/admin/",
    "/static/",
    "/media/",
    "/api/",
)


class OnboardingMiddleware:
    """کاربران تازه را تا تکمیل آنبوردینگ به صفحه‌ی خوش‌آمد هدایت می‌کند."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            profile = getattr(user, "profile", None)
            if profile is not None and not profile.onboarding_completed:
                path = request.path_info
                if not path.startswith(ALLOWED_PREFIXES):
                    return redirect(reverse("onboarding"))
        return self.get_response(request)
