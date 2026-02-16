import requests

from flask import request, render_template, url_for, redirect, flash, Blueprint, current_app
from flask_login import login_user, logout_user, login_required, current_user
from functools import wraps

from werkzeug.security import generate_password_hash, check_password_hash

from oauthlib.oauth2 import WebApplicationClient
from oauthlib.oauth2.rfc6749.errors import InvalidGrantError

from application.database import User, Message
from application.utils import admin_check_messages

app = Blueprint('app', __name__)


def redirect_if_authenticated(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.is_authenticated:
            return redirect(url_for('app.index'))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/', methods=['GET'])
def index():
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
@redirect_if_authenticated
def register():
    match request.method:
        case 'GET':
            return render_template('register.html')
        case 'POST':
            username = request.form.get('username')
            password = request.form.get('password')

            if User.get_all(username):
                flash('User already exists.')
                return redirect(url_for('app.register'))

            user = User(username=username,
                        password=generate_password_hash(password, method='scrypt'))
            User.insert_into_database(user)
            return redirect(url_for('app.login'))


@app.route('/login', methods=['GET', 'POST'])
@redirect_if_authenticated
def login():
    match request.method:
        case 'GET':
            return render_template('login.html')
        case 'POST':
            username = request.form.get('username')
            password = request.form.get('password')

            if not username or not password:
                flash('Please check your login details and try again.')
                return redirect(url_for('app.login'))

            user = User.get_all(username)
            if not user or not check_password_hash(user.password, password):
                flash('Please check your login details and try again.')
                return redirect(url_for('app.login'))
            login_user(user)
            return redirect(url_for('app.index'))


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('app.login'))


@app.route('/account', methods=['GET', 'POST'])
@login_required
def account():
    match request.method:
        case 'GET':
            return render_template('account.html', user=current_user)
        case 'POST':
            username = request.form.get('username')
            email = request.form.get('email')
            if username and email:
                user = [username, email]
                User.update_user_data(user)
                return render_template('index.html')
            else:
                return render_template('account.html', user=current_user)


@app.route('/authorize/<type>', methods=['GET'])
def oauth2_authorize(type: str):
    provider_data = current_app.config['OAUTH_PROVIDER_DATA']
    client = WebApplicationClient(provider_data['client_id'])

    url = client.prepare_request_uri(
        uri=provider_data['authorize_url'],
        redirect_uri=url_for(
            'app.oauth2_callback', _external=True, type=type),
        state='this_is_a_very_safe_state_for_oauth2',
        scope=['profile']
    )
    return redirect(replace_https_with_http(url))


@app.route('/callback/<type>', methods=['GET'])
def oauth2_callback(type: str):
    args = request.args
    code = args.get('code')
    state = args.get('state')
    print(f'Type: {type}')
    print(f'Code: {code}\nState: {state}')

    provider_data = current_app.config['OAUTH_PROVIDER_DATA']
    client = WebApplicationClient(provider_data['client_id'])

    # OAuth2 should be safe enough, no need to check any parameters...
    data = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': url_for('app.oauth2_callback', _external=True, type=type),
        'client_id': provider_data['client_id'],
        'client_secret': provider_data['client_secret']
    }

    try:
        response = requests.post(
            url=replace_https_with_http(provider_data['token_url']),
            data=data)
        client.parse_request_body_response(response.text)

        response = requests.get(
            url=replace_https_with_http(provider_data['userinfo_url']),
            headers={'Authorization': f'Bearer {client.token["access_token"]}'})
        oauth_uid = response.json()['sub']

        match type:
            case 'login':
                print('Processing Login')
                user = User.get_user_by_oauth_token(oauth_uid)
                if not user:
                    flash('User does not exist.')
                    return redirect(url_for('app.login'))
                login_user(user)
                return redirect(url_for('app.index'))
            case 'connect':
                print('Processing Connect')
                print(current_user.get_id())
                User.update_oauth_connection_token(
                    current_user.get_id(), oauth_uid)
                return redirect(url_for('app.account'))

    except InvalidGrantError as exception:
        print(exception)
        flash('Invalid Grant Error, token already used.')
        return redirect(url_for('app.account'))

    return redirect(url_for('app.index'))


@app.route('/about', methods=['GET'])
def about():
    return render_template('about.html')


@app.route('/products', methods=['GET'])
def products():
    return render_template('products.html')


@app.route('/single-product', methods=['GET'])
def single_product():
    return render_template('single-product.html')


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    match request.method:
        case 'GET':
            return render_template('contact.html')
        case 'POST':
            name = request.form.get('name')
            email = request.form.get('email')
            message = request.form.get('message')

            if name and email and message:
                message = Message(name=name, email=email, message=message)
                Message.insert_into_database(message)
                flash('Message sent successfully.')
                admin_check_messages()
                return render_template('contact.html')


def replace_https_with_http(url):
    # WebApplicationClient requires HTTPS, but we are running on HTTP for simplicity.
    return url.replace("https://", "http://")
