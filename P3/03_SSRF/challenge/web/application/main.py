import string
import requests

from http import HTTPStatus
from urllib.parse import urlparse
from flask import Flask, request, render_template

from application.logger import Logger
from application.config import ProductionConfig

ILLEGAL_INPUTS = [
    "\\", "%", "'", "\"", "_", "[", "]", " ",
    "::", "localhost", "ssrf",
    *string.digits
]

app = Flask(__name__)
app.config.from_object(ProductionConfig())

Logger(app)


@app.route("/")
def index():
    return render_template("index.html")


@app.post("/source")
def source():
    url = request.json.get("url", "").lower()

    if not url:
        return "URL parameter is required", HTTPStatus.BAD_REQUEST

    parsed = urlparse(url, scheme="http", allow_fragments=False)

    if not parsed.hostname:
        return "Invalid URL specified", HTTPStatus.BAD_REQUEST

    if parsed.scheme not in ["http", "https"]:
        return "Invalid protocol specified", HTTPStatus.BAD_REQUEST

    if any(x in parsed.geturl() for x in ILLEGAL_INPUTS):
        return "Forbidden characters in URL", HTTPStatus.BAD_REQUEST

    if "//vault" in parsed.geturl():
        return "Access to internal vault service is forbidden", HTTPStatus.FORBIDDEN

    return requests.get(parsed.geturl(), allow_redirects=False).text
