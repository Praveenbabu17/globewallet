from __future__ import annotations

import requests
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from .forms import AddFundsForm, LoginForm, RegisterForm, TransferForm
from .models import Transaction, Wallet, WalletTransfer

EXCHANGE_API_URL = "https://open.er-api.com/v6/latest/USD"


def landing(request: HttpRequest) -> HttpResponse:
    return render(request, "landing.html")


def register_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Wallet is created via signal; log user in after registration
            login(request, user)
            messages.success(request, "Your account has been created.")
            return redirect("dashboard")
    else:
        form = RegisterForm()
    return render(request, "register.html", {"form": form})


def login_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get("username")
            password = form.cleaned_data.get("password")
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, "You are now logged in.")
                return redirect("dashboard")
            messages.error(request, "Invalid username or password.")
    else:
        form = LoginForm()
    return render(request, "login.html", {"form": form})


def logout_view(request: HttpRequest) -> HttpResponse:
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("landing")


def _fetch_exchange_rate() -> float | None:
    """
    Fetch the latest USD->INR exchange rate from the public API.
    Returns None if the request fails or data is missing.
    """
    try:
        response = requests.get(EXCHANGE_API_URL, timeout=5)
        response.raise_for_status()
        data = response.json()
        # API returns rates as a dict of currency -> rate
        inr_rate = data.get("rates", {}).get("INR")
        if isinstance(inr_rate, (int, float)):
            return float(inr_rate)
        return None
    except Exception:
        return None


@login_required
def dashboard(request: HttpRequest) -> HttpResponse:
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    exchange_rate = _fetch_exchange_rate()

    transactions = (
        Transaction.objects.filter(user=request.user)
        .order_by("-created_at")[:5]
    )

    context = {
        "wallet": wallet,
        "exchange_rate": exchange_rate,
        "today": timezone.now().date(),
        "transactions": transactions,
    }
    return render(request, "dashboard.html", context)


@login_required
@transaction.atomic
def add_funds(request: HttpRequest) -> HttpResponse:
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    exchange_rate = _fetch_exchange_rate()

    if exchange_rate is None:
        messages.error(
            request,
            "Unable to fetch live exchange rate. Please try again later.",
        )
        return redirect("dashboard")

    if request.method == "POST":
        form = AddFundsForm(request.POST)
        if form.is_valid():
            amount_usd = form.cleaned_data["amount_usd"]
            amount_inr = amount_usd * exchange_rate

            wallet.balance_usd += amount_usd
            wallet.balance_inr += amount_inr
            wallet.save()

            Transaction.objects.create(
                user=request.user,
                amount_usd=amount_usd,
                amount_inr=amount_inr,
                exchange_rate_used=exchange_rate,
            )

            messages.success(
                request,
                f"Added {amount_usd:.2f} USD "
                f"(₹{amount_inr:.2f} at rate {exchange_rate:.4f}).",
            )
            return redirect("dashboard")
    else:
        form = AddFundsForm()

    context = {
        "form": form,
        "wallet": wallet,
        "exchange_rate": exchange_rate,
    }
    return render(request, "add_funds.html", context)


@login_required
@transaction.atomic
def transfer(request: HttpRequest) -> HttpResponse:
    sender_wallet, _ = Wallet.objects.select_for_update().get_or_create(
        user=request.user
    )

    if request.method == "POST":
        form = TransferForm(request.POST, user=request.user)
        if form.is_valid():
            receiver_wallet = form.cleaned_data["receiver_wallet"]
            amount = form.cleaned_data["amount"]

            # Re-check balances defensively
            if sender_wallet.balance_usd < amount or amount <= 0:
                messages.error(
                    request,
                    "Transfer failed due to insufficient balance or invalid amount.",
                )
                return redirect("transfer")

            sender_wallet.balance_usd -= amount
            sender_wallet.balance_inr -= 0  # INR kept independent for simplicity
            sender_wallet.save()

            receiver_wallet.balance_usd += amount
            receiver_wallet.save()

            WalletTransfer.objects.create(
                sender=request.user,
                receiver=receiver_wallet.user,
                amount=amount,
            )

            messages.success(
                request,
                f"Successfully transferred ${amount:.2f} "
                f"to {receiver_wallet.user.username} "
                f"({receiver_wallet.virtual_upi_id}).",
            )
            return redirect("dashboard")
    else:
        form = TransferForm(user=request.user)

    context = {
        "form": form,
        "wallet": sender_wallet,
    }
    return render(request, "transfer.html", context)


@login_required
def history(request: HttpRequest) -> HttpResponse:
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    transactions = (
        Transaction.objects.filter(user=request.user)
        .order_by("-created_at")[:20]
    )
    return render(
        request,
        "history.html",
        {"wallet": wallet, "transactions": transactions},
    )


@login_required
def profile(request: HttpRequest) -> HttpResponse:
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    return render(request, "profile.html", {"wallet": wallet})


@login_required
def my_qr(request: HttpRequest) -> HttpResponse:
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    return render(request, "my_qr.html", {"wallet": wallet})


@login_required
def scan(request: HttpRequest) -> HttpResponse:
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    return render(request, "scan.html", {"wallet": wallet})


@login_required
def contacts(request: HttpRequest) -> HttpResponse:
    """
    Contact list page with demo contacts for testing payment flow.
    Demo contacts are isolated from production data.
    """
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    
    # Demo contacts - isolated from production
    demo_contacts = [
        {"name": "Rajesh Kumar", "upi_id": "rajesh.kumar@demo"},
        {"name": "Priya Sharma", "upi_id": "priya.sharma@demo"},
        {"name": "Amit Patel", "upi_id": "amit.patel@demo"},
        {"name": "Sneha Reddy", "upi_id": "sneha.reddy@demo"},
        {"name": "Vikram Singh", "upi_id": "vikram.singh@demo"},
        {"name": "Anjali Mehta", "upi_id": "anjali.mehta@demo"},
        {"name": "Rahul Desai", "upi_id": "rahul.desai@demo"},
        {"name": "Kavita Joshi", "upi_id": "kavita.joshi@demo"},
        {"name": "Suresh Nair", "upi_id": "suresh.nair@demo"},
        {"name": "Meera Iyer", "upi_id": "meera.iyer@demo"},
    ]
    
    return render(request, "contacts.html", {
        "wallet": wallet,
        "demo_contacts": demo_contacts,
    })


@login_required
def bank_transfer(request: HttpRequest) -> HttpResponse:
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    return render(request, "bank_transfer.html", {"wallet": wallet})


@login_required
def payment(request: HttpRequest) -> HttpResponse:
    """
    Payment screen with live spend calculator (INR → USD).
    Accepts optional query params: amount (INR), recipient (name/UPI).
    """
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    exchange_rate = _fetch_exchange_rate()
    
    # Get optional query params for pre-filled values
    initial_amount = request.GET.get("amount", "0")
    recipient = request.GET.get("recipient", "")
    
    try:
        initial_amount_float = float(initial_amount)
    except (ValueError, TypeError):
        initial_amount_float = 0.0
    
    context = {
        "wallet": wallet,
        "exchange_rate": exchange_rate,
        "initial_amount": initial_amount_float,
        "recipient": recipient,
    }
    return render(request, "payment.html", context)


@login_required
def nfc_payment(request: HttpRequest) -> HttpResponse:
    """
    NFC payment screen with live spend calculator (INR → USD).
    Demo-safe implementation - simulates NFC detection without real transactions.
    """
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    exchange_rate = _fetch_exchange_rate()
    
    # Get optional query params
    initial_amount = request.GET.get("amount", "0")
    try:
        initial_amount_float = float(initial_amount)
    except (ValueError, TypeError):
        initial_amount_float = 0.0
    
    context = {
        "wallet": wallet,
        "exchange_rate": exchange_rate,
        "initial_amount": initial_amount_float,
    }
    return render(request, "nfc_payment.html", context)


@login_required
def nfc_add_money(request: HttpRequest) -> HttpResponse:
    """
    NFC Add Money screen - simulates adding money via NFC-enabled card/terminal.
    Demo-safe implementation - does not persist balances unless explicitly saved.
    """
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    exchange_rate = _fetch_exchange_rate()
    
    context = {
        "wallet": wallet,
        "exchange_rate": exchange_rate,
    }
    return render(request, "nfc_add_money.html", context)

