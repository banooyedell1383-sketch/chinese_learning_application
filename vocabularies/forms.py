import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password

from .models import UserProfile

class AvatarFileInput(forms.ClearableFileInput):
    """ورودی فایل آواتار با کنترل حذف ساده و بدون متن‌های پیش‌فرض."""

    template_name = "partials/avatar_file_input.html"
    clear_checkbox_label = "حذف عکس فعلی"


_PASSWORD_MESSAGES = (
    (
        re.compile(r"too short.*?at least (\d+) character", re.I),
        "رمز عبور باید حداقل {n} کاراکتر باشد.",
    ),
    (re.compile(r"too common", re.I), "این رمز عبور بسیار رایج است."),
    (re.compile(r"entirely numeric", re.I), "رمز عبور نباید کاملاً عددی باشد."),
    (
        re.compile(r"too similar to the username", re.I),
        "رمز عبور بیش از حد به نام کاربری شبیه است.",
    ),
)


def _localize_password_message(message):
    for pattern, template in _PASSWORD_MESSAGES:
        match = pattern.search(message)
        if match:
            if match.groups():
                number = str(match.group(1)).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
                return template.format(n=number)
            return template
    return message


class LoginForm(AuthenticationForm):
    """فرم ورود با ایمیل یا نام کاربری و پیام خطای کوتاه فارسی."""

    error_messages = {
        "invalid_login": "ایمیل/نام کاربری یا رمز عبور درست نیست.",
        "inactive": "این حساب غیرفعال شده است.",
    }

    username = forms.CharField(
        label="ایمیل یا نام کاربری",
        widget=forms.TextInput(
            attrs={
                "autofocus": True,
                "autocomplete": "username",
                "placeholder": "ایمیل یا نام کاربری",
            }
        ),
    )
    password = forms.CharField(
        label="رمز عبور",
        strip=False,
        widget=forms.PasswordInput(
            attrs={"autocomplete": "current-password", "placeholder": "رمز عبور"}
        ),
    )


class SignUpForm(UserCreationForm):
    """فرم ثبت‌نام با ایمیل الزامی و برچسب‌ها و پیام‌های فارسی."""

    username = forms.CharField(
        label="نام کاربری",
        max_length=150,
        error_messages={
            "required": "نام کاربری را وارد کن.",
            "max_length": "نام کاربری حداکثر ۱۵۰ کاراکتر است.",
        },
    )
    email = forms.EmailField(
        label="ایمیل",
        error_messages={
            "required": "ایمیل را وارد کن.",
            "invalid": "یک ایمیل معتبر وارد کن.",
        },
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

    password1 = forms.CharField(
        label="رمز عبور",
        widget=forms.PasswordInput,
        error_messages={"required": "رمز عبور را وارد کن."},
    )
    password2 = forms.CharField(
        label="تکرار رمز عبور",
        widget=forms.PasswordInput,
        error_messages={"required": "رمز عبور را دوباره وارد کن."},
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("این نام کاربری قبلاً گرفته شده است.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("این ایمیل قبلاً ثبت شده است.")
        return email

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("دو رمز عبور یکسان نیستند.")
        return password2

    def validate_password_for_user(self, user, password_field_name="password2"):
        """اعتبارسنجی رمز را با پیام‌های فارسی انجام می‌دهد."""
        password = self.cleaned_data.get(password_field_name)
        if not password:
            return
        try:
            validate_password(password, user)
        except forms.ValidationError as error:
            localized = [_localize_password_message(message) for message in error.messages]
            self.add_error(password_field_name, forms.ValidationError(localized))


class OnboardingForm(forms.ModelForm):
    """پنج انتخاب کوتاه برای شخصی‌سازی مسیر یادگیری."""

    class Meta:
        model = UserProfile
        fields = ("prior_study", "current_level", "goal", "daily_minutes", "target_hsk")
        widgets = {
            "prior_study": forms.RadioSelect,
            "current_level": forms.RadioSelect,
            "goal": forms.RadioSelect,
            "daily_minutes": forms.RadioSelect,
            "target_hsk": forms.RadioSelect,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "choice-input")


class ProfileForm(forms.ModelForm):
    """ویرایش مشخصات حساب، آواتار و ترجیحات یادگیری."""

    email = forms.EmailField(
        label="ایمیل",
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
        error_messages={"invalid": "یک ایمیل معتبر وارد کن."},
    )

    class Meta:
        model = UserProfile
        fields = (
            "display_name",
            "avatar",
            "avatar_image",
            "bio",
            "prior_study",
            "current_level",
            "goal",
            "daily_minutes",
            "target_hsk",
        )
        widgets = {
            "avatar": forms.RadioSelect,
            "avatar_image": AvatarFileInput(
                attrs={
                    "accept": "image/png,image/jpeg,image/webp",
                    "class": "avatar-file-input",
                }
            ),
            "bio": forms.Textarea(attrs={"rows": 3, "maxlength": 160}),
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["email"].initial = user.email
        for name, field in self.fields.items():
            if name in ("bio", "avatar_image"):
                field.widget.attrs.setdefault("class", "input")
            elif isinstance(field.widget, (forms.Select, forms.EmailInput, forms.TextInput)):
                field.widget.attrs.setdefault("class", "input")
        self.fields["display_name"].widget.attrs.update(
            {"placeholder": "مثلاً پاندای کوچک", "autocomplete": "nickname"}
        )
        self.fields["bio"].widget.attrs.update(
            {"placeholder": "یک جمله‌ی کوتاه درباره‌ی خودت…"}
        )

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if self.user is not None:
            duplicate = User.objects.filter(email__iexact=email).exclude(pk=self.user.pk)
            if duplicate.exists():
                raise forms.ValidationError("این ایمیل قبلاً ثبت شده است.")
        return email

    def clean_avatar_image(self):
        image = self.cleaned_data.get("avatar_image")
        if image and image is not False and image.size > 3 * 1024 * 1024:
            raise forms.ValidationError("حجم عکس آواتار باید کمتر از ۳ مگابایت باشد.")
        return image

    def save(self, commit=True):
        old_image = None
        if self.instance and self.instance.pk:
            old_image = (
                UserProfile.objects.filter(pk=self.instance.pk)
                .only("avatar_image")
                .first()
                .avatar_image
            )
        profile = super().save(commit=commit)
        if commit and self.user is not None:
            self.user.email = self.cleaned_data["email"]
            self.user.save(update_fields=["email"])
            if old_image and (
                not profile.avatar_image or old_image.name != profile.avatar_image.name
            ):
                old_image.delete(save=False)
        return profile


class LearningGoalsForm(forms.ModelForm):
    """ویرایش کوتاه مسیر و هدف‌های یادگیری از بخش اهداف."""

    class Meta:
        model = UserProfile
        fields = ("prior_study", "current_level", "goal", "daily_minutes", "target_hsk")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "input")


class AccountSettingsForm(forms.Form):
    """تنظیمات هویتی حساب: نام کاربری و ایمیل."""

    username = forms.CharField(
        label="نام کاربری",
        max_length=150,
        error_messages={"required": "نام کاربری را وارد کن."},
        widget=forms.TextInput(attrs={"autocomplete": "username"}),
    )
    email = forms.EmailField(
        label="ایمیل",
        error_messages={
            "required": "ایمیل را وارد کن.",
            "invalid": "یک ایمیل معتبر وارد کن.",
        },
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["username"].initial = user.username
            self.fields["email"].initial = user.email
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "input")

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if self.user is not None:
            duplicate = User.objects.filter(username__iexact=username).exclude(
                pk=self.user.pk
            )
            if duplicate.exists():
                raise forms.ValidationError("این نام کاربری قبلاً گرفته شده است.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if self.user is not None:
            duplicate = User.objects.filter(email__iexact=email).exclude(pk=self.user.pk)
            if duplicate.exists():
                raise forms.ValidationError("این ایمیل قبلاً ثبت شده است.")
        return email

    def save(self):
        if self.user is None:
            return None
        self.user.username = self.cleaned_data["username"]
        self.user.email = self.cleaned_data["email"]
        self.user.save(update_fields=["username", "email"])
        return self.user
