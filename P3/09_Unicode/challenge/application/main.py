from flask import Flask, request, render_template, redirect, url_for, flash
from flask_login import login_required, current_user, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from functools import wraps
from unicodedata import normalize
from urllib.parse import unquote

from application.login import Login
from application.logger import Logger
from application.config import ProductionConfig
from application.database import Database, User

app = Flask(__name__)
app.config.from_object(ProductionConfig())

Logger(app)
Database(app)
Login(app)


def redirect_if_authenticated(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.is_authenticated:
            return redirect(url_for("home"))
        return f(*args, **kwargs)
    return decorated_function


@app.route("/home")
@login_required
def home():
    return render_template("index.html")


@app.route("/profile")
@login_required
def profile():
        return render_template("profile.html")


@app.route("/")
@app.route("/login", methods=["GET", "POST"])
@redirect_if_authenticated
def login():
    match request.method:
        case "GET":
            return render_template("login.html")
        case "POST":
            username = request.form.get("login-username")
            password = request.form.get("login-password")

            if not username or not password:
                flash("Please check your login details and try again.")
                return redirect(url_for("login"))

            user = User.get_all(normalize("NFC", unquote(username)))
            if not user or not check_password_hash(user.password, password):
                flash("Please check your login details and try again.")
                return redirect(url_for("login"))
            login_user(user)
            return redirect(url_for("home"))


@app.route("/register", methods=["GET", "POST"])
@redirect_if_authenticated
def register():
    match request.method:
        case "GET":
            return render_template("register.html")
        case "POST":
            username = request.form.get("register-username")
            password = request.form.get("register-password")

            if not username or not password:
                flash("Please check your registration details and try again.")
                return redirect(url_for("register"))

            if User.get_all(username):
                flash("User already exists.")
                return redirect(url_for("register"))

            user = User(normalize("NFC", unquote(username)),
                        generate_password_hash(password),
                        normalize("NFC", unquote(username)),
                        "user")
            User.insert_into_database(user)
            return redirect(url_for("login"))


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))
