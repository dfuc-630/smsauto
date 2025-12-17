from django.apps import AppConfig


class AvtutilsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'avtutils'

    def ready(self):
        import avtutils.signals
