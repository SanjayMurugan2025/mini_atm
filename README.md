# 🏦 NovBank ATM System

A full-stack mini ATM project with a professional white UI frontend, a Python Flask REST API, and a C backend that reads/writes a binary `credit.dat` file.

---

## 📁 Project Structure

```
atm-project/
├── index.html        ← Frontend (open in browser or serve via Flask)
├── server.py         ← Python Flask API (bridges frontend ↔ credit.dat)
├── atm_backend.c     ← C terminal program (direct file access)
├── requirements.txt  ← Python dependencies
└── .gitignore
```

---

## 🚀 How to Run

### Option A — Frontend Only (Demo Mode)
Just open `index.html` in your browser. It works with built-in demo data, no server needed.
> ✅ This works on **GitHub Pages** too.

---

### Option B — Full Stack (Frontend + API + C backend sharing real data)

**Step 1 — Install Python dependencies**
```bash
pip install -r requirements.txt
```

**Step 2 — Start the Flask API server**
```bash
python server.py
```
Server runs at: `http://localhost:5000`
Open `http://localhost:5000` in your browser — it serves `index.html` automatically.

**Step 3 — Compile and run the C backend (optional, same data)**
```bash
gcc atm_backend.c -o atm
./atm
```
Both the Flask server and the C program read/write the **same `credit.dat` file**.

---

## 🔐 Admin Access

| Role | Access | Credential |
|------|--------|------------|
| Admin | Full panel — view all accounts, create, delete | Password: `admin123` |
| User | Login with account number + PIN | See demo accounts below |

### Demo Accounts (when server is offline)
| Account # | Name | PIN |
|-----------|------|-----|
| 1 | Arjun Sharma | 1234 |
| 2 | Priya Nair | 2222 |
| 3 | Rahul Mehta | 3333 |
| 5 | Sneha Iyer | 5555 |
| 10 | Vikram Reddy | 1010 |

---

## ✨ Features

- 🔐 PIN authentication with 3-attempt lockout
- 💰 Balance enquiry (live from server when online)
- ⬆️ Deposit with quick-amount buttons
- ⬇️ Withdrawal with insufficient-balance check
- 📋 Mini statement (last 5 transactions)
- 🔑 PIN change (3-step verification)
- 🏦 Admin panel (password protected)
  - View all accounts with total balance summary
  - Create new account
  - Delete account (2-step confirmation)
- 🕐 Live clock + session timer (auto-logout at 3 min)
- 🖨️ Transaction receipt screen
- 📡 Auto-detects if server is online; falls back to demo mode

---

## 🌐 Deploy to GitHub Pages (Frontend Only)

1. Push this repo to GitHub
2. Go to **Settings → Pages → Branch: main → Save**
3. Your live link: `https://yourusername.github.io/your-repo-name`

> Note: GitHub Pages serves the frontend in demo mode only (no real `credit.dat`). To use live data, run `server.py` locally.

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML5, CSS3, Vanilla JS |
| API | Python 3, Flask, flask-cors |
| Backend | C (file I/O with binary random-access file) |
| Data | `credit.dat` binary file (fixed-size records) |
