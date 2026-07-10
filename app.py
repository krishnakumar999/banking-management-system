# app.py
from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import create_tables, db_query
from register import SignUp
from bank import Bank
from datetime import datetime, timedelta
import json
import os

app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = 'your_super_secret_key'
create_tables()

def check_signed_in():
    return 'username' in session

def get_bank_object():
    if not check_signed_in():
        return None
    username = session['username']
    account_data = db_query("SELECT account_number FROM customers WHERE username=?", (username,))
    if account_data:
        account_number = account_data[0][0]
        return Bank(username, account_number)
    return None

@app.route('/', methods=['GET', 'POST'])
def index():
    if check_signed_in():
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'signup':
            return redirect(url_for('signup_page'))
        if action == 'signin':
            username = (request.form.get('username') or "").strip().lower()
            password = request.form.get('password') or ""
            temp = db_query("SELECT username, password FROM customers WHERE username=?", (username,))
            if not temp:
                flash("Username not found.", 'error')
            elif temp and temp[0][1] == password:
                session['username'] = username
                flash("Sign In Successful!", 'success')
                return redirect(url_for('dashboard'))
            else:
                flash("Wrong Password. Try Again.", 'error')
    return render_template('index.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup_page():
    if check_signed_in():
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        try:
            data = request.form
            username = (data.get('username') or "").strip().lower()
            password = data.get('password') or ""
            name = data.get('name') or ""
            age = int(data.get('age') or 0)
            city = data.get('city') or ""
            if not username or not password or not name or age < 18:
                flash("Please fill all fields validly. Age must be >= 18.", 'error')
                return render_template('signup.html', data=data)
            if db_query("SELECT username FROM customers WHERE username=?", (username,)):
                flash("Username Already Exists. Choose another.", 'error')
                return render_template('signup.html', data=data)
            account_number = SignUp(username=username, password=password, name=name, age=age, city=city)
            flash(f"Account created successfully! Your A/C: {account_number}", 'success')
            return redirect(url_for('index'))
        except Exception as e:
            flash(f"Error during sign-up. Please check your inputs. {e}", 'error')
            return render_template('signup.html', data=request.form)
    return render_template('signup.html', data={})

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if not check_signed_in():
        return redirect(url_for('index'))
    bobj = get_bank_object()
    username = session.get('username')
    if not bobj:
        flash("Session error. Please sign in again.", "error")
        return redirect(url_for('index'))

    # Fetch balance and savings
    row = db_query("SELECT balance, savings FROM customers WHERE username=?", (username,))
    current_balance = row[0][0] if row else 0
    savings_amount = row[0][1] if row and len(row[0]) > 1 else 0
    account_number = getattr(bobj, "_Bank__account_number", None)

    # Handle deposit / withdraw posts (from deposit/withdraw modals or quick forms)
    if request.method == 'POST':
        action = request.form.get('action')
        amount_raw = request.form.get('amount')
        try:
            amount = int(amount_raw) if amount_raw else None
            if amount is not None and amount <= 0:
                flash("Amount must be positive.", 'error')
                return redirect(url_for('dashboard'))

            if action == 'deposit' and amount is not None:
                bobj.deposit(amount)
                flash(f"Successfully deposited ₹{amount}.", 'success')

            elif action == 'withdraw' and amount is not None:
                if bobj.withdraw(amount):
                    flash(f"Successfully withdrawn ₹{amount}.", 'success')
                else:
                    flash("Insufficient Balance.", 'error')

            return redirect(url_for('dashboard'))
        except ValueError:
            flash("Please enter a valid number for the amount.", 'error')
        except Exception as e:
            flash(f"An error occurred: {e}", 'error')

    # Recent transactions (all, sorted descending). We will slice in the template to only display latest 5.
    transactions = []
    if account_number is not None:
        txns_raw = db_query(
            "SELECT timedate, remarks, amount FROM transactions WHERE account_number=? ORDER BY timedate DESC",
            (account_number,)
        )
        for t in txns_raw:
            ts_raw, remarks, amount = t[0], t[1], t[2]
            ts_short = ts_raw
            try:
                dt = datetime.fromisoformat(ts_raw)
                ts_short = dt.strftime("%Y-%m-%d %H:%M")
            except Exception:
                try:
                    dt = datetime.strptime(ts_raw.split()[0], "%Y-%m-%d")
                    ts_short = dt.strftime("%Y-%m-%d")
                except Exception:
                    pass
            transactions.append({"time": ts_short, "remarks": remarks, "amount": amount})

    # cards demo
    cards_list = [
        {"type": "Debit", "mask": f"XXXX-XXXX-{str(account_number)[-4:] if account_number else '----'}", "holder": username.title(), "expiry": "10/28"}
    ]

    # savings UI values
    savings_goal_value = 5000
    try:
        savings_percent = int((savings_amount / savings_goal_value) * 100) if savings_goal_value else 0
        savings_percent = max(0, min(100, savings_percent))
    except Exception:
        savings_percent = 0

    return render_template('dashboard.html',
                           username=username.capitalize(),
                           account_number=account_number,
                           balance=current_balance,
                           savings_amount=savings_amount,
                           savings_goal=savings_goal_value,
                           savings_percent=savings_percent,
                           transactions=transactions,
                           cards=cards_list)

@app.route('/transactions')
def transactions_page():
    """Show all transactions for the logged-in user (full list)."""
    if not check_signed_in():
        return redirect(url_for('index'))
    bobj = get_bank_object()
    if not bobj:
        flash("Session error. Please sign in again.", "error")
        return redirect(url_for('index'))

    account_number = getattr(bobj, "_Bank__account_number", None)
    all_txns = []
    if account_number is not None:
        txns_raw = db_query(
            "SELECT timedate, remarks, amount FROM transactions WHERE account_number=? ORDER BY timedate DESC",
            (account_number,)
        )
        for t in txns_raw:
            ts_raw, remarks, amount = t[0], t[1], t[2]
            ts_short = ts_raw
            try:
                dt = datetime.fromisoformat(ts_raw)
                ts_short = dt.strftime("%Y-%m-%d %H:%M")
            except Exception:
                try:
                    dt = datetime.strptime(ts_raw.split()[0], "%Y-%m-%d")
                    ts_short = dt.strftime("%Y-%m-%d")
                except Exception:
                    pass
            all_txns.append({"time": ts_short, "remarks": remarks, "amount": amount})

    return render_template('transactions.html', transactions=all_txns)

@app.route('/move_to_savings', methods=['POST'])
def move_to_savings():
    if not check_signed_in():
        return redirect(url_for('index'))
    username = session['username']
    try:
        amt = int(request.form.get('amount') or 0)
        if amt <= 0:
            flash("Enter a positive amount.", "error")
            return redirect(url_for('dashboard'))

        row = db_query("SELECT balance, savings, account_number FROM customers WHERE username=?", (username,))
        if not row:
            flash("User not found.", "error")
            return redirect(url_for('dashboard'))
        balance, savings, acc = row[0][0], row[0][1], row[0][2]
        if amt > balance:
            flash("Not enough balance to move to savings.", "error")
            return redirect(url_for('dashboard'))

        new_balance = balance - amt
        new_savings = savings + amt
        db_query("UPDATE customers SET balance=?, savings=? WHERE username=?", (new_balance, new_savings, username))
        db_query("INSERT INTO transactions (timedate, account_number, remarks, amount) VALUES (?, ?, ?, ?)",
                 (str(datetime.now()), acc, "Move to Savings", -amt))
        flash(f"Moved ₹{amt} to savings.", "success")
    except ValueError:
        flash("Enter a valid integer amount.", "error")
    except Exception as e:
        flash(f"Error: {e}", "error")
    return redirect(url_for('dashboard'))

@app.route('/move_from_savings', methods=['POST'])
def move_from_savings():
    if not check_signed_in():
        return redirect(url_for('index'))
    username = session['username']
    try:
        amt = int(request.form.get('amount') or 0)
        if amt <= 0:
            flash("Enter a positive amount.", "error")
            return redirect(url_for('dashboard'))

        row = db_query("SELECT balance, savings, account_number FROM customers WHERE username=?", (username,))
        if not row:
            flash("User not found.", "error")
            return redirect(url_for('dashboard'))
        balance, savings, acc = row[0][0], row[0][1], row[0][2]

        if amt > savings:
            flash("Not enough savings to transfer.", "error")
            return redirect(url_for('dashboard'))

        new_savings = savings - amt
        new_balance = balance + amt
        db_query("UPDATE customers SET balance=?, savings=? WHERE username=?", (new_balance, new_savings, username))
        db_query("INSERT INTO transactions (timedate, account_number, remarks, amount) VALUES (?, ?, ?, ?)",
                 (str(datetime.now()), acc, "Move from Savings", amt))
        flash(f"Transferred ₹{amt} from savings to balance.", "success")
    except ValueError:
        flash("Enter a valid integer amount.", "error")
    except Exception as e:
        flash(f"Error: {e}", "error")
    return redirect(url_for('dashboard'))

@app.route('/transfer', methods=['GET', 'POST'])
def transfer():
    if not check_signed_in():
        return redirect(url_for('index'))
    bobj = get_bank_object()
    if not bobj:
        flash("Session error. Please sign in again.", "error")
        return redirect(url_for('index'))
    if request.method == 'POST':
        try:
            receive_acc = int(request.form.get('receive_acc'))
            amount = int(request.form.get('amount'))
            if amount <= 0:
                flash("Transfer amount must be positive.", 'error')
                return redirect(url_for('transfer'))
            bobj.fund_transfer(receive_acc, amount)
            flash(f"Successfully transferred ₹{amount} to A/C {receive_acc}.", 'success')
            return redirect(url_for('dashboard'))
        except ValueError:
            flash("Please enter valid numbers for Account Number and Amount.", 'error')
        except Exception as e:
            flash(f"Transfer failed. Check details or balance. {e}", 'error')
    return render_template('transfer.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash("You have been logged out.", 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    print("Starting SecureBank app")
    print("Working directory:", os.getcwd())
    app.run(debug=True)
