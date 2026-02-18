from django.urls import path

from . import views

urlpatterns = [
    path("", views.landing, name="landing"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("add-funds/", views.add_funds, name="add_funds"),
    path("transfer/", views.transfer, name="transfer"),
    path("history/", views.history, name="history"),
    path("profile/", views.profile, name="profile"),
    path("my-qr/", views.my_qr, name="my_qr"),
    path("scan/", views.scan, name="scan"),
    path("contacts/", views.contacts, name="contacts"),
    path("bank-transfer/", views.bank_transfer, name="bank_transfer"),
    path("payment/", views.payment, name="payment"),
    path("nfc-payment/", views.nfc_payment, name="nfc_payment"),
    path("nfc-add-money/", views.nfc_add_money, name="nfc_add_money"),
]

