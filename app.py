import os
import sqlite3

# Try to import CS50's SQL helper; if unavailable, provide a lightweight fallback
try:
    from cs50 import SQL # type: ignore
except Exception:
    class SQL:
        def __init__(self, url):
            # expect url like sqlite:///finance.db
            if url.startswith("sqlite:///"):
                path = url.replace("sqlite:///", "")
            else:
                path = url
            self.conn = sqlite3.connect(path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row

        def execute(self, query, *args):
            cur = self.conn.cursor()
            cur.execute(query, args)
            # Commit for modifying queries
            if query.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE", "CREATE", "DROP", "ALTER")):
                self.conn.commit()
            # For SELECT, return list of dicts
            if query.lstrip().upper().startswith("SELECT"):
                rows = cur.fetchall()
                return [dict(row) for row in rows]
            # For INSERT, return lastrowid like cs50.SQL
            if query.lstrip().upper().startswith("INSERT"):
                return cur.lastrowid
            return []
from flask import Flask, flash, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
import datetime as dt
import csv

from helpers import apology, login_required, lookup, usd

# Configure application
app = Flask(__name__)

# Custom filter
app.jinja_env.filters["usd"] = usd

# Configure session to use filesystem (instead of signed cookies)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Configure CS50 Library to use SQLite database
db = SQL("sqlite:///finance.db")

companies = {}
with open("companies.csv") as f:
    read = csv.DictReader(f)
    for row in read:
        companies[row["name"]] = row["symbol"]


@app.after_request
def after_request(response):
    """Ensure responses aren't cached"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


@app.route("/")
@login_required
def index():
    """Show portfolio of stocks"""
    current_user = session["user_id"]
    portfolio = db.execute("SELECT * FROM portfolios WHERE user_id = ?", current_user)
    balance = db.execute("SELECT cash FROM users WHERE id = ?", current_user)[0]["cash"]
    stock_prices = {}
    total = balance
    for row in portfolio:
        price = lookup(row["stock"])["price"]
        stock_prices[row["stock"]] = price
        total += price*row["shares"]

    return render_template("index.html", portfolio = portfolio, balance = balance, stock_prices = stock_prices, total=total)

@app.route("/buy", methods=["GET", "POST"])
@login_required
def buy():
    """Buy shares of stock"""
    if request.method == "POST":
        current_user = session["user_id"]
        balance = db.execute("SELECT cash FROM users WHERE id = ?", current_user)[0]["cash"]
        symbol = request.form.get("symbol").upper()
        buying = lookup(symbol)
        shares = request.form.get("shares")
        if not buying:
            return apology("Please input a valid symbol", 403)
        elif not shares or not shares.isdigit():
            return apology("Please input valid amount of shares", 403)
        elif not int(shares) > 0:
            return apology("Please input valid amount of shares", 403)
        elif (int(shares) * buying["price"]) > balance:
            return apology("Broke Boy")
        shares = int(shares)
        bought = shares * buying["price"]
        timestamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        db.execute("""
                    INSERT INTO transactions (user_id, symbol, shares, price, transaction_type, transaction_amount, timestamp) VALUES (?, ?, ?, ?, "BUY", ?, ?)
                   """, current_user, symbol, shares, buying["price"], bought, timestamp)
        db.execute("UPDATE users SET cash = ?", balance - bought)
        current_shares = db.execute("SELECT shares FROM portfolios WHERE user_id = ? AND stock = ?", current_user, symbol)
        if current_shares:
            db.execute("UPDATE portfolios SET shares = ? WHERE user_id = ? AND stock = ?",
                       current_shares[0]["shares"] + shares, current_user, symbol)
        else:
            db.execute("INSERT INTO portfolios (user_id, stock, shares) VALUES (?, ?, ?)", current_user, symbol, shares)
        return redirect("/")
    else:
        return render_template("buy.html", companies=companies)


@app.route("/history")
@login_required
def history():
    """Show history of transactions"""
    current_user = session["user_id"]
    transaction_history = db.execute("SELECT * FROM transactions WHERE user_id = ?", current_user)
    return render_template("history.html", transaction_history=transaction_history)


@app.route("/login", methods=["GET", "POST"])
def login():
    """Log user in"""

    # Forget any user_id
    session.clear()

    # User reached route via POST (as by submitting a form via POST)
    if request.method == "POST":
        # Ensure username was submitted
        if not request.form.get("username"):
            return apology("must provide username", 403)

        # Ensure password was submitted
        elif not request.form.get("password"):
            return apology("must provide password", 403)

        # Query database for username
        rows = db.execute(
            "SELECT * FROM users WHERE username = ?", request.form.get("username")
        )

        # Ensure username exists and password is correct
        if not check_password_hash(
            rows[0]["hash"], request.form.get("password")
        ):
            return apology("invalid username and/or password", 403)

        # Remember which user has logged in
        session["user_id"] = rows[0]["id"]

        # Redirect user to home page
        return redirect("/")

    # User reached route via GET (as by clicking a link or via redirect)
    else:
        return render_template("login.html")


@app.route("/logout")
def logout():
    """Log user out"""
    # Forget any user_id
    session.clear()

    # Redirect user to login form
    return redirect("/")


@app.route("/quote", methods=["GET", "POST"])
@login_required
def quote():
    """Get stock quote."""
    if request.method == 'POST':
        quote = lookup(request.form.get("symbol"))
        if quote:
            quote["price"] = usd(quote["price"])
            return render_template("quoted.html", quote=quote)
    return render_template("quote.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Register user"""
    if request.method == 'POST':
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")
        rows = db.execute(
            "SELECT * FROM users WHERE username = ?", username
        )
        if not username:
            return apology("must provide username", 403)
        elif not password:
            return apology("must provide password", 403)
        elif not (password == confirmation):
            return apology("Passwords should match", 403)
        elif rows:
            return apology("User already exists", 403)
        id = db.execute("INSERT into users (username, hash) VALUES (?, ?)", username, generate_password_hash(password))
        session["user_id"] = id
        return redirect("/login")
    else:
        return render_template("register.html")


@app.route("/sell", methods=["GET", "POST"])
@login_required
def sell():
    """Sell shares of stock"""
    current_user = session["user_id"]
    portfolio = db.execute("SELECT * FROM portfolios WHERE user_id = ?", current_user)
    if request.method == "POST":
        symbol = request.form.get("stock")
        existing = db.execute("SELECT id, shares FROM portfolios WHERE stock = ? AND user_id = ?", symbol, current_user)
        if not existing:
            return apology("Please select a valid stock", 403)
        user_stock_id = existing[0]["id"]
        shares_have = existing[0]["shares"]
        shares_sell = request.form.get("shares")
        shares_have = db.execute("SELECT shares FROM portfolios WHERE id = ?", user_stock_id)[0]["shares"]
        if not shares_sell.isdigit():
            return apology("Please select valid amount of shares", 403)
        shares_sell = int(shares_sell)
        if shares_sell > shares_have:
            return apology("Can't Sell More Than What You Have", 403)
        price = lookup(symbol)["price"]
        balance = db.execute("SELECT cash FROM users WHERE id = ?", current_user)[0]["cash"]
        new_balance = (shares_sell * price) + balance
        db.execute("UPDATE users SET cash = ? WHERE id = ?", new_balance, current_user)
        sold_amount = shares_sell * price
        timestamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        db.execute("""
                INSERT INTO transactions (user_id, symbol, shares, price, transaction_type, transaction_amount, timestamp) VALUES (?, ?, ?, ?, "SELL", ?, ?)
                """, current_user, symbol, shares_sell, price, sold_amount, timestamp)
        if shares_sell == shares_have:
            db.execute("DELETE FROM portfolios WHERE id = ?", user_stock_id)
        else:
            db.execute("UPDATE portfolios SET shares = ? WHERE id = ?", shares_have - shares_sell, user_stock_id)
        return redirect("/")
    else:
        if not portfolio:
            return apology("You don't have any shares to sell")
        return render_template("sell.html", portfolio=portfolio)

if __name__ == "__main__":
    app.run(debug=True)