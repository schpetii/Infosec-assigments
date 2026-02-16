from functools import wraps
from os.path import dirname, abspath

from flask import request, render_template_string, url_for, redirect, flash, Blueprint
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from application.database import User, Reservation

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
    file = dirname(abspath(__file__)) + '/templates/index.html'
    return render_template_string(open(file).read())


@app.route('/register', methods=['GET', 'POST'])
@redirect_if_authenticated
def register():
    match request.method:
        case 'GET':
            file = dirname(abspath(__file__)) + '/templates/register.html'
            return render_template_string(open(file).read())
        case 'POST':
            firstname = request.form.get('register_firstname')
            lastname = request.form.get('register_lastname')
            username = request.form.get('register_username')
            password = request.form.get('register_password')

            if User.get_all(username):
                flash('User already exists.')
                return redirect(url_for('app.register'))

            user = User(
                firstname=firstname,
                lastname=lastname,
                username=username,
                password=generate_password_hash(password, method='scrypt'))
            User.insert_into_database(user)
            return redirect(url_for('app.login'))


@app.route('/login', methods=['GET', 'POST'])
@redirect_if_authenticated
def login():
    match request.method:
        case 'GET':
            file = dirname(abspath(__file__)) + '/templates/login.html'
            return render_template_string(open(file).read())
        case 'POST':
            username = request.form.get('login_username')
            password = request.form.get('login_password')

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


@app.route('/about', methods=['GET'])
def about():
    file = dirname(abspath(__file__)) + '/templates/about.html'
    return render_template_string(open(file).read())


@app.route('/deals', methods=['GET'])
def deals():
    print(request.full_path)
    location = "Each City"
    if 'Location' in request.args and 'Price' in request.args:
        if not url_contains_invalid_characters(request.args.get('Location')):
            location = request.args.get('Location')

    file = dirname(abspath(__file__)) + '/templates/deals.html'
    file = open(file).read().replace("##location##", location)

    return render_template_string(file)


@app.route('/reservation', methods=['GET', 'POST'])
@login_required
def reservation():
    match request.method:
        case 'GET':
            file = dirname(abspath(__file__)) + '/templates/reservation.html'
            return render_template_string(open(file).read())
        case 'POST':
            name = request.form.get('name')
            number = request.form.get('number')
            guests = request.form.get('guests')
            date = request.form.get('date')
            destination = request.form.get('destination')
            if not name or not number or not guests or not date or not destination:
                flash('Please check your reservation details and try again.')
                return redirect(url_for('app.reservation'))
            else:
                reservation = Reservation(
                    name=name,
                    number=number,
                    guests=guests,
                    date=date,
                    destination=destination)
                Reservation.insert_into_database(reservation)
                return redirect(url_for('app.index'))


def url_contains_invalid_characters(url):
    blocked = ["popen", "run", "call", "check_call", "global", "attr"
               "check_output", "subprocess", "shell", "open", "mro",
               "|", "os", "system", "communicate", "write", "import", ".", "\\x"]

    return any(x in url for x in blocked)
