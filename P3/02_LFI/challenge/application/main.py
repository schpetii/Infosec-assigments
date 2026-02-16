import os
import hmac
import hashlib

from uuid import uuid4
from http import HTTPStatus
from flask import Flask, request, render_template, redirect, send_file

from application.logger import Logger
from application.config import ProductionConfig

app = Flask(__name__)
app.config.from_object(ProductionConfig())

Logger(app)


def checksum(input):
    key = app.config["HMAC_KEY"].encode()
    return hmac.new(key, f"{input}".encode(), hashlib.sha512).hexdigest()


@app.route("/")
def index():
    return render_template("index.html")


@app.get("/paste")
def get_paste():
    id = request.args.get("id", None)
    hash = request.args.get("hash", None)

    if not id or not hash:
        return "ID and checksum are required", HTTPStatus.BAD_REQUEST

    if hash != checksum(id):
        return render_template("index.html")

    path = os.path.join(os.path.abspath(os.curdir), "files", f"{id}.txt")

    if not os.path.isfile(path):
        return "Paste not found", HTTPStatus.NOT_FOUND

    return send_file(path)


@app.post("/paste")
def create_paste():
    text = request.form.get("text", None)

    if not text:
        return "Text is required", HTTPStatus.BAD_REQUEST

    uuid = uuid4()

    with open(f"files/{uuid}.txt", "w") as paste:
        paste.writelines(text)

    return redirect(f"/paste?id={uuid}&hash={checksum(uuid)}")


@app.route("/testing")
def config():
    # ToDo just for testing, remove before pushing to PROD!
    return dict([(str(x), str(y)) for x, y in app.config.items()])
