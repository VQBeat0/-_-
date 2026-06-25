# generate_report.py
# Скрипт для построения статистических графиков на основе данных из БД

import matplotlib.pyplot as plt
import psycopg2
from config import DB_CONFIG

conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()

# Рисунок 3.2 – Распределение учеников по курсам
cur.execute("""
    SELECT c.title, COUNT(e.id_enrollment) AS student_count
    FROM courses c
    LEFT JOIN enrollments e ON c.id_course = e.id_course
    GROUP BY c.id_course
    ORDER BY student_count DESC
""")
data = cur.fetchall()
titles = [row[0] for row in data]
counts = [row[1] for row in data]

plt.figure(figsize=(10,6))
plt.barh(titles, counts, color='skyblue')
plt.xlabel('Количество учеников')
plt.title('Распределение учеников по курсам')
plt.tight_layout()
plt.savefig('distribution.png')
plt.show()

# Рисунок 3.3 – Доля выполненных домашних заданий по курсам
cur.execute("""
    SELECT c.title,
           COUNT(DISTINCT s.id_submission) FILTER (WHERE s.status = 'checked') AS completed,
           COUNT(DISTINCT s.id_submission) AS total
    FROM courses c
    JOIN lessons l ON c.id_course = l.id_course
    JOIN homeworks h ON l.id_lesson = h.id_lesson
    LEFT JOIN submissions s ON h.id_homework = s.id_homework
    GROUP BY c.id_course
""")
data = cur.fetchall()
labels = [row[0] for row in data]
completed = [row[1] for row in data]
total = [row[2] for row in data]
# Построим круговую диаграмму для первого курса (пример)
if data:
    first_course = data[0]
    plt.figure(figsize=(6,6))
    plt.pie([first_course[1], first_course[2] - first_course[1]], labels=['Выполнено', 'Не выполнено'], autopct='%1.1f%%')
    plt.title(f'Доля выполненных ДЗ по курсу "{first_course[0]}"')
    plt.savefig('homework_ratio.png')
    plt.show()

# Рисунок 3.4 – Динамика отправки домашних заданий по дням
cur.execute("""
    SELECT DATE(asked_date) AS day, COUNT(*) AS cnt
    FROM questions
    GROUP BY day
    ORDER BY day
""")
questions_by_day = cur.fetchall()
if questions_by_day:
    days = [row[0] for row in questions_by_day]
    counts_q = [row[1] for row in questions_by_day]
    plt.figure(figsize=(10,5))
    plt.plot(days, counts_q, marker='o', linestyle='-', color='green')
    plt.xlabel('Дата')
    plt.ylabel('Количество вопросов')
    plt.title('Динамика поступления вопросов от учеников')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig('questions_dynamics.png')
    plt.show()
else:
    print("Недостаточно данных для построения графика динамики.")

cur.close()
conn.close()
print("Графики сгенерированы.")