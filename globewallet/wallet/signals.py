from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Wallet

User = get_user_model()


def _generate_unique_upi_id(username: str) -> str:
    """
    Generate a unique virtual UPI ID for a given username.
    Pattern: "<username>@globewallet", with a numeric suffix if needed.
    """
    base_upi = f"{username}@globewallet"
    candidate = base_upi
    counter = 1
    while Wallet.objects.filter(virtual_upi_id=candidate).exists():
        candidate = f"{base_upi}-{counter}"
        counter += 1
    return candidate


@receiver(post_save, sender=User)
def create_user_wallet(sender, instance, created, **kwargs):
    """
    Automatically create a Wallet whenever a new user registers and
    assign a unique virtual UPI ID.
    """
    if created:
        upi_id = _generate_unique_upi_id(instance.username)
        Wallet.objects.create(user=instance, virtual_upi_id=upi_id)

