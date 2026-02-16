import logging

from flask import request
from flask_login import current_user
from werkzeug.exceptions import HTTPException


class Logger():
    def __init__(self, app):
        gunicorn_logger = logging.getLogger("gunicorn.error")
        app.logger.handlers = gunicorn_logger.handlers
        app.logger.setLevel(gunicorn_logger.level)

        @app.before_request
        def log_request():
            if request.path == "/favicon.ico" or request.path.startswith("/static"):
                return

            if current_user.is_authenticated:
                app.logger.info("%s (%s)", request, current_user.username)
            else:
                app.logger.info("%s (guest)", request)

        @app.after_request
        def log_response(response):
            if request.path != "/favicon.ico" and not request.path.startswith("/static"):
                app.logger.info("%s", response)

            return response

        @app.errorhandler(HTTPException)
        def handle_exception(exception):
            return {
                "code": exception.code,
                "name": exception.name,
                "description": exception.description
            }, exception.code
