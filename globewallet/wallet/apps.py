from django.apps import AppConfig


class WalletConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "wallet"

    def ready(self) -> None:
        # Import signals to ensure wallet auto-creation is registered
        from . import signals  # noqa: F401

        return super().ready()

