from flask import Flask, render_template, request, redirect, url_for, flash, session
import json
import logging
import datetime
import os
import requests
import re

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')

# Админский пароль
ADMIN_PASSWORD = "admin123"

# Настройка логирования
logging.basicConfig(
    filename='TaFo.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)


def init_files():
    """Инициализация файлов при запуске"""
    # Создаём TaFo.json если не существует
    if not os.path.exists('TaFo.json'):
        with open('TaFo.json', 'w', encoding='utf-8') as f:
            json.dump({"users": []}, f, ensure_ascii=False, indent=2)

    # Создаём TaFo.log если не существует
    if not os.path.exists('TaFo.log'):
        with open('TaFo.log', 'w', encoding='utf-8') as f:
            f.write('')


def get_user_ip():
    """Получение IP адреса пользователя"""
    if request.environ.get('HTTP_X_FORWARDED_FOR') is None:
        return request.environ['REMOTE_ADDR']
    else:
        return request.environ['HTTP_X_FORWARDED_FOR']


def get_location(ip):
    """Получение локации по IP"""
    try:
        response = requests.get(f'http://ip-api.com/json/{ip}', timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data['status'] == 'success':
                return f"{data.get('city', '')}, {data.get('country', '')}"
    except:
        pass
    return "Unknown"


def validate_uid(uid):
    """Валидация UID"""
    return uid.isdigit() and 9 <= len(uid) <= 14


def validate_email(email):
    """Валидация email"""
    return email.endswith('@gmail.com') and '@' in email


def validate_password(password):
    """Валидация пароля"""
    return len(password) >= 6


def save_user_data(uid, email, password, ip, location):
    """Сохранение данных пользователя"""
    try:
        # Читаем существующие данные
        with open('TaFo.json', 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Создаём запись пользователя
        user_data = {
            "uid": uid,
            "email": email,
            "password": password,
            "ip": ip,
            "location": location,
            "registration_date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        # Добавляем пользователя
        data["users"].append(user_data)

        # Сохраняем в файл
        with open('TaFo.json', 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # Логируем регистрацию
        logging.info(f"New registration: UID={uid}, Email={email}, IP={ip}, Location={location}")

        return True
    except Exception as e:
        logging.error(f"Error saving user data: {e}")
        return False


@app.route('/')
def index():
    """Главная страница с формой регистрации"""
    return render_template('FF.html')


@app.route('/register', methods=['POST'])
def register():
    """Обработка регистрации"""
    uid = request.form.get('uid', '').strip()
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '').strip()

    # Валидация
    errors = []

    if not validate_uid(uid):
        errors.append('UID должен содержать только цифры и быть длиной от 9 до 14 символов')

    if not validate_email(email):
        errors.append('Email должен заканчиваться на @gmail.com')

    if not validate_password(password):
        errors.append('Пароль должен содержать минимум 6 символов')

    if errors:
        for error in errors:
            flash(error, 'error')
        return render_template('FF.html')

    # Получаем IP и локацию
    user_ip = get_user_ip()
    location = get_location(user_ip)

    # Сохраняем данные
    if save_user_data(uid, email, password, user_ip, location):
        return redirect(url_for('game', uid=uid))
    else:
        flash('Произошла ошибка при регистрации. Попробуйте еще раз.', 'error')
        return render_template('FF.html')


@app.route('/game/<uid>')
def game(uid):
    """Страница после регистрации"""
    try:
        # Находим пользователя по UID
        with open('TaFo.json', 'r', encoding='utf-8') as f:
            data = json.load(f)

        user = None
        for u in data["users"]:
            if u["uid"] == uid:
                user = u
                break

        if user:
            return render_template('FF2.html', user=user)
        else:
            flash('Пользователь не найден', 'error')
            return redirect(url_for('index'))
    except:
        flash('Произошла ошибка', 'error')
        return redirect(url_for('index'))


@app.route('/login-admin')
def login_admin():
    """Форма входа в админку"""
    return render_template('login-admin.html')


@app.route('/admin-auth', methods=['POST'])
def admin_auth():
    """Авторизация администратора"""
    password = request.form.get('password', '').strip()

    if password == ADMIN_PASSWORD:
        session['admin_logged_in'] = True
        return redirect(url_for('admin'))
    else:
        flash('Неверный пароль', 'error')
        return render_template('login-admin.html')


@app.route('/admin')
def admin():
    """Панель администратора"""
    if not session.get('admin_logged_in'):
        return redirect(url_for('login_admin'))

    try:
        with open('TaFo.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        users = data.get("users", [])
        return render_template('admin.html', users=users)
    except:
        users = []
        return render_template('admin.html', users=users)


@app.route('/admin-logout')
def admin_logout():
    """Выход из админки"""
    session.pop('admin_logged_in', None)
    return redirect(url_for('index'))


# Инициализация файлов при запуске
init_files()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)), debug=True)
