from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import pandas as pd
import os

app = Flask(__name__)
app.secret_key = 'super_secret_key'  # Замените на случайный ключ для безопасности

# Функция для проверки, является ли пользователь админом
def is_admin(username):
    return username in ['admin', 'VP_Krymtseva']

# Загрузка пользователей из users.xlsx
def load_users():
    users = {}
    courses = {}
    if os.path.exists('users.xlsx'):
        try:
            df = pd.read_excel('users.xlsx', engine='openpyxl')
            df = df.fillna('')
            for index, row in df.iterrows():
                login = str(row['login']).strip()
                password = str(row['password']).strip()
                course = 'Информатика'
                users[login] = password
                courses[login] = course
                print(f"Загружен пользователь: логин={login}, пароль={password}, курс={course}")
        except Exception as e:
            print(f"Ошибка при чтении users.xlsx: {e}")
    else:
        print("Файл users.xlsx не найден!")
    print(f"Все пользователи: {users}")
    print(f"Курсы: {courses}")
    return users, courses

# Загрузка тем из topics.xlsx
def load_topics():
    topics = {}
    if os.path.exists('topics.xlsx'):
        try:
            df = pd.read_excel('topics.xlsx', engine='openpyxl')
            df = df.fillna('')
            for index, row in df.iterrows():
                topic_id = int(row['id']) if pd.notna(row['id']) and str(row['id']).strip() else index + 1
                topics[topic_id] = {
                    'course': 'Информатика',
                    'title': str(row['title']).strip(),
                    'description': str(row['description']).strip(),
                    'content': str(row['content']).strip(),
                    'id': topic_id
                }
                print(f"Загружена тема: id={topic_id}, курс={topics[topic_id]['course']}, название={topics[topic_id]['title']}")
        except Exception as e:
            print(f"Ошибка при чтении topics.xlsx: {e}")
    else:
        print("Файл topics.xlsx не найден!")
    print(f"Все темы: {topics}")
    return topics

# Сохранение тем в topics.xlsx
def save_topics(topics):
    df = pd.DataFrame.from_dict(topics, orient='index')
    df.to_excel('topics.xlsx', index=False, engine='openpyxl')
    print(f"Сохранены темы: {topics}")

# Удаление темы
def delete_topic(topic_id):
    topics = load_topics()
    if topic_id in topics:
        del topics[topic_id]
        save_topics(topics)
        print(f"Удалена тема с id={topic_id}")
        return True
    print(f"Тема с id={topic_id} не найдена")
    return False

# Создание/обновление темы
def save_or_update_topic(topic):
    topics = load_topics()
    if topic.get('id'):
        if topic['id'] in topics:
            topics[topic['id']] = topic
        else:
            print(f"Тема с id={topic['id']} не найдена для обновления")
            return None
    else:
        max_id = max(topics.keys(), default=0) if topics else 0
        topic['id'] = max_id + 1
        topics[topic['id']] = topic
    for t in topics.values():
        t['content'] = str(t.get('content', ''))
        t['course'] = 'Информатика'
        t['title'] = str(t.get('title', ''))
        t['description'] = str(t.get('description', ''))
    save_topics(topics)
    print(f"Сохранена/обновлена тема: {topic}")
    return topic['id']

# Маршрут для логина
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login = request.form.get('login', '').strip()
        password = request.form.get('password', '').strip()
        print(f"Попытка входа: логин={login}, пароль={password}")
        users, courses = load_users()
        print(f"Сравниваем: {login} в {list(users.keys())} и {password} с {users.get(login, 'Не найден')}")
        if login in users and users[login] == password:
            session['logged_in'] = True
            session['username'] = login
            session['course'] = 'Информатика'
            print(f"Сессия установлена: {session}")
            flash('Успешный вход!', 'success')
            return redirect(url_for('courses'))
        else:
            print("Ошибка входа: неверный логин или пароль")
            flash('Неверный логин или пароль', 'error')
    return render_template('login.html')

# Главная страница после логина
@app.route('/courses')
def courses():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    username = session.get('username')
    course = 'Информатика'
    return render_template('courses.html', username=username, course=course)

# Страница списка курсов ОИБАС
@app.route('/oibas_courses')
def oibas_courses():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    username = session.get('username')
    course = 'Информатика'
    return render_template('oibas_courses.html', username=username, course=course)

# Обработка создания/обновления темы
@app.route('/topics', methods=['POST', 'PUT'])
def topics():
    if not session.get('logged_in'):
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    print(f"Полученные данные: {data}")
    if not data or 'title' not in data or 'description' not in data or 'content' not in data:
        return jsonify({'error': 'Invalid data'}), 400
    topic = {
        'title': data['title'],
        'description': data['description'],
        'content': data.get('content', '')
    }
    if data.get('id'):
        topic['id'] = int(data['id'])
    topic['course'] = 'Информатика'
    new_id = save_or_update_topic(topic)
    if new_id:
        return jsonify({'message': 'Topic saved', 'id': new_id}), 200
    else:
        return jsonify({'error': 'Failed to save topic'}), 500

# Удаление темы
@app.route('/delete_topic/<int:topic_id>', methods=['POST'])
def delete_topic_route(topic_id):
    if not session.get('logged_in'):
        return jsonify({'error': 'Unauthorized'}), 401
    if delete_topic(topic_id):
        flash('Тема успешно удалена!', 'success')
    else:
        flash('Ошибка при удалении темы.', 'error')
    return redirect(url_for('oibas_courses'))

# Страница тем конкретного курса
@app.route('/course_topics/<course_name>')
def course_topics(course_name):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    username = session.get('username')
    is_admin_user = is_admin(username)
    print(f"Пользователь {username} является админом: {is_admin_user}")
    if course_name != 'Информатика':
        flash('Доступ только к курсу Информатика', 'error')
        return redirect(url_for('oibas_courses'))
    topics = load_topics()
    course_topics = [t for t in topics.values() if t['course'] == 'Информатика']
    return render_template('course_topics.html', username=username, course=course_name, topics=course_topics, is_admin=is_admin_user)

# Страница деталей темы
@app.route('/topic/<int:topic_id>')
def topic_detail(topic_id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    username = session.get('username')
    topics = load_topics()
    topic = topics.get(topic_id)
    if not topic or topic['course'] != 'Информатика':
        flash('Тема не найдена', 'error')
        return redirect(url_for('oibas_courses'))
    course = topic['course']
    all_topics = [t for t in topics.values() if t['course'] == 'Информатика']
    current_index = next((i for i, t in enumerate(all_topics) if t['id'] == topic_id), None)
    prev_url = url_for('topic_detail', topic_id=all_topics[current_index - 1]['id']) if current_index > 0 else None
    next_url = url_for('topic_detail', topic_id=all_topics[current_index + 1]['id']) if current_index < len(all_topics) - 1 else None
    return render_template('topic_detail.html', username=username, course=course, topic=topic, prev_url=prev_url, next_url=next_url)

# Страница конструктора тем
@app.route('/topic_constructor')
def topic_constructor():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    username = session.get('username')
    course = 'Информатика'
    return render_template('topic_constructor.html', username=username, course=course)

# Выход из аккаунта
@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    session.pop('username', None)
    session.pop('course', None)
    flash('Вы вышли из аккаунта', 'info')
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)