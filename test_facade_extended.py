# test_facade_extended.py
# Модульные тесты для FacadeDatabase с использованием реальной PostgreSQL
# Для изоляции тестов используется транзакция, которая откатывается после каждого теста.

import pytest
from facade import FacadeDatabase
from config import DB_CONFIG

# Параметры подключения к тестовой БД (скопируйте из config.py или задайте явно)
TEST_DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'course_enrollment_test',  # обязательно отдельная БД
    'user': 'postgres',
    'password': '05052006'
}

# ----------------------------------------------------------------------
# Фикстура: создание фасада с соединением и откат транзакции после теста
# ----------------------------------------------------------------------
@pytest.fixture
def facade():
    # Создаём экземпляр фасада с тестовой конфигурацией
    db = FacadeDatabase(TEST_DB_CONFIG)
    # Начинаем транзакцию вручную (автокоммит отключаем)
    db.conn.autocommit = False
    # Создаём схему (таблицы) – если они уже существуют, можно предварительно очистить
    db._execute("DROP SCHEMA public CASCADE;")
    db._execute("CREATE SCHEMA public;")
    db._execute("""
        CREATE TABLE users (
            id_user SERIAL PRIMARY KEY,
            login VARCHAR(50) UNIQUE NOT NULL,
            full_name VARCHAR(100) NOT NULL,
            email VARCHAR(100) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) CHECK (role IN ('admin', 'teacher', 'student'))
        );
    """)
    db._execute("""
        CREATE TABLE courses (
            id_course SERIAL PRIMARY KEY,
            title VARCHAR(100) NOT NULL,
            description TEXT,
            id_teacher INTEGER REFERENCES users(id_user) ON DELETE SET NULL
        );
    """)
    db._execute("""
        CREATE TABLE enrollments (
            id_enrollment SERIAL PRIMARY KEY,
            id_student INTEGER REFERENCES users(id_user) ON DELETE CASCADE,
            id_course INTEGER REFERENCES courses(id_course) ON DELETE CASCADE,
            enrollment_date DATE DEFAULT CURRENT_DATE,
            status VARCHAR(20) DEFAULT 'Создана',
            UNIQUE(id_student, id_course)
        );
    """)
    db._execute("""
        CREATE TABLE lessons (
            id_lesson SERIAL PRIMARY KEY,
            id_course INTEGER REFERENCES courses(id_course) ON DELETE CASCADE,
            topic VARCHAR(200) NOT NULL,
            lesson_date TIMESTAMP NOT NULL
        );
    """)
    db._execute("""
        CREATE TABLE homeworks (
            id_homework SERIAL PRIMARY KEY,
            id_lesson INTEGER REFERENCES lessons(id_lesson) ON DELETE CASCADE,
            description TEXT NOT NULL,
            deadline DATE NOT NULL
        );
    """)
    db._execute("""
        CREATE TABLE submissions (
            id_submission SERIAL PRIMARY KEY,
            id_homework INTEGER REFERENCES homeworks(id_homework) ON DELETE CASCADE,
            id_student INTEGER REFERENCES users(id_user) ON DELETE CASCADE,
            answer_text TEXT NOT NULL,
            grade INTEGER,
            comment TEXT,
            status VARCHAR(20) DEFAULT 'sent' CHECK (status IN ('sent', 'checked'))
        );
    """)
    db._execute("""
        CREATE TABLE materials (
            id_material SERIAL PRIMARY KEY,
            id_lesson INTEGER REFERENCES lessons(id_lesson) ON DELETE CASCADE,
            title VARCHAR(200) NOT NULL,
            file_link TEXT NOT NULL
        );
    """)
    db._execute("""
        CREATE TABLE questions (
            id_question SERIAL PRIMARY KEY,
            id_student INTEGER REFERENCES users(id_user) ON DELETE CASCADE,
            id_course INTEGER REFERENCES courses(id_course) ON DELETE CASCADE,
            question_text TEXT NOT NULL,
            asked_date DATE DEFAULT CURRENT_DATE
        );
    """)
    db._execute("""
        CREATE TABLE answers (
            id_answer SERIAL PRIMARY KEY,
            id_question INTEGER REFERENCES questions(id_question) ON DELETE CASCADE,
            answer_text TEXT NOT NULL,
            answered_date DATE DEFAULT CURRENT_DATE
        );
    """)
    
    # Заполнение тестовыми данными
    # Пользователи (id будут присвоены автоинкрементом, но мы явно укажем для надёжности)
    users_data = [
        (1, 'admin1', 'Admin Adminov', 'admin@example.com', 'admin_hash', 'admin'),
        (2, 'teacher1', 'Anna Teacher', 'teacher1@example.com', 'teacher_hash', 'teacher'),
        (3, 'teacher2', 'Dmitry Teacher', 'teacher2@example.com', 'teacher_hash', 'teacher'),
        (4, 'student1', 'Student One', 'student1@example.com', 'student_hash', 'student'),
        (5, 'student2', 'Student Two', 'student2@example.com', 'student_hash', 'student'),
        (6, 'student3', 'Student Three', 'student3@example.com', 'student_hash', 'student'),
        (7, 'student4', 'Student Four', 'student4@example.com', 'student_hash', 'student'),
        (8, 'student5', 'Student Five', 'student5@example.com', 'student_hash', 'student'),
    ]
    for u in users_data:
        db._execute("INSERT INTO users (id_user, login, full_name, email, password_hash, role) VALUES (%s,%s,%s,%s,%s,%s)", u)
    
    # Курсы
    courses_data = [
        (1, 'Python для начинающих', 'Основы Python', 2),
        (2, 'Веб-дизайн', 'HTML/CSS', 3),
        (3, 'Алгоритмы', 'Структуры данных', 2),
    ]
    for c in courses_data:
        db._execute("INSERT INTO courses (id_course, title, description, id_teacher) VALUES (%s,%s,%s,%s)", c)
    
    # Заявки (enrollments)
    enrollments_data = [
        (1, 4, 1, '2025-01-10', 'Принята'),
        (2, 5, 1, '2025-01-11', 'В процессе'),
        (3, 6, 1, '2025-01-12', 'Создана'),
        (4, 4, 2, '2025-01-13', 'Принята'),
        (5, 7, 2, '2025-01-14', 'Завершена'),
        (6, 5, 3, '2025-01-15', 'Создана'),
        (7, 6, 3, '2025-01-16', 'Принята'),
    ]
    for e in enrollments_data:
        db._execute("INSERT INTO enrollments (id_enrollment, id_student, id_course, enrollment_date, status) VALUES (%s,%s,%s,%s,%s)", e)
    
    # Занятия
    lessons_data = [
        (1, 1, 'Введение в Python', '2025-05-10 18:00:00'),
        (2, 1, 'Циклы и условия', '2025-05-17 18:00:00'),
        (3, 2, 'Основы HTML', '2025-05-12 19:00:00'),
        (4, 3, 'Асимптотика', '2025-05-15 17:00:00'),
    ]
    for l in lessons_data:
        db._execute("INSERT INTO lessons (id_lesson, id_course, topic, lesson_date) VALUES (%s,%s,%s,%s)", l)
    
    # Домашние задания
    homeworks_data = [
        (1, 1, 'Калькулятор', '2025-05-20'),
        (2, 2, 'Функции', '2025-05-25'),
        (3, 3, 'Форма регистрации', '2025-05-30'),
        (4, 4, 'Сортировка слиянием', '2025-06-05'),
    ]
    for h in homeworks_data:
        db._execute("INSERT INTO homeworks (id_homework, id_lesson, description, deadline) VALUES (%s,%s,%s,%s)", h)
    
    # Отправленные работы
    submissions_data = [
        (1, 1, 4, 'def calc(): return 2+2', 85, 'Хорошо', 'checked'),
        (2, 1, 5, 'print("Hello")', 60, 'Можно лучше', 'checked'),
        (3, 3, 4, '<form>...</form>', 90, 'Отлично', 'checked'),
        (4, 4, 6, 'def merge(): pass', None, '', 'sent'),
    ]
    for s in submissions_data:
        db._execute("INSERT INTO submissions (id_submission, id_homework, id_student, answer_text, grade, comment, status) VALUES (%s,%s,%s,%s,%s,%s,%s)", s)
    
    # Материалы
    materials_data = [
        (1, 1, 'Слайды', 'http://files/slides.pdf'),
        (2, 3, 'Макет', 'http://files/layout.zip'),
    ]
    for m in materials_data:
        db._execute("INSERT INTO materials (id_material, id_lesson, title, file_link) VALUES (%s,%s,%s,%s)", m)
    
    # Вопросы и ответы
    questions_data = [
        (1, 4, 1, 'Как установить Python?', '2025-05-01'),
        (2, 5, 1, 'Что такое рекурсия?', '2025-05-10'),
        (3, 6, 2, 'Как сделать адаптив?', '2025-05-12'),
    ]
    for q in questions_data:
        db._execute("INSERT INTO questions (id_question, id_student, id_course, question_text, asked_date) VALUES (%s,%s,%s,%s,%s)", q)
    
    db._execute("INSERT INTO answers (id_answer, id_question, answer_text, answered_date) VALUES (1, 1, 'Скачайте с python.org', CURRENT_DATE)")
    
    db.conn.commit()
    # Возвращаем фасад, но автокоммит оставляем выключенным – тесты сами будут коммитить или откатывать
    yield db
    # После теста откатываем транзакцию (если тест сам не закоммитил) и закрываем соединение
    db.conn.rollback()
    db.conn.close()


# ----------------------------------------------------------------------
# Тесты (те же, что и раньше, но теперь на реальной БД)
# ----------------------------------------------------------------------

def test_get_available_courses(facade):
    courses = facade.get_available_courses(4)
    assert len(courses) == 1
    assert courses[0][0] == 3

def test_get_available_courses_no_courses(facade):
    courses = facade.get_available_courses(6)
    assert len(courses) == 1
    assert courses[0][0] == 2

def test_enroll_student_success(facade):
    result = facade.enroll_student(8, 1)
    assert result == True
    cur = facade._execute("SELECT status FROM enrollments WHERE id_student=8 AND id_course=1")
    row = cur.fetchone()
    assert row[0] == 'Создана'

def test_enroll_student_already_enrolled(facade):
    result = facade.enroll_student(4, 1)
    assert result == False

def test_get_my_courses(facade):
    courses = facade.get_my_courses(4)
    assert len(courses) == 2
    titles = [c[1] for c in courses]
    assert 'Python для начинающих' in titles

def test_get_homeworks_for_course(facade):
    hws = facade.get_homeworks_for_course(4, 1)
    assert len(hws) == 1
    assert hws[0][0] == 2

def test_submit_homework(facade):
    result = facade.submit_homework(4, 2, "Мой ответ")
    assert result == True
    cur = facade._execute("SELECT status FROM submissions WHERE id_homework=2 AND id_student=4")
    row = cur.fetchone()
    assert row[0] == 'sent'

def test_get_my_grades(facade):
    grades = facade.get_my_grades(4)
    assert len(grades) == 1
    assert grades[0][2] == 85

def test_get_materials_for_course(facade):
    mats = facade.get_materials_for_course(1)
    assert len(mats) == 1

def test_ask_question(facade):
    result = facade.ask_question(4, 2, "Что такое flexbox?")
    assert result == True
    cur = facade._execute("SELECT question_text FROM questions WHERE id_student=4 AND id_course=2 ORDER BY id_question DESC LIMIT 1")
    row = cur.fetchone()
    assert row[0] == "Что такое flexbox?"

def test_get_my_courses_teacher(facade):
    courses = facade.get_my_courses_teacher(2)
    assert len(courses) == 2

def test_create_course(facade):
    result = facade.create_course(2, "Новый курс", "Описание")
    assert result == True
    cur = facade._execute("SELECT title, id_teacher FROM courses WHERE title='Новый курс'")
    row = cur.fetchone()
    assert row[1] == 2

def test_schedule_lesson(facade):
    facade.schedule_lesson(1, "Тестовое занятие", "2025-12-01 10:00:00")
    cur = facade._execute("SELECT topic FROM lessons WHERE topic='Тестовое занятие'")
    assert cur.fetchone() is not None

def test_assign_homework(facade):
    facade.assign_homework(1, "Сложное ДЗ", "2025-12-31")
    cur = facade._execute("SELECT description FROM homeworks WHERE id_lesson=1 ORDER BY id_homework DESC LIMIT 1")
    assert cur.fetchone()[0] == "Сложное ДЗ"

def test_get_pending_submissions(facade):
    pending = facade.get_pending_submissions(1)
    assert len(pending) == 0
    pending2 = facade.get_pending_submissions(3)
    assert len(pending2) == 1

def test_grade_submission(facade):
    facade.grade_submission(4, 75, "Хорошо")
    cur = facade._execute("SELECT grade, status FROM submissions WHERE id_submission=4")
    row = cur.fetchone()
    assert row[0] == 75
    assert row[1] == 'checked'

def test_upload_material(facade):
    facade.upload_material(2, "Доп. материал", "http://link")
    cur = facade._execute("SELECT title FROM materials WHERE id_lesson=2")
    assert cur.fetchone()[0] == "Доп. материал"

def test_get_questions_for_teacher(facade):
    questions = facade.get_questions_for_teacher(2)
    assert len(questions) == 2  # только неотвеченные (id2)

def test_answer_question(facade):
    facade.answer_question(2, "Рекурсия – это...")
    cur = facade._execute("SELECT answer_text FROM answers WHERE id_question=2")
    assert cur.fetchone()[0] == "Рекурсия – это..."

def test_remove_student_from_course(facade):
    result = facade.remove_student_from_course(4, 1)
    assert result == True
    cur = facade._execute("SELECT 1 FROM enrollments WHERE id_student=4 AND id_course=1")
    assert cur.fetchone() is None

def test_remove_student_not_enrolled(facade):
    result = facade.remove_student_from_course(8, 1)
    assert result == False

def test_get_all_courses_with_details(facade):
    courses = facade.get_all_courses_with_details()
    assert len(courses) == 3
    # Проверяем данные для курса 1
    for c in courses:
        if c[0] == 1:
            assert c[2] == 'Anna Teacher'
            assert c[3] == 3

def test_assign_teacher_to_course(facade):
    facade.assign_teacher_to_course(1, 3)
    cur = facade._execute("SELECT id_teacher FROM courses WHERE id_course=1")
    assert cur.fetchone()[0] == 3

def test_remove_teacher_from_course(facade):
    facade.remove_teacher_from_course(1)
    cur = facade._execute("SELECT id_teacher FROM courses WHERE id_course=1")
    assert cur.fetchone()[0] is None

def test_remove_teacher_from_course_no_teacher(facade):
    facade.remove_teacher_from_course(1)  # удаляем
    result = facade.remove_teacher_from_course(1)
    assert result == False

def test_assign_teacher_to_course_invalid_teacher(facade):
    with pytest.raises(Exception):  # Нарушение внешнего ключа или логики
        facade.assign_teacher_to_course(1, 99)