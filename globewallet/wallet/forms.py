from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth import get_user_model

from .models import Wallet

User = get_user_model()


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"autofocus": True}),
    )


class AddFundsForm(forms.Form):
    amount_usd = forms.FloatField(
        min_value=0.01,
        label="Amount in USD",
        widget=forms.NumberInput(
            attrs={"step": "0.01", "placeholder": "Enter amount in USD"}
        ),
    )


class TransferForm(forms.Form):
    receiver_upi_id = forms.CharField(
        label="Receiver UPI ID",
        max_length=100,
        widget=forms.TextInput(
            attrs={"placeholder": "friend@globewallet"},
        ),
    )
    amount = forms.FloatField(
        min_value=0.01,
        label="Amount in USD",
        widget=forms.NumberInput(
            attrs={"step": "0.01", "placeholder": "Enter amount in USD"}
        ),
    )

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        receiver_upi_id = cleaned_data.get("receiver_upi_id")
        amount = cleaned_data.get("amount")

        if not self.user:
            raise forms.ValidationError("Sender information is missing.")

        try:
            receiver_wallet = Wallet.objects.select_related("user").get(
                virtual_upi_id=receiver_upi_id
            )
        except Wallet.DoesNotExist:
            raise forms.ValidationError("Receiver UPI ID not found.")

        if receiver_wallet.user == self.user:
            raise forms.ValidationError("You cannot transfer to yourself.")

        if amount is None or amount <= 0:
            raise forms.ValidationError("Amount must be greater than zero.")

        sender_wallet = Wallet.objects.select_for_update().get(user=self.user)
        if sender_wallet.balance_usd < amount:
            raise forms.ValidationError(
                "Insufficient USD balance for this transfer."
            )

        cleaned_data["receiver_wallet"] = receiver_wallet
        cleaned_data["sender_wallet"] = sender_wallet
        return cleaned_data

