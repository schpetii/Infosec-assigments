from http import HTTPStatus
from flask import Flask, abort, request, render_template, g

from application.logger import Logger
from application.config import ProductionConfig
from application.database import Database, Exam, User, Subscriber

app = Flask(__name__)
app.config.from_object(ProductionConfig())

Logger(app)
Database(app)


@app.route("/")
def index():
    search = request.args.get("search")
    return render_template("index.html", exams=Exam.get_all(search))


@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.post("/subscribe")
def subscribe():
    email = g.data.get("email", None)

    if not email:
        return "Email missing", HTTPStatus.BAD_REQUEST

    if not Subscriber.add(email.replace(" ", "")):
        return "Internal error", HTTPStatus.INTERNAL_SERVER_ERROR

    return "Success", HTTPStatus.ACCEPTED


@app.post("/reset-password")
def reset_password():
    username = g.data.get("username", None)
    reset_token = g.data.get("token", None)

    if not username or not reset_token:
        return "Username or token missing", HTTPStatus.BAD_REQUEST

    if not User.check_reset_token(username, reset_token):
        return "Invalid username or token", HTTPStatus.UNAUTHORIZED

    return app.config["FLAG"]


@app.before_request
def handle_data():
    if request.method != "POST":
        return

    g.data = request.json if request.content_type == "application/json" else request.form.to_dict()


@app.before_request
def waf():
    blocked = ["select", "where", "from", "and", "-", "'"]

    for _, value in enumerate(request.form.values()):
        if  any(substring in value.lower() for substring in blocked):
            app.logger.warn("Blocked malicious request")
            return abort(451, "Hack detected!!!!")
