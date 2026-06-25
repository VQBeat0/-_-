# facade.py
# Полный класс-фасад для работы с базой данных PostgreSQL
# Содержит все методы, необходимые для реализации прецедентов системы

import psycopg2
from psycopg2 import sql

class FacadeDatabase:
    def __init__(self, config):
        """
        config: словарь с параметрами подключения к БД:
                host, port, database, user, password
        """
        self.config = config
        self.conn = None
        self._connect()
    
    def _connect(self):
        """Устанавливает соединение с БД, если оно не активно."""
        try:
            if self.conn is None or self.conn.closed:
                self.conn = psycopg2.connect(**self.config)
                self.conn.autocommit = True
        except Exception as e:
            print(f"Ошибка подключения к БД: {e}")
            raise
    
    def _ensure_connection(self):
        """Проверяет соединение и переподключается при необходимости."""
        try:
            if self.conn is None or self.conn.closed:
                self._connect()
            else:
                # Проверка, живо ли соединение (простой запрос)
                with self.conn.cursor() as cur:
                    cur.execute("SELECT 1")
        except Exception:
            self._connect()
    
    def _execute(self, query, params=None):
        """
        Выполняет SQL-запрос и возвращает курсор.
        При ошибке соединения пытается переподключиться один раз.
        """
        try:
            self._ensure_connection()
            cur = self.conn.cursor()
            cur.execute(query, params)
            return cur
        except psycopg2.OperationalError as e:
            # Пробуем переподключиться и выполнить ещё раз
            self._connect()
            cur = self.conn.cursor()
            cur.execute(query, params)
            return cur
    
    # ========== ОБЩИЕ ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ==========
    def get_user_role(self, user_id):
        """Возвращает роль пользователя по его ID."""
        cur = self._execute("SELECT role FROM users WHERE id_user = %s", (user_id,))
        row = cur.fetchone()
        return row[0] if row else None
    
    def get_user_by_login(self, login):
        """Возвращает данные пользователя по логину (id, full_name, role, password_hash)."""
        cur = self._execute("SELECT id_user, full_name, role, password_hash FROM users WHERE login = %s", (login,))
        return cur.fetchone()
    
    # ========== МЕТОДЫ ДЛЯ УЧЕНИКА (STUDENT) ==========
    def get_available_courses(self, student_id):
        """
        Возвращает список курсов, на которые студент ещё не записан.
        Каждый курс: (id_course, title, description, teacher_name)
        """
        query = """
            SELECT c.id_course, c.title, c.description, u.full_name AS teacher_name
            FROM courses c
            LEFT JOIN users u ON c.id_teacher = u.id_user
            WHERE c.id_course NOT IN (
                SELECT id_course FROM enrollments WHERE id_student = %s
            )
        """
        cur = self._execute(query, (student_id,))
        return cur.fetchall()
    
    def enroll_student(self, student_id, course_id):
        """
        Создаёт заявку на курс со статусом 'Создана'.
        Возвращает True, если заявка успешно создана, False – если уже есть запись.
        """
        # Проверяем, нет ли уже заявки
        cur = self._execute(
            "SELECT 1 FROM enrollments WHERE id_student = %s AND id_course = %s",
            (student_id, course_id)
        )
        if cur.fetchone():
            return False
        # Вставляем новую заявку
        self._execute("""
            INSERT INTO enrollments (id_student, id_course, status, enrollment_date)
            VALUES (%s, %s, 'Создана', CURRENT_DATE)
        """, (student_id, course_id))
        return True
    
    def get_my_courses(self, student_id):
        """
        Возвращает курсы, на которые студент записан (статус не 'Завершена').
        Каждый курс: (id_course, title, status)
        """
        cur = self._execute("""
            SELECT c.id_course, c.title, e.status
            FROM enrollments e
            JOIN courses c ON e.id_course = c.id_course
            WHERE e.id_student = %s AND e.status != 'Завершена'
        """, (student_id,))
        return cur.fetchall()
    
    def get_lessons_for_course(self, course_id):
        """Возвращает занятия курса: (id_lesson, topic, lesson_date)"""
        cur = self._execute("""
            SELECT id_lesson, topic, lesson_date
            FROM lessons
            WHERE id_course = %s
            ORDER BY lesson_date
        """, (course_id,))
        return cur.fetchall()
    
    def get_homeworks_for_course(self, student_id, course_id):
        """
        Возвращает домашние задания курса, которые студент ещё не сдал
        (нет отправленной работы со статусом 'sent' или 'checked') и дедлайн не истёк.
        Каждое задание: (id_homework, topic, description, deadline)
        """
        cur = self._execute("""
            SELECT h.id_homework, l.topic, h.description, h.deadline
            FROM homeworks h
            JOIN lessons l ON h.id_lesson = l.id_lesson
            WHERE l.id_course = %s
              AND h.id_homework NOT IN (
                  SELECT id_homework FROM submissions
                  WHERE id_student = %s AND status IN ('sent', 'checked')
              )
              AND h.deadline >= CURRENT_DATE
        """, (course_id, student_id))
        return cur.fetchall()
    
    def submit_homework(self, student_id, homework_id, answer_text):
        """Сохраняет ответ студента на домашнее задание. Статус 'sent'."""
        self._execute("""
            INSERT INTO submissions (id_homework, id_student, answer_text, status)
            VALUES (%s, %s, %s, 'sent')
        """, (homework_id, student_id, answer_text))
        return True
    
    def get_my_grades(self, student_id):
        """
        Возвращает проверенные работы с оценками:
        (course_title, homework_description, grade, comment)
        """
        cur = self._execute("""
            SELECT c.title, h.description, s.grade, s.comment
            FROM submissions s
            JOIN homeworks h ON s.id_homework = h.id_homework
            JOIN lessons l ON h.id_lesson = l.id_lesson
            JOIN courses c ON l.id_course = c.id_course
            WHERE s.id_student = %s AND s.grade IS NOT NULL
        """, (student_id,))
        return cur.fetchall()
    
    def get_materials_for_course(self, course_id):
        """
        Возвращает материалы курса: (title, file_link, lesson_topic)
        """
        cur = self._execute("""
            SELECT m.title, m.file_link, l.topic
            FROM materials m
            JOIN lessons l ON m.id_lesson = l.id_lesson
            WHERE l.id_course = %s
        """, (course_id,))
        return cur.fetchall()
    
    def ask_question(self, student_id, course_id, question_text):
        """Сохраняет вопрос студента."""
        self._execute("""
            INSERT INTO questions (id_student, id_course, question_text, asked_date)
            VALUES (%s, %s, %s, CURRENT_DATE)
        """, (student_id, course_id, question_text))
        return True
    
    def get_my_questions_with_answers(self, student_id):
        """
        Возвращает вопросы студента и ответы на них:
        (course_title, question_text, asked_date, answer_text, answered_date)
        """
        cur = self._execute("""
            SELECT c.title, q.question_text, q.asked_date, a.answer_text, a.answered_date
            FROM questions q
            LEFT JOIN answers a ON q.id_question = a.id_question
            JOIN courses c ON q.id_course = c.id_course
            WHERE q.id_student = %s
            ORDER BY q.asked_date DESC
        """, (student_id,))
        return cur.fetchall()
    
    # ========== МЕТОДЫ ДЛЯ ПРЕПОДАВАТЕЛЯ (TEACHER) ==========
    def get_my_courses_teacher(self, teacher_id):
        """Возвращает курсы, которые ведёт преподаватель: (id_course, title, description)."""
        cur = self._execute("""
            SELECT id_course, title, description
            FROM courses
            WHERE id_teacher = %s
        """, (teacher_id,))
        return cur.fetchall()
    
    def create_course(self, teacher_id, title, description):
        """Создаёт новый курс, устанавливая текущего преподавателя как id_teacher."""
        self._execute("""
            INSERT INTO courses (title, description, id_teacher)
            VALUES (%s, %s, %s)
        """, (title, description, teacher_id))
        return True
    
    def schedule_lesson(self, course_id, topic, lesson_date):
        """
        Добавляет новое занятие.
        lesson_date: строка в формате 'YYYY-MM-DD HH:MM:SS' или объект datetime.
        """
        self._execute("""
            INSERT INTO lessons (id_course, topic, lesson_date)
            VALUES (%s, %s, %s)
        """, (course_id, topic, lesson_date))
        return True
    
    def assign_homework(self, lesson_id, description, deadline):
        """Создаёт домашнее задание для занятия."""
        self._execute("""
            INSERT INTO homeworks (id_lesson, description, deadline)
            VALUES (%s, %s, %s)
        """, (lesson_id, description, deadline))
        return True
    
    def get_pending_submissions(self, course_id):
        """
        Возвращает все отправленные, но ещё не проверенные работы по курсу.
        Каждая запись: (id_submission, student_full_name, answer_text, homework_description)
        """
        cur = self._execute("""
            SELECT s.id_submission, u.full_name, s.answer_text, h.description
            FROM submissions s
            JOIN users u ON s.id_student = u.id_user
            JOIN homeworks h ON s.id_homework = h.id_homework
            JOIN lessons l ON h.id_lesson = l.id_lesson
            WHERE l.id_course = %s AND s.status = 'sent'
        """, (course_id,))
        return cur.fetchall()
    
    def grade_submission(self, submission_id, grade, comment):
        """
        Выставляет оценку и комментарий, меняет статус на 'checked'.
        grade: целое число (0-100)
        """
        self._execute("""
            UPDATE submissions
            SET grade = %s, comment = %s, status = 'checked'
            WHERE id_submission = %s
        """, (grade, comment, submission_id))
        return True
    
    def upload_material(self, lesson_id, title, file_link):
        """Добавляет учебный материал к занятию."""
        self._execute("""
            INSERT INTO materials (id_lesson, title, file_link)
            VALUES (%s, %s, %s)
        """, (lesson_id, title, file_link))
        return True
    
    def get_questions_for_teacher(self, teacher_id):
        """
        Возвращает неотвеченные вопросы по курсам, которые ведёт преподаватель.
        Каждый вопрос: (id_question, student_full_name, question_text, course_title)
        """
        cur = self._execute("""
            SELECT q.id_question, u.full_name, q.question_text, c.title
            FROM questions q
            JOIN users u ON q.id_student = u.id_user
            JOIN courses c ON q.id_course = c.id_course
            WHERE c.id_teacher = %s
              AND NOT EXISTS (SELECT 1 FROM answers a WHERE a.id_question = q.id_question)
        """, (teacher_id,))
        return cur.fetchall()
    
    def answer_question(self, question_id, answer_text):
        """Сохраняет ответ на вопрос."""
        self._execute("""
            INSERT INTO answers (id_question, answer_text, answered_date)
            VALUES (%s, %s, CURRENT_DATE)
        """, (question_id, answer_text))
        return True
    
    def remove_student_from_course(self, student_id, course_id):
        """
        Удаляет запись студента на курс (исключает студента).
        Возвращает True, если запись существовала и удалена.
        """
        cur = self._execute("""
            DELETE FROM enrollments
            WHERE id_student = %s AND id_course = %s
        """, (student_id, course_id))
        return cur.rowcount > 0
    
    def get_students_of_course(self, course_id):
        """Возвращает список студентов, записанных на курс: (id_student, full_name, status)"""
        cur = self._execute("""
            SELECT u.id_user, u.full_name, e.status
            FROM enrollments e
            JOIN users u ON e.id_student = u.id_user
            WHERE e.id_course = %s
        """, (course_id,))
        return cur.fetchall()
    
    # ========== МЕТОДЫ ДЛЯ АДМИНИСТРАТОРА (ADMIN) ==========
    def get_all_courses_with_details(self):
        """
        Возвращает все курсы с количеством учеников и именем преподавателя.
        Каждая запись: (id_course, title, teacher_name, student_count)
        """
        cur = self._execute("""
            SELECT c.id_course, c.title, u.full_name AS teacher_name, COUNT(e.id_enrollment) AS student_count
            FROM courses c
            LEFT JOIN users u ON c.id_teacher = u.id_user
            LEFT JOIN enrollments e ON c.id_course = e.id_course
            GROUP BY c.id_course, u.full_name
            ORDER BY c.id_course
        """)
        return cur.fetchall()
    
    def assign_teacher_to_course(self, course_id, teacher_id):
        """Назначает преподавателя на курс (заменяет предыдущего)."""
        cur = self._execute("""
            UPDATE courses SET id_teacher = %s WHERE id_course = %s
        """, (teacher_id, course_id))
        return cur.rowcount > 0
    
    def remove_teacher_from_course(self, course_id):
        """Удаляет преподавателя с курса (устанавливает NULL)."""
        cur = self._execute("""
            UPDATE courses SET id_teacher = NULL WHERE id_course = %s
        """, (course_id,))
        return cur.rowcount > 0
    
    def get_all_users_by_role(self, role):
        """Возвращает список пользователей с указанной ролью (id, login, full_name)."""
        cur = self._execute("SELECT id_user, login, full_name FROM users WHERE role = %s", (role,))
        return cur.fetchall()
    
    def delete_course(self, course_id):
        """Удаляет курс (каскадно удалит связанные данные)."""
        cur = self._execute("DELETE FROM courses WHERE id_course = %s", (course_id,))
        return cur.rowcount > 0
    
    # ========== МЕТОДЫ ДЛЯ ОТЧЁТОВ И ГРАФИКОВ ==========
    def get_enrollment_statistics(self):
        """Возвращает статистику по курсам: (course_title, student_count)"""
        cur = self._execute("""
            SELECT c.title, COUNT(e.id_enrollment) AS student_count
            FROM courses c
            LEFT JOIN enrollments e ON c.id_course = e.id_course
            GROUP BY c.id_course
            ORDER BY student_count DESC
        """)
        return cur.fetchall()
    
    def get_homework_completion_stats(self):
        """
        Возвращает для каждого курса количество выполненных и всех отправленных работ.
        (course_title, completed_count, total_submitted)
        """
        cur = self._execute("""
            SELECT c.title,
                   COUNT(s.id_submission) FILTER (WHERE s.status = 'checked') AS completed,
                   COUNT(s.id_submission) AS total
            FROM courses c
            JOIN lessons l ON c.id_course = l.id_course
            JOIN homeworks h ON l.id_lesson = h.id_lesson
            LEFT JOIN submissions s ON h.id_homework = s.id_homework
            GROUP BY c.id_course
        """)
        return cur.fetchall()
    
    def get_question_dynamics(self):
        """Возвращает количество вопросов по дням: (date, count)."""
        cur = self._execute("""
            SELECT asked_date::DATE, COUNT(*)
            FROM questions
            GROUP BY asked_date::DATE
            ORDER BY asked_date::DATE
        """)
        return cur.fetchall()
    
    # ========== ЗАКРЫТИЕ СОЕДИНЕНИЯ ==========
    def close(self):
        """Закрывает соединение с БД."""
        if self.conn and not self.conn.closed:
            self.conn.close()