# init_db.py
# Создание таблиц базы данных (схема)

import psycopg2
from config import DB_CONFIG

def create_tables():
    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = True
    cur = conn.cursor()
    
    # Создание типа ENUM для статуса заявки
    cur.execute("DROP TYPE IF EXISTS enrollment_status CASCADE;")
    cur.execute("CREATE TYPE enrollment_status AS ENUM ('Создана', 'Принята', 'В процессе', 'Завершена');")
    
    # Таблица пользователей
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id_user SERIAL PRIMARY KEY,
            login VARCHAR(50) UNIQUE NOT NULL,
            full_name VARCHAR(100) NOT NULL,
            email VARCHAR(100) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) CHECK (role IN ('admin', 'teacher', 'student'))
        );
    """)
    
    # Таблица курсов
    cur.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id_course SERIAL PRIMARY KEY,
            title VARCHAR(100) NOT NULL,
            description TEXT,
            id_teacher INTEGER REFERENCES users(id_user) ON DELETE SET NULL
        );
    """)
    
    # Таблица заявок на курсы (enrollments)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS enrollments (
            id_enrollment SERIAL PRIMARY KEY,
            id_student INTEGER REFERENCES users(id_user) ON DELETE CASCADE,
            id_course INTEGER REFERENCES courses(id_course) ON DELETE CASCADE,
            enrollment_date DATE DEFAULT CURRENT_DATE,
            status enrollment_status DEFAULT 'Создана',
            UNIQUE(id_student, id_course)
        );
    """)
    
    # Таблица занятий
    cur.execute("""
        CREATE TABLE IF NOT EXISTS lessons (
            id_lesson SERIAL PRIMARY KEY,
            id_course INTEGER REFERENCES courses(id_course) ON DELETE CASCADE,
            topic VARCHAR(200) NOT NULL,
            lesson_date TIMESTAMP NOT NULL
        );
    """)
    
    # Таблица домашних заданий
    cur.execute("""
        CREATE TABLE IF NOT EXISTS homeworks (
            id_homework SERIAL PRIMARY KEY,
            id_lesson INTEGER REFERENCES lessons(id_lesson) ON DELETE CASCADE,
            description TEXT NOT NULL,
            deadline DATE NOT NULL
        );
    """)
    
    # Таблица отправленных работ (submissions)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS submissions (
            id_submission SERIAL PRIMARY KEY,
            id_homework INTEGER REFERENCES homeworks(id_homework) ON DELETE CASCADE,
            id_student INTEGER REFERENCES users(id_user) ON DELETE CASCADE,
            answer_text TEXT NOT NULL,
            grade INTEGER,
            comment TEXT,
            status VARCHAR(20) DEFAULT 'sent' CHECK (status IN ('sent', 'checked'))
        );
    """)
    
    # Таблица материалов
    cur.execute("""
        CREATE TABLE IF NOT EXISTS materials (
            id_material SERIAL PRIMARY KEY,
            id_lesson INTEGER REFERENCES lessons(id_lesson) ON DELETE CASCADE,
            title VARCHAR(200) NOT NULL,
            file_link TEXT NOT NULL
        );
    """)
    
    # Таблица вопросов
    cur.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id_question SERIAL PRIMARY KEY,
            id_student INTEGER REFERENCES users(id_user) ON DELETE CASCADE,
            id_course INTEGER REFERENCES courses(id_course) ON DELETE CASCADE,
            question_text TEXT NOT NULL,
            asked_date DATE DEFAULT CURRENT_DATE
        );
    """)
    
    # Таблица ответов
    cur.execute("""
        CREATE TABLE IF NOT EXISTS answers (
            id_answer SERIAL PRIMARY KEY,
            id_question INTEGER REFERENCES questions(id_question) ON DELETE CASCADE,
            answer_text TEXT NOT NULL,
            answered_date DATE DEFAULT CURRENT_DATE
        );
    """)
    
    cur.close()
    conn.close()
    print("Таблицы успешно созданы.")

if __name__ == "__main__":
    create_tables()