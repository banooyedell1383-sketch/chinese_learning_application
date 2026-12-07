from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import UserProfile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def ensure_user_profile(sender, instance, created, raw=False, **kwargs):
    """برای هر کاربر تازه یک پروفایل بساز؛ کاربران ادمین از آنبوردینگ معاف‌اند."""
    if raw or not created:
        return
    UserProfile.objects.get_or_create(
        user=instance,
        defaults={"onboarding_completed": instance.is_staff},
    )
