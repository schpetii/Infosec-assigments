from jwt import decode

from flask import Flask, render_template, request, flash, redirect, url_for, make_response

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from flask_graphql import GraphQLView
from flask_graphql_auth import GraphQLAuth

from application.login import Login, AuthMutation, schema
from application.logger import Logger
from application.config import ProductionConfig
from application.database import Database

app = Flask(__name__)
app.config.from_object(ProductionConfig())

limiter = Limiter(
    get_remote_address,
    app=app,
    storage_uri="memory://",
)

Logger(app)
Database(app)
Login(app)
GraphQLAuth(app)


@app.route("/")
def index():
    flag = ""
    authenticated = False
    try:
        token = request.cookies.get("token")
        if token:
            content = decode(token, app.config["JWT_SECRET_KEY"], algorithms="HS256")
            if content["identity"] and content["identity"] == "frank":
                flag = app.config["FLAG"]
                authenticated = True
    except Exception as e:
        print(f"Error in decoding token: {e}")
    return render_template("index.html", authenticated=authenticated, flag=flag)


@app.route("/login", methods=["Post"])
@limiter.limit("1 per 10 seconds")
def login():
    username = request.form.get("username")
    password = request.form.get("password")
    multi_factor = request.form.get("2fa")

    result = AuthMutation.mutate(None, None, username, password, multi_factor)
    if result:
        response = make_response(redirect(url_for("index")))
        response.set_cookie("token", result.access_token)
        return response
    else:
        flash("Please check your login details and try again.")
        return redirect(url_for("index"))


@app.route("/logout", methods=["GET"])
@limiter.limit("1 per 10 seconds")
def logout():
    response = make_response(redirect(url_for("index")))
    response.set_cookie("token", "", expires=0)
    return response


@app.route("/graphql", methods=["POST", "GET"])
@limiter.limit("1 per 10 seconds")
def graphql():
    return GraphQLView.as_view(
        "graphql",
        schema=schema,
        graphiql=True
    )()


@app.errorhandler(429)
def too_many_requests(_):
    return render_template("too_many_requests.html"), 429
