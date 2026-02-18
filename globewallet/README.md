# GlobeWallet 🌍💳

GlobeWallet is a **global travel wallet** built with **Django + SQLite**.  
Users can **register/login**, **add USD balance**, **convert USD → INR using a live exchange rate API**, and **view transaction history** in a modern **dark UI** inspired by `supabase.com`.

---

## 1. Features

- **Authentication**
  - User registration
  - Login / Logout
  - Password hashing (Django auth)
  - Dashboard & wallet access only when logged in

- **Wallet system**
  - `Wallet` (one per user)
    - `user`
    - `balance_usd`
    - `balance_inr`
  - Auto-created via **Django signals** when a user registers

- **Transactions**
  - Records each conversion:
    - `amount_usd`
    - `amount_inr`
    - `exchange_rate_used`
    - `created_at`

- **Virtual UPI system (simulation)**
  - Each wallet gets a unique **virtual UPI ID**: `username@globewallet` (with suffix if needed).
  - Internal-only `WalletTransfer` records:
    - `sender`
    - `receiver`
    - `amount`
    - `created_at`
  - Transfers move money **only between GlobeWallet wallets**.
  - No connection to NPCI, banks, or real UPI rails.

- **Add Funds**
  - User enters a USD amount
  - App fetches live **USD → INR** rate from the open API
  - Updates wallet balances
  - Persists a transaction row

- **Dashboard**
  - Shows USD and INR balances
  - Shows **today's exchange rate**
  - Shows **recent transactions** in a table

- **UI**
  - Dark theme (`#0f172a`) with emerald green accents (`#22c55e`)
  - Centered landing hero ("Build in a weekend / Scale to millions")
  - Tailwind CSS via CDN
  - Responsive layout

- **Security**
  - CSRF protection (Django middleware + `{% csrf_token %}`)
  - Login required decorators for wallet views
  - Built-in Django password hashing and validation

---

## 2. Project structure

```text
globewallet/
  manage.py
  globewallet/
    __init__.py
    settings.py
    urls.py
    asgi.py
    wsgi.py
  wallet/
    __init__.py
    apps.py
    models.py
    views.py
    urls.py
    forms.py
    signals.py
    templatetags/
      __init__.py
      form_extras.py
    templates/
      base.html
      landing.html
      dashboard.html
      add_funds.html
      login.html
      register.html
  requirements.txt
  README.md
```

No Django admin is required to use the app; everything is handled through custom views and templates.

---

## 3. Installation

From the folder **containing** `globewallet/`:

```bash
cd globewallet
```

### 3.1 Create virtual environment

```bash
python -m venv venv
```

Activate it:

- **Windows (PowerShell / cmd)**:

  ```bash
  venv\Scripts\activate
  ```

- **macOS / Linux**:

  ```bash
  source venv/bin/activate
  ```

### 3.2 Install dependencies

```bash
pip install -r requirements.txt
```

### 3.3 Apply migrations

```bash
python manage.py migrate
```

### 3.4 Run development server

```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser to see the **landing page**.

---

## 4. How the exchange rate API works

GlobeWallet uses the public **ExchangeRate-API** endpoint:

- **URL**: `https://open.er-api.com/v6/latest/USD`
- The app sends a `GET` request from the backend using the `requests` library.
- The JSON response contains a `rates` dictionary with currency codes:

```json
{
  "base_code": "USD",
  "rates": {
    "INR": 83.25,
    "EUR": 0.92,
    "GBP": 0.79,
    ...
  }
}
```

In `wallet/views.py` the helper function `_fetch_exchange_rate()`:

- Calls the API with a small timeout
- Reads `data["rates"]["INR"]`
- Returns the `float` value (or `None` if something fails)

This rate is used:

- On the **Dashboard** to show today's USD → INR
- On the **Add Funds** page to convert the USD amount to INR

If the API is unavailable, the app:

- Shows an error message using Django messages
- Does **not** perform a conversion to avoid incorrect balances

---

## 5. Default superuser (optional)

The app does **not rely on Django admin** for normal use, but you can still create a superuser for database inspection or future admin usage if you want:

```bash
python manage.py createsuperuser
```

Then follow the prompts (username, email, password).

---

## 6. Virtual UPI system (simulation)

GlobeWallet includes a **demo-only Virtual UPI system** for internal transfers:

- Each user’s wallet has a **virtual UPI ID** shown on the dashboard.
- Users can send USD to another user by entering their **virtual UPI ID** on the **Transfer** page.
- The system will:
  - Check that the receiver UPI exists.
  - Prevent sending to yourself.
  - Ensure the sender has sufficient USD balance.
  - Use `transaction.atomic` to update both wallets safely.

Important:

- This is a **simulation only**.
- It is **not connected** to NPCI, banks, or any real UPI infrastructure.
- It exists purely for **educational / demo purposes** on top of internal SQLite wallets.

---

## 7. Using the app

1. Open `http://127.0.0.1:8000/` – you’ll see the **dark landing page** with:
   - "Build in a weekend"
   - "Scale to millions"
2. Click **Register** and create a new account.
   - A `Wallet` object is auto-created for this user via a **post_save signal**.
3. After registration, you’ll be redirected to the **Dashboard**:
   - See your `USD` and `INR` balances (start at `0.00`).
   - See today’s **USD → INR** rate (fetched live).
4. Click **Add Funds**:
   - Enter a USD amount and submit.
   - Backend fetches the live rate, converts USD → INR, updates your wallet, and stores a `Transaction`.
5. Back on the **Dashboard**:
   - Updated balances are shown.
   - A new row appears in the transactions table with:
     - Amount in USD
     - Converted INR amount
     - Exact rate used
     - Timestamp
6. Share your **virtual UPI ID** with another registered user.
7. Use the **Transfer** page to send USD:
   - Enter their virtual UPI ID and an amount.
   - On success, your USD balance decreases and theirs increases.
   - Recent transfers (sent/received) are visible on the dashboard with color coding.

---

## 8. Security notes

- **Password hashing**: Uses Django’s built-in password hashing.
- **CSRF protection**: Enabled via Django middleware and `{% csrf_token %}` in forms.
- **Login required**: `@login_required` on `dashboard` and `add_funds` views.
- **Form validation**:
  - Registration uses `UserCreationForm` with password validation.
  - `AddFundsForm` requires a positive USD amount (min `0.01`).

---

## 9. Screenshots (placeholders)

Add your own screenshots in this section for your college report or portfolio:

- `docs/screenshots/landing.png` – Dark landing page
- `docs/screenshots/dashboard.png` – Wallet dashboard with balances and rate
- `docs/screenshots/add_funds.png` – Add funds form and confirmation

---

## 10. Notes for a college project

- The project demonstrates:
  - User auth and session management
  - Relational models (`User` ↔ `Wallet`, `User` ↔ `Transaction`)
  - Use of a **live external API** from the backend
  - Basic transactional logic when updating balances
  - A clean, modern frontend using Tailwind CSS via CDN
- The code is intentionally kept simple and readable for presentation and grading.

