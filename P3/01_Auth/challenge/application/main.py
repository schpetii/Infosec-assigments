from functools import wraps

from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import current_user, login_user, logout_user, login_required
from werkzeug.security import check_password_hash

from application.login import Login
from application.logger import Logger
from application.config import ProductionConfig
from application.database import Database, User, Group

app = Flask(__name__)
app.config.from_object(ProductionConfig())

Logger(app)
Database(app)
Login(app)


def redirect_if_authenticated(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.is_authenticated:
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return decorated_function


@app.route("/")
def index():
    return render_template("index.html", groups=Group.get_all())


@app.route("/register", methods=["GET", "POST"])
@redirect_if_authenticated
def register():
    match request.method:
        case "GET":
            return render_template("register.html")
        case "POST":
            username = request.form.get("username")
            password = request.form.get("password")

            if User.get_all(username):
                flash("User already exists.")
                return redirect(url_for("register"))

            User.insert(User(username=username, password=password))
            return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
@redirect_if_authenticated
def login():
    match request.method:
        case "GET":
            return render_template("login.html")
        case "POST":
            username = request.form.get("username")
            password = request.form.get("password")

            if not username or not password:
                flash("Please check your login details and try again.")
                return redirect(url_for("login"))

            user = User.get_all(username)

            if not user or not check_password_hash(user.password, password):
                flash("Please check your login details and try again.")
                return redirect(url_for("login"))

            login_user(user, remember=False)
            return redirect(url_for("index"))


@app.route("/testruns/latest")
@login_required
def latest_group_test_run():
    group_id = request.args.get("groupId")

    if group_id:
        group = Group.get_by_id(group_id)

        if not group:
            return "Group not found.", 404

        if not group.latest_test_run:
            flash("No test runs found.")
            return redirect(url_for("index"))

        return group.latest_test_run.flags

    latest_test_run = current_user.latest_test_run

    if not latest_test_run:
        flash("No test runs found.")
        return redirect(url_for("index"))

    return current_user.latest_test_run.flags


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))
