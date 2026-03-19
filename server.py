"""
NovBank ATM - Python Flask API Server
Bridges the HTML frontend with the C backend's credit.dat binary file.
Run: python server.py
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import struct
import os

app = Flask(__name__, static_files={'': '.'})
CORS(app)  # Allow browser to call this API

# ── Binary layout must EXACTLY match the C struct (pragma pack 1) ──
# struct clientData {
#   unsigned int acctnum;   4 bytes
#   char lastName[15];     15 bytes
#   char firstName[10];    10 bytes
#   double balance;         8 bytes
#   int pin;                4 bytes
# }  Total = 41 bytes
RECORD_SIZE = 41
STRUCT_FMT  = '=I15s10sdI'   # = native byte order, no padding (matches pragma pack 1)
DATA_FILE   = 'credit.dat'
MAX_ACCOUNTS = 100


# ── Helpers ────────────────────────────────────────────────────────

def read_record(f, account_num):
    """Read one record (1-indexed) from the file."""
    f.seek((account_num - 1) * RECORD_SIZE)
    raw = f.read(RECORD_SIZE)
    if len(raw) < RECORD_SIZE:
        return None
    acctnum, last, first, balance, pin = struct.unpack(STRUCT_FMT, raw)
    return {
        'acctnum':   acctnum,
        'lastName':  last.rstrip(b'\x00').decode('utf-8', errors='replace'),
        'firstName': first.rstrip(b'\x00').decode('utf-8', errors='replace'),
        'balance':   round(balance, 2),
        'pin':       pin
    }


def write_record(f, account_num, data):
    """Write one record (1-indexed) to the file."""
    raw = struct.pack(
        STRUCT_FMT,
        data['acctnum'],
        data['lastName'].encode('utf-8')[:15].ljust(15, b'\x00'),
        data['firstName'].encode('utf-8')[:10].ljust(10, b'\x00'),
        float(data['balance']),
        int(data['pin'])
    )
    f.seek((account_num - 1) * RECORD_SIZE)
    f.write(raw)
    f.flush()


def ensure_file():
    """Create credit.dat if it doesn't exist."""
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'wb') as f:
            blank = struct.pack(STRUCT_FMT, 0, b'\x00'*15, b'\x00'*10, 0.0, 0)
            for _ in range(MAX_ACCOUNTS):
                f.write(blank)


# ── Routes ─────────────────────────────────────────────────────────

@app.route('/')
def index():
    return app.send_static_file('index.html')


@app.route('/api/accounts', methods=['GET'])
def get_all_accounts():
    """Return all non-empty accounts (for Display All / Admin view)."""
    ensure_file()
    accounts = []
    with open(DATA_FILE, 'rb') as f:
        for i in range(1, MAX_ACCOUNTS + 1):
            rec = read_record(f, i)
            if rec and rec['acctnum'] != 0:
                rec.pop('pin')          # never send PIN to frontend
                accounts.append(rec)
    return jsonify({'accounts': accounts})


@app.route('/api/account/<int:num>', methods=['GET'])
def get_account(num):
    """Get a single account by number (PIN NOT returned)."""
    if num < 1 or num > MAX_ACCOUNTS:
        return jsonify({'error': 'Invalid account number'}), 400
    ensure_file()
    with open(DATA_FILE, 'rb') as f:
        rec = read_record(f, num)
    if not rec or rec['acctnum'] == 0:
        return jsonify({'error': f'Account #{num} does not exist'}), 404
    rec.pop('pin')
    return jsonify(rec)


@app.route('/api/account/<int:num>/verify-pin', methods=['POST'])
def verify_pin(num):
    """Verify PIN for an account. Returns authenticated: true/false."""
    if num < 1 or num > MAX_ACCOUNTS:
        return jsonify({'error': 'Invalid account number'}), 400
    body = request.get_json()
    if not body or 'pin' not in body:
        return jsonify({'error': 'PIN required'}), 400
    ensure_file()
    with open(DATA_FILE, 'rb') as f:
        rec = read_record(f, num)
    if not rec or rec['acctnum'] == 0:
        return jsonify({'error': 'Account not found'}), 404
    if str(body['pin']) == str(rec['pin']):
        return jsonify({'authenticated': True,
                        'firstName': rec['firstName'],
                        'lastName':  rec['lastName'],
                        'balance':   rec['balance']})
    return jsonify({'authenticated': False}), 401


@app.route('/api/account/<int:num>/deposit', methods=['POST'])
def deposit(num):
    """Deposit amount into account. Requires PIN verification first (token checked)."""
    body = request.get_json()
    if not body or 'amount' not in body or 'pin' not in body:
        return jsonify({'error': 'amount and pin required'}), 400
    amount = float(body['amount'])
    if amount <= 0:
        return jsonify({'error': 'Amount must be positive'}), 400
    ensure_file()
    with open(DATA_FILE, 'r+b') as f:
        rec = read_record(f, num)
        if not rec or rec['acctnum'] == 0:
            return jsonify({'error': 'Account not found'}), 404
        if str(body['pin']) != str(rec['pin']):
            return jsonify({'error': 'Incorrect PIN'}), 401
        rec['balance'] = round(rec['balance'] + amount, 2)
        write_record(f, num, rec)
    return jsonify({'success': True, 'newBalance': rec['balance']})


@app.route('/api/account/<int:num>/withdraw', methods=['POST'])
def withdraw(num):
    """Withdraw amount from account. Requires PIN."""
    body = request.get_json()
    if not body or 'amount' not in body or 'pin' not in body:
        return jsonify({'error': 'amount and pin required'}), 400
    amount = float(body['amount'])
    if amount <= 0:
        return jsonify({'error': 'Amount must be positive'}), 400
    ensure_file()
    with open(DATA_FILE, 'r+b') as f:
        rec = read_record(f, num)
        if not rec or rec['acctnum'] == 0:
            return jsonify({'error': 'Account not found'}), 404
        if str(body['pin']) != str(rec['pin']):
            return jsonify({'error': 'Incorrect PIN'}), 401
        if amount > rec['balance']:
            return jsonify({'error': 'Insufficient balance',
                            'balance': rec['balance']}), 400
        rec['balance'] = round(rec['balance'] - amount, 2)
        write_record(f, num, rec)
    return jsonify({'success': True, 'newBalance': rec['balance']})


@app.route('/api/account', methods=['POST'])
def create_account():
    """Create a new account (Admin only - password checked in frontend)."""
    body = request.get_json()
    required = ['acctnum', 'firstName', 'lastName', 'balance', 'pin']
    if not body or not all(k in body for k in required):
        return jsonify({'error': 'Missing fields'}), 400
    num = int(body['acctnum'])
    if num < 1 or num > MAX_ACCOUNTS:
        return jsonify({'error': 'Account number must be 1–100'}), 400
    ensure_file()
    with open(DATA_FILE, 'r+b') as f:
        existing = read_record(f, num)
        if existing and existing['acctnum'] != 0:
            return jsonify({'error': f'Account #{num} already exists'}), 409
        write_record(f, num, {
            'acctnum':   num,
            'firstName': body['firstName'],
            'lastName':  body['lastName'],
            'balance':   float(body['balance']),
            'pin':       int(body['pin'])
        })
    return jsonify({'success': True, 'acctnum': num})


@app.route('/api/account/<int:num>', methods=['DELETE'])
def delete_account(num):
    """Delete an account by zeroing its record."""
    if num < 1 or num > MAX_ACCOUNTS:
        return jsonify({'error': 'Invalid account number'}), 400
    ensure_file()
    with open(DATA_FILE, 'r+b') as f:
        rec = read_record(f, num)
        if not rec or rec['acctnum'] == 0:
            return jsonify({'error': 'Account not found'}), 404
        write_record(f, num, {
            'acctnum': 0, 'firstName': '', 'lastName': '', 'balance': 0.0, 'pin': 0
        })
    return jsonify({'success': True})


if __name__ == '__main__':
    ensure_file()
    print("=" * 50)
    print("  NovBank ATM Server running!")
    print("  Open: http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, port=5000)
