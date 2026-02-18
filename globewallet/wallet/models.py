from django.conf import settings
from django.db import models


class Wallet(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wallet"
    )
    balance_usd = models.FloatField(default=0)
    balance_inr = models.FloatField(default=0)
    virtual_upi_id = models.CharField(max_length=100, unique=True)

    def __str__(self) -> str:
        return f"Wallet({self.user.username})"


class Transaction(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    amount_usd = models.FloatField()
    amount_inr = models.FloatField()
    exchange_rate_used = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.user.username} - {self.amount_usd} USD -> {self.amount_inr} INR"


class WalletTransfer(models.Model):
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="sent_transfers",
        on_delete=models.CASCADE,
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="received_transfers",
        on_delete=models.CASCADE,
    )
    amount = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return (
            f"{self.sender.username} -> {self.receiver.username} "
            f"({self.amount} USD)"
        )

