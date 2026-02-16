from flask import Flask, request, render_template

from application.logger import Logger
from application.config import ProductionConfig
from application.database import Database, Exam

app = Flask(__name__)
app.config.from_object(ProductionConfig())

Logger(app)
Database(app)


@app.route("/")
def index():
    find = request.args.get("find")
    return render_template("index.html", exams=Exam.get_all(find))


@app.route("/contact")
def contact():
    return render_template("contact.html")
