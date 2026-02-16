from flask_login import LoginManager

from application.database import User


class Login():
    def __init__(self, app):
        login_manager = LoginManager()
        login_manager.login_view = "app.login"
        login_manager.init_app(app)

        @login_manager.user_loader
        def load_user(user_id):
            return User.get_user_by_id(user_id)
