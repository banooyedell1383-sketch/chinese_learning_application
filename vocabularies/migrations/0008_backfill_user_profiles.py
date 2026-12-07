from django.conf import settings
from django.db import migrations


def backfill_profiles(apps, schema_editor):
    User = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    UserProfile = apps.get_model("vocabularies", "UserProfile")

    for user in User.objects.iterator():
        UserProfile.objects.get_or_create(
            user_id=user.pk,
            defaults={"onboarding_completed": True},
        )


def unbackfill_profiles(apps, schema_editor):
    # Profiles are harmless to keep on reverse; only the flag is reset.
    UserProfile = apps.get_model("vocabularies", "UserProfile")
    UserProfile.objects.update(onboarding_completed=False)


class Migration(migrations.Migration):
    dependencies = [
        ("vocabularies", "0007_userprofile"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(backfill_profiles, unbackfill_profiles),
    ]
