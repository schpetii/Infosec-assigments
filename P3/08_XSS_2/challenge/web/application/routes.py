from functools import wraps

from flask import request, render_template, url_for, redirect, flash, Blueprint, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from application.database import User, Message
from application.utils import escape_string

app = Blueprint("app", __name__)


def redirect_if_authenticated(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.is_authenticated:
            return redirect(url_for("app.index"))
        return f(*args, **kwargs)
    return decorated_function


@app.get("/")
@login_required
def index():
    if current_user.role == "admin":
        with open("flag.txt", "r") as flag:
            return render_template("index.html", wallet=flag.read())

    if current_app.config["SAFEGUARD_MODE"]:
        return redirect(url_for("app.safeguard"))

    return render_template("index.html", wallet="empty")


@app.route("/register", methods=["GET", "POST"])
@redirect_if_authenticated
def register():
    match request.method:
        case "GET":
            return render_template("register.html")
        case "POST":
            username = request.form.get("register_username")
            email = request.form.get("register_email")
            password = request.form.get("register_password")

            if User.get_all(username):
                flash("User already exists.")
                return redirect(url_for("app.register"))

            user = User(username=username,
                        email=email,
                        password=generate_password_hash(password, method="scrypt"))
            User.insert_into_database(user)
            return redirect(url_for("app.login"))


@app.route("/login", methods=["GET", "POST"])
@redirect_if_authenticated
def login():
    match request.method:
        case "GET":
            return render_template("login.html")
        case "POST":
            username = request.form.get("login_username")
            password = request.form.get("login_password")

            if not username or not password:
                flash("Please check your login details and try again.")
                return redirect(url_for("app.login"))

            user = User.get_all(username)
            if not user or not check_password_hash(user.password, password):
                flash("Please check your login details and try again.")
                return redirect(url_for("app.login"))
            login_user(user, remember=False)
            return redirect(url_for("app.index"))


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("app.login"))


@app.route("/account/<int:uid>", methods=["GET", "POST"])
@login_required
def account(uid: str):
    # Only admins can view and update other user's account settings!
    if str(uid) != str(current_user.get_id()) and current_user.role != "admin":
        return redirect(url_for("app.account", uid=current_user.get_id()))

    match request.method:
        case "GET":
            return render_template("account.html", user=User.get_user_by_id(uid))
        case "POST":
            email = request.form.get("email")
            note = request.form.get("note")

            if email and note:
                User.update(uid, email, note)
                flash("Account updated successfully.")
            else:
                flash("Please enter a valid email and note.")

    return render_template("account.html", user=User.get_user_by_id(uid))


@app.route("/safeguard", methods=["GET", "POST"])
@login_required
def safeguard():
    match request.method:
        case "GET":
            if current_user.role == "admin":
                messages = Message.get_all()

                for message in messages:
                    message.name = escape_string(message.name)
                    message.message = escape_string(message.message)
                    print(message.message)

                return render_template("safeguard.html", messages=messages)

            return render_template("safeguard.html")
        case "POST":
            name = request.form.get("username")
            message = request.form.get("message")

            if not name or not message:
                flash("Please enter your name and a message.")
                return redirect(url_for("app.safeguard"))

            Message.insert(Message(name, message))
            flash("Message sent successfully.")
            return redirect(url_for("app.safeguard"))
