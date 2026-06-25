# insert_synthetic_data.py
# Заполнение базы данных тестовыми (синтетическими) данными

import psycopg2
import hashlib
from datetime import datetime, timedelta
from config import DB_CONFIG

def hash_password(pwd):
    return hashlib.md5(pwd.encode()).hexdigest()

def insert_data():
    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = True
    cur = conn.cursor()
    
    # Очистка таблиц (для повторного запуска)
    cur.execute("TRUNCATE TABLE answers, questions, submissions, materials, homeworks, lessons, enrollments, courses, users RESTART IDENTITY CASCADE;")
    
    # 1. Пользователи
    users = [
        ('admin1', 'Иванов Иван Иванович', 'admin@ladder.com', hash_password('admin123'), 'admin'),
        ('teacher1', 'Петрова Анна Сергеевна', 'anna@ladder.com', hash_password('teacher123'), 'teacher'),
        ('teacher2', 'Сидоров Дмитрий Викторович', 'dmitry@ladder.com', hash_password('teacher123'), 'teacher'),
        ('student1', 'Козлов Егор Денисович', 'egor@mail.ru', hash_password('stud123'), 'student'),
        ('student2', 'Смирнова Ольга Павловна', 'olga@mail.ru', hash_password('stud123'), 'student'),
        ('student3', 'Николаев Артём Игоревич', 'artem@mail.ru', hash_password('stud123'), 'student'),
        ('student4', 'Васильева Мария Алексеевна', 'maria@mail.ru', hash_password('stud123'), 'student'),
        ('student5', 'Павлов Денис Владимирович', 'denis@mail.ru', hash_password('stud123'), 'student'),
    ]
    for login, full_name, email, pwd_hash, role in users:
        cur.execute("""
            INSERT INTO users (login, full_name, email, password_hash, role)
            VALUES (%s, %s, %s, %s, %s)
        """, (login, full_name, email, pwd_hash, role))
    
    # 2. Курсы
    courses = [
        ('Python для начинающих', 'Основы Python, циклы, функции', 2),   # teacher2
        ('Веб-дизайн', 'HTML, CSS, адаптивная верстка', 3),               # teacher3 (id=3)
        ('Алгоритмы и структуры данных', 'Сортировки, деревья, графы', 2),
    ]
    # Преподаватели имеют id 2 и 3
    for title, desc, teacher_id in courses:
        cur.execute("""
            INSERT INTO courses (title, description, id_teacher)
            VALUES (%s, %s, %s)
        """, (title, desc, teacher_id))
    
    # 3. Заявки на курсы (enrollments)
    # Студенты id: 4,5,6,7,8
    # Курсы id: 1,2,3
    enrollments = [
        (4, 1, 'Принята'), (5, 1, 'В процессе'), (6, 1, 'Создана'),
        (4, 2, 'Принята'), (7, 2, 'Завершена'), (8, 2, 'Принята'),
        (5, 3, 'Создана'), (6, 3, 'Принята'),
    ]
    for student_id, course_id, status in enrollments:
        cur.execute("""
            INSERT INTO enrollments (id_student, id_course, status, enrollment_date)
            VALUES (%s, %s, %s, CURRENT_DATE)
        """, (student_id, course_id, status))
    
    # 4. Занятия
    lessons = [
        (1, 'Введение в Python', datetime(2025,5,10,18,0,0)),
        (1, 'Условные операторы и циклы', datetime(2025,5,17,18,0,0)),
        (2, 'Основы HTML', datetime(2025,5,12,19,0,0)),
        (3, 'Асимптотическая сложность', datetime(2025,5,15,17,0,0)),
    ]
    for course_id, topic, date in lessons:
        cur.execute("""
            INSERT INTO lessons (id_course, topic, lesson_date)
            VALUES (%s, %s, %s)
        """, (course_id, topic, date))
    
    # 5. Домашние задания
    homeworks = [
        (1, 'Написать программу "Калькулятор"', datetime(2025,5,20).date()),
        (2, 'Сверстать форму регистрации', datetime(2025,5,25).date()),
        (3, 'Реализовать сортировку слиянием', datetime(2025,6,1).date()),
    ]
    for lesson_id, desc, deadline in homeworks:
        cur.execute("""
            INSERT INTO homeworks (id_lesson, description, deadline)
            VALUES (%s, %s, %s)
        """, (lesson_id, desc, deadline))
    
    # 6. Отправленные работы (submissions)
    submissions = [
        (1, 4, 'def calc(): return a+b', 85, 'Хорошо', 'checked'),
        (1, 5, 'print("Hello")', 60, 'Можно лучше', 'checked'),
        (2, 4, '<form>...</form>', 90, 'Отлично', 'checked'),
        (3, 6, 'def merge_sort(arr): ...', None, '', 'sent'),
    ]
    for hw_id, stud_id, answer, grade, comment, status in submissions:
        cur.execute("""
            INSERT INTO submissions (id_homework, id_student, answer_text, grade, comment, status)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (hw_id, stud_id, answer, grade, comment, status))
    
    # 7. Материалы
    materials = [
        (1, 'Слайды лекции 1', 'http://files.ladder.com/python_lesson1.pdf'),
        (2, 'Макет формы', 'http://files.ladder.com/form_layout.zip'),
    ]
    for lesson_id, title, link in materials:
        cur.execute("""
            INSERT INTO materials (id_lesson, title, file_link)
            VALUES (%s, %s, %s)
        """, (lesson_id, title, link))
    
    # 8. Вопросы и ответы
    questions = [
        (4, 1, 'Как установить Python?', datetime(2025,5,5).date()),
        (5, 1, 'Что такое рекурсия?', datetime(2025,5,12).date()),
    ]
    for stud_id, course_id, text, date in questions:
        cur.execute("""
            INSERT INTO questions (id_student, id_course, question_text, asked_date)
            VALUES (%s, %s, %s, %s)
        """, (stud_id, course_id, text, date))
    
    # Ответы (только на первый вопрос)
    cur.execute("""
        INSERT INTO answers (id_question, answer_text, answered_date)
        VALUES (1, 'Скачайте установщик с python.org', CURRENT_DATE)
    """)
    
    cur.close()
    conn.close()
    print("Синтетические данные успешно добавлены.")

if __name__ == "__main__":
    insert_data()