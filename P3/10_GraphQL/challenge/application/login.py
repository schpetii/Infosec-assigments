import graphene

from flask_login import LoginManager
from flask_graphql_auth import create_access_token
from graphene_sqlalchemy import SQLAlchemyObjectType
from werkzeug.security import check_password_hash

from application.database import User as UserModel


class Login():
    def __init__(self, app):
        login_manager = LoginManager()
        login_manager.login_view = "index"
        login_manager.init_app(app)

        @login_manager.user_loader
        def load_user(user_id):
            return UserModel.get_user_by_id(user_id)


class User(SQLAlchemyObjectType):
    class Meta:
        model = UserModel
        interfaces = (graphene.relay.Node, )


class AuthMutation(graphene.Mutation):
    class Arguments(object):
        username = graphene.String()
        password = graphene.String()
        multi_factor = graphene.String()

    status = graphene.String()
    access_token = graphene.String()

    @classmethod
    def mutate(cls, _, info, username, password, multi_factor):
        user = UserModel.get_all(username)

        if not user or not check_password_hash(user.password, password) or user.multi_factor != multi_factor:
            return {}

        return AuthMutation(
            status="Successful login",
            access_token=create_access_token(identity=username)
        )


class Mutation(graphene.ObjectType):
    auth = AuthMutation.Field()


schema = graphene.Schema(mutation=Mutation)
