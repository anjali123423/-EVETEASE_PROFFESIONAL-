# EventEase – Smart Event Booking System

## Features
- User registration and login (hashed passwords)
- Event catalogue, search and category filter
- Event details and ticket booking (1–10 tickets)
- Demo payment confirmation (does NOT charge real money)
- Booking history and digital ticket with QR image
- Admin dashboard with event/user/booking statistics
- Admin can add, edit and delete events
- Cream + purple responsive UI for mobile, tablet and desktop
- SQLite database is created automatically with sample events

## Run on Windows
1. Extract this ZIP.
2. Open the extracted `EventEase_Complete` folder in VS Code.
3. Open Terminal > New Terminal.
4. Run:
   ```bash
   py -m venv venv
   venv\Scripts\activate
   py -m pip install -r requirements.txt
   py app.py
   ```
5. Open http://127.0.0.1:5000

If `py` is not recognized, install Python 3.10+ and select **Add Python to PATH**.
If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

## Admin login
Email: `admin@eventease.com`
Password: `Admin@123`

Register a normal user from the Register page.

## Important
Payment is a demonstration/simulation only. No card details are collected and no real money is charged. A live payment gateway (Razorpay/Stripe) requires merchant credentials and separate production configuration. QR code is generated for ticket reference; it is not connected to a venue scanning/entry validation service yet.
Change `SECRET_KEY` before public deployment. This project is a learning/demo starter and has not been tested on your particular laptop or deployed.
