import io
import shutil
import tempfile

from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from PIL import Image

from .models import AVATAR_CHOICES, UserProfile


@override_settings(
    ALLOWED_HOSTS=["localhost", "testserver"],
    MAILERS={"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}},
)
class AccountFlowTests(TestCase):
    def setUp(self):
        self.client = Client(HTTP_HOST="localhost")

    def make_user(self, username="learner", email="learner@example.com", **extra):
        user = User.objects.create_user(
            username=username,
            email=email,
            password="KawaiiPanda2026!",
            **extra,
        )
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.onboarding_completed = True
        profile.save()
        return user

    def test_signup_creates_profile_and_requires_onboarding(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "newpanda",
                "email": "newpanda@example.com",
                "password1": "KawaiiPanda2026!",
                "password2": "KawaiiPanda2026!",
            },
        )
        self.assertRedirects(response, reverse("onboarding"), fetch_redirect_response=False)

        profile = UserProfile.objects.get(user__username="newpanda")
        self.assertFalse(profile.onboarding_completed)
        self.assertEqual(profile.user.email, "newpanda@example.com")

        # Middleware keeps the new account inside onboarding.
        response = self.client.get(reverse("home"))
        self.assertRedirects(response, reverse("onboarding"), fetch_redirect_response=False)

        response = self.client.post(
            reverse("onboarding"),
            {
                "prior_study": "basics",
                "current_level": "2",
                "goal": "exam",
                "daily_minutes": "20",
                "target_hsk": "3",
            },
        )
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        profile.refresh_from_db()
        self.assertTrue(profile.onboarding_completed)
        self.assertEqual(profile.target_hsk, 3)
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)

    def test_onboarding_can_be_skipped(self):
        user = User.objects.create_user(
            username="skippanda",
            email="skip@example.com",
            password="KawaiiPanda2026!",
        )
        profile, _ = UserProfile.objects.get_or_create(user=user)
        self.assertFalse(profile.onboarding_completed)
        self.client.force_login(user)

        response = self.client.post(reverse("onboarding"), {"skip": "1"})
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        profile.refresh_from_db()
        self.assertTrue(profile.onboarding_completed)

    def test_login_with_email_or_username(self):
        self.make_user()
        response = self.client.post(
            reverse("login"),
            {"username": "learner@example.com", "password": "KawaiiPanda2026!"},
        )
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)

        self.client.post(reverse("logout"))
        response = self.client.post(
            reverse("login"),
            {"username": "learner", "password": "KawaiiPanda2026!"},
        )
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)

    def test_profile_update_changes_account_and_preferences(self):
        user = self.make_user()
        self.client.force_login(user)

        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            reverse("profile"),
            {
                "email": "updated@example.com",
                "display_name": "Panda Tester",
                "avatar": AVATAR_CHOICES[1][0],
                "bio": "یک پاندای مشتاق",
                "prior_study": "basics",
                "current_level": "3",
                "goal": "travel",
                "daily_minutes": "30",
                "target_hsk": "4",
            },
        )
        self.assertRedirects(response, reverse("profile"), fetch_redirect_response=False)

        profile = UserProfile.objects.get(user=user)
        user.refresh_from_db()
        self.assertEqual(user.email, "updated@example.com")
        self.assertEqual(profile.display_name, "Panda Tester")
        self.assertEqual(profile.avatar, AVATAR_CHOICES[1][0])
        self.assertEqual(profile.goal, "travel")
        self.assertEqual(profile.daily_minutes, 30)
        self.assertEqual(profile.target_hsk, 4)

    def test_all_profile_sections_render(self):
        user = self.make_user()
        self.client.force_login(user)
        names = [
            "profile",
            "profile-progress",
            "profile-achievements",
            "profile-history",
            "profile-goals",
            "profile-favorites",
            "profile-settings",
        ]
        for name in names:
            with self.subTest(section=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'aria-label="بخش‌های پروفایل"')

    def test_profile_goals_section_updates_preferences(self):
        user = self.make_user()
        self.client.force_login(user)

        response = self.client.post(
            reverse("profile-goals"),
            {
                "prior_study": "hsk",
                "current_level": "4",
                "goal": "work",
                "daily_minutes": "45",
                "target_hsk": "5",
            },
        )
        self.assertRedirects(
            response, reverse("profile-goals"), fetch_redirect_response=False
        )

        profile = UserProfile.objects.get(user=user)
        self.assertEqual(profile.prior_study, "hsk")
        self.assertEqual(profile.goal, "work")
        self.assertEqual(profile.daily_minutes, 45)
        self.assertEqual(profile.target_hsk, 5)

    def test_profile_settings_section_updates_identity(self):
        user = self.make_user()
        self.client.force_login(user)

        response = self.client.post(
            reverse("profile-settings"),
            {"username": "panda_renamed", "email": "renamed@example.com"},
        )
        self.assertRedirects(
            response, reverse("profile-settings"), fetch_redirect_response=False
        )

        user.refresh_from_db()
        self.assertEqual(user.username, "panda_renamed")
        self.assertEqual(user.email, "renamed@example.com")

    def test_profile_rejects_duplicate_email_and_username(self):
        user = self.make_user()
        other = self.make_user(username="other", email="other@example.com")
        self.client.force_login(user)

        response = self.client.post(
            reverse("profile"),
            {
                "email": other.email,
                "display_name": "Panda",
                "avatar": AVATAR_CHOICES[0][0],
                "bio": "",
                "prior_study": "none",
                "current_level": "1",
                "goal": "fun",
                "daily_minutes": "15",
                "target_hsk": "1",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "این ایمیل قبلاً ثبت شده است.")

        response = self.client.post(
            reverse("profile-settings"),
            {"username": other.username, "email": user.email},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "این نام کاربری قبلاً گرفته شده است.")

    def test_profile_accepts_custom_avatar_upload(self):
        user = self.make_user()
        self.client.force_login(user)
        media_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media_root, ignore_errors=True)

        buffer = io.BytesIO()
        Image.new("RGB", (32, 32), "#FFD5E8").save(buffer, format="PNG")
        upload = SimpleUploadedFile(
            "panda.png", buffer.getvalue(), content_type="image/png"
        )

        with override_settings(MEDIA_ROOT=media_root):
            response = self.client.post(
                reverse("profile"),
                {
                    "email": user.email,
                    "display_name": "Panda",
                    "avatar": AVATAR_CHOICES[0][0],
                    "bio": "",
                    "prior_study": "none",
                    "current_level": "1",
                    "goal": "fun",
                    "daily_minutes": "15",
                    "target_hsk": "1",
                    "avatar_image": upload,
                },
            )

        self.assertRedirects(response, reverse("profile"), fetch_redirect_response=False)
        profile = UserProfile.objects.get(user=user)
        self.assertTrue(profile.avatar_image)
        self.assertTrue(profile.avatar_image.name.endswith(".png"))

    def test_password_change_and_reset(self):
        user = self.make_user()
        self.client.force_login(user)

        response = self.client.post(
            reverse("password_change"),
            {
                "old_password": "KawaiiPanda2026!",
                "new_password1": "KawaiiRabbit2026!",
                "new_password2": "KawaiiRabbit2026!",
            },
        )
        self.assertRedirects(response, reverse("profile"), fetch_redirect_response=False)

        self.client.post(reverse("logout"))
        response = self.client.post(
            reverse("login"),
            {"username": "learner", "password": "KawaiiRabbit2026!"},
        )
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        self.client.post(reverse("logout"))

        user.refresh_from_db()
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        confirm_url = reverse(
            "password_reset_confirm", kwargs={"uidb64": uid, "token": token}
        )
        response = self.client.get(confirm_url, follow=True)
        self.assertEqual(response.status_code, 200)
        post_url = response.redirect_chain[-1][0] if response.redirect_chain else confirm_url

        response = self.client.post(
            post_url,
            {
                "new_password1": "KawaiiMint2026!",
                "new_password2": "KawaiiMint2026!",
            },
        )
        self.assertRedirects(
            response, reverse("password_reset_complete"), fetch_redirect_response=False
        )

        response = self.client.post(
            reverse("login"),
            {"username": "learner@example.com", "password": "KawaiiMint2026!"},
        )
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)

    def test_password_reset_request_does_not_reveal_accounts(self):
        self.make_user()
        response = self.client.post(
            reverse("password_reset"), {"email": "learner@example.com"}
        )
        self.assertRedirects(
            response, reverse("password_reset_done"), fetch_redirect_response=False
        )
        response = self.client.post(
            reverse("password_reset"), {"email": "missing@example.com"}
        )
        self.assertRedirects(
            response, reverse("password_reset_done"), fetch_redirect_response=False
        )
