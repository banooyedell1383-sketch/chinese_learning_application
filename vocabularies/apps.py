from django.apps import AppConfig


class VocabulariesConfig(AppConfig):
    name = "vocabularies"

    def ready(self):
        from . import signals  # noqa: F401  (registers post_save profile creation)
