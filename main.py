from flask import Flask, render_template, request, redirect, url_for, session, flash
import math
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'super-secret-key-change-me'  # Обязательно поменяйте в реальном проекте

DB_PATH = 'users.db'

# ---------- РАБОТА С БД ----------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        ''')

def fmt(num):
    """Форматирует число: убирает .0 у целых чисел."""
    if num == int(num):
        return int(num)
    return num

# ---------- АВТОРИЗАЦИЯ ----------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        password2 = request.form.get('password2', '')

        if not username or not password:
            flash('Заполните все поля!', 'error')
        elif len(password) < 4:
            flash('Пароль должен быть не короче 4 символов!', 'error')
        elif password != password2:
            flash('Пароли не совпадают!', 'error')
        else:
            try:
                with get_db() as conn:
                    conn.execute(
                        'INSERT INTO users (username, password_hash) VALUES (?, ?)',
                        (username, generate_password_hash(password))
                    )
                flash('Регистрация успешна! Войдите.', 'ok')
                return redirect(url_for('login'))
            except sqlite3.IntegrityError:
                flash('Пользователь с таким логином уже существует!', 'error')

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        with get_db() as conn:
            user = conn.execute(
                'SELECT * FROM users WHERE username = ?', (username,)
            ).fetchone()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('home'))
        else:
            flash('Неверный логин или пароль!', 'error')
            return render_template('login.html')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ---------- КАЛЬКУЛЯТОР (защищён) ----------
@app.route("/", methods=['GET', 'POST'])
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    result_calc = None
    error_calc = None
    expression = ''

    result_quad = None
    error_quad = None
    a_val, b_val, c_val = '', '', ''

    result_base = None
    error_base = None
    number_val, from_val, to_val = '', '10', '2'

    if request.method == 'POST':
        form_type = request.form.get('form_type')

        if form_type == 'calc':
            expression = request.form.get('expression', '')
            try:
                allowed = set('0123456789+-*/(). ')
                if not all(char in allowed for char in expression):
                    raise ValueError("Недопустимые символы!")
                result_calc = eval(expression)
            except ZeroDivisionError:
                error_calc = "Деление на ноль!"
            except Exception:
                error_calc = "Ошибка в выражении!"

        elif form_type == 'quad':
            a_val = request.form.get('a', '')
            b_val = request.form.get('b', '')
            c_val = request.form.get('c', '')

            try:
                a = float(a_val)
                b = float(b_val)
                c = float(c_val)

                if a == 0:
                    error_quad = "Коэффициент 'a' не может быть равен нулю!"
                else:
                    D = b**2 - 4*a*c
                    if D > 0:
                        x1 = (-b + math.sqrt(D)) / (2*a)
                        x2 = (-b - math.sqrt(D)) / (2*a)
                        result_quad = f"x₁ = {fmt(x1)}, x₂ = {fmt(x2)}"
                    elif D == 0:
                        x = -b / (2*a)
                        result_quad = f"x = {fmt(x)}"
                    else:
                        result_quad = "Корней нет (D < 0)"
            except ValueError:
                error_quad = "Введите корректные числа!"

        elif form_type == 'base':
            number_val = request.form.get('number', '').strip()
            from_val = request.form.get('from_base', '10')
            to_val = request.form.get('to_base', '2')

            try:
                from_b = int(from_val)
                to_b = int(to_val)

                if not (2 <= from_b <= 20 and 2 <= to_b <= 20):
                    raise ValueError("Основание должно быть от 2 до 20!")

                decimal_value = int(number_val, from_b)

                digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                sign = "-" if decimal_value < 0 else ""
                n = abs(decimal_value)

                if n == 0:
                    result_base = "0"
                else:
                    out = ""
                    while n > 0:
                        out = digits[n % to_b] + out
                        n //= to_b
                    result_base = sign + out
            except ValueError as e:
                msg = str(e)
                if "Основание" in msg:
                    error_base = msg
                else:
                    error_base = "Ошибка: проверьте число и основание!"

    return render_template(
        'home.html',
        username=session.get('username'),
        result_calc=result_calc, error_calc=error_calc, expression=expression,
        result_quad=result_quad, error_quad=error_quad,
        a_val=a_val, b_val=b_val, c_val=c_val,
        result_base=result_base, error_base=error_base,
        number_val=number_val, from_val=from_val, to_val=to_val
    )

# ---------- ЗАПУСК ----------
if __name__ == '__main__':
    init_db()
    app.run()