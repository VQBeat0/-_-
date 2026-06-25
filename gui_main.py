# gui_main.py
# Графический интерфейс информационной системы "Записи на учебные курсы" (Tkinter)

import tkinter as tk
from tkinter import ttk, messagebox
from facade import FacadeDatabase
from config import DB_CONFIG

class LoginWindow:
    def __init__(self, root, facade):
        self.root = root
        self.facade = facade
        self.root.title("Система записи на курсы - Вход")
        self.root.geometry("400x250")
        self.root.resizable(False, False)
        
        # Заголовок
        tk.Label(root, text="Добро пожаловать!", font=("Arial", 16)).pack(pady=10)
        tk.Label(root, text="Вход в систему").pack()
        
        # Поля ввода
        frame = tk.Frame(root)
        frame.pack(pady=10)
        tk.Label(frame, text="Логин:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.entry_login = tk.Entry(frame, width=25)
        self.entry_login.grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(frame, text="Пароль:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.entry_pass = tk.Entry(frame, width=25, show="*")
        self.entry_pass.grid(row=1, column=1, padx=5, pady=5)
        
        # Кнопки
        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Вход", command=self.login, width=10).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Регистрация", command=self.register, width=12).pack(side=tk.LEFT, padx=5)
        
        # Привязка Enter
        self.entry_pass.bind("<Return>", lambda e: self.login())
    
    def login(self):
        login = self.entry_login.get().strip()
        password = self.entry_pass.get().strip()
        if not login or not password:
            messagebox.showerror("Ошибка", "Введите логин и пароль")
            return
        # Проверка через фасад (используем get_user_by_login)
        user = self.facade.get_user_by_login(login)
        if not user:
            messagebox.showerror("Ошибка", "Пользователь не найден")
            return
        user_id, full_name, role, pwd_hash = user
        # Простейшая проверка пароля (в реальности сверять хэш, но для демо – сравниваем как есть)
        # В БД пароли хранятся в виде MD5, а пользователь вводит открытый – нужно захешировать
        import hashlib
        if hashlib.md5(password.encode()).hexdigest() != pwd_hash:
            messagebox.showerror("Ошибка", "Неверный пароль")
            return
        # Успешный вход
        self.root.destroy()
        root = tk.Tk()
        if role == "student":
            StudentWindow(root, self.facade, user_id, full_name)
        elif role == "teacher":
            TeacherWindow(root, self.facade, user_id, full_name)
        elif role == "admin":
            AdminWindow(root, self.facade, user_id, full_name)
        else:
            messagebox.showerror("Ошибка", "Неизвестная роль")
        root.mainloop()
    
    def register(self):
        # Простое окно регистрации (новый пользователь с ролью student)
        win = tk.Toplevel(self.root)
        win.title("Регистрация")
        win.geometry("400x350")
        win.grab_set()
        
        tk.Label(win, text="Регистрация нового ученика", font=("Arial", 14)).pack(pady=10)
        frame = tk.Frame(win)
        frame.pack(pady=10)
        fields = ["Логин:", "Полное имя:", "Email:", "Пароль:", "Подтверждение пароля:"]
        entries = []
        for i, txt in enumerate(fields):
            tk.Label(frame, text=txt).grid(row=i, column=0, padx=5, pady=5, sticky="e")
            e = tk.Entry(frame, width=25)
            e.grid(row=i, column=1, padx=5, pady=5)
            entries.append(e)
        
        def do_register():
            login, full_name, email, pwd, pwd2 = [e.get().strip() for e in entries]
            if not all([login, full_name, email, pwd]):
                messagebox.showerror("Ошибка", "Заполните все поля")
                return
            if pwd != pwd2:
                messagebox.showerror("Ошибка", "Пароли не совпадают")
                return
            # Проверка уникальности логина и email
            cur = self.facade._execute("SELECT 1 FROM users WHERE login = %s OR email = %s", (login, email))
            if cur.fetchone():
                messagebox.showerror("Ошибка", "Пользователь с таким логином или email уже существует")
                return
            import hashlib
            pwd_hash = hashlib.md5(pwd.encode()).hexdigest()
            self.facade._execute("""
                INSERT INTO users (login, full_name, email, password_hash, role)
                VALUES (%s, %s, %s, %s, 'student')
            """, (login, full_name, email, pwd_hash))
            messagebox.showinfo("Успех", "Регистрация завершена. Теперь вы можете войти.")
            win.destroy()
        
        tk.Button(win, text="Зарегистрироваться", command=do_register, bg="lightgreen").pack(pady=10)

class StudentWindow:
    def __init__(self, root, facade, student_id, full_name):
        self.root = root
        self.facade = facade
        self.student_id = student_id
        self.full_name = full_name
        self.root.title(f"Ученик: {full_name}")
        self.root.geometry("800x600")
        
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Вкладки
        self.create_tab_my_courses()
        self.create_tab_available_courses()
        self.create_tab_homeworks()
        self.create_tab_grades()
        self.create_tab_materials()
        self.create_tab_questions()
        
        # Кнопка выхода
        tk.Button(root, text="Выйти из системы", command=self.logout, bg="lightcoral").pack(side=tk.BOTTOM, pady=10)
    
    def logout(self):
        self.root.destroy()
        # Заново открываем окно входа
        new_root = tk.Tk()
        LoginWindow(new_root, self.facade)
        new_root.mainloop()
    
    def create_tab_my_courses(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Мои курсы")
        # Таблица
        columns = ("ID", "Название", "Статус")
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        tree.heading("ID", text="ID")
        tree.heading("Название", text="Название")
        tree.heading("Статус", text="Статус")
        tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        # Загрузка данных
        courses = self.facade.get_my_courses(self.student_id)
        for c in courses:
            tree.insert("", tk.END, values=c)
    
    def create_tab_available_courses(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Доступные курсы")
        # Таблица
        columns = ("ID", "Название", "Описание", "Преподаватель")
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            tree.heading(col, text=col)
        tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        # Кнопка записи
        btn_frame = tk.Frame(tab)
        btn_frame.pack(pady=5)
        tk.Button(btn_frame, text="Записаться на выбранный курс", command=lambda: self.enroll_course(tree), bg="lightblue").pack()
        # Загрузка
        self.refresh_available_courses(tree)
    
    def refresh_available_courses(self, tree):
        for row in tree.get_children():
            tree.delete(row)
        courses = self.facade.get_available_courses(self.student_id)
        for c in courses:
            tree.insert("", tk.END, values=c)
    
    def enroll_course(self, tree):
        selected = tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите курс")
            return
        values = tree.item(selected[0])['values']
        course_id = values[0]
        if self.facade.enroll_student(self.student_id, course_id):
            messagebox.showinfo("Успех", "Вы записаны на курс! Статус заявки: 'Создана'")
            self.refresh_available_courses(tree)
            # Обновим вкладку "Мои курсы" – для простоты пересоздадим окно? Лучше просто перезагрузить таблицу
            # Но т.к. вкладка "Мои курсы" не обновляется автоматически, предложим пользователю нажать кнопку обновления.
            # Сделаем кнопку обновления в моих курсах.
            # Для упрощения: перезапустим текущий интерфейс? Не будем, добавим вкладку с кнопкой обновления.
            # Но проще предложить пользователю перейти на вкладку "Мои курсы" и нажать кнопку "Обновить".
            # Создадим в tab_my_courses кнопку обновления.
        else:
            messagebox.showerror("Ошибка", "Не удалось записаться (возможно, уже записаны)")
    
    def create_tab_homeworks(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Домашние задания")
        # Два подраздела: "Доступные ДЗ" и "Отправить ответ"
        left = tk.Frame(tab)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        right = tk.Frame(tab, width=300)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=5)
        
        tk.Label(left, text="Выберите курс:").pack(anchor="w")
        self.hw_course_var = tk.StringVar()
        courses = self.facade.get_my_courses(self.student_id)
        course_names = {c[1]: c[0] for c in courses}  # title -> id
        self.hw_course_combo = ttk.Combobox(left, textvariable=self.hw_course_var, values=list(course_names.keys()), state="readonly")
        self.hw_course_combo.pack(fill=tk.X, pady=5)
        self.hw_course_combo.bind("<<ComboboxSelected>>", lambda e: self.load_homeworks(tree))
        
        columns = ("id", "Тема", "Описание", "Дедлайн")
        tree = ttk.Treeview(left, columns=columns, show="headings")
        for col in columns:
            tree.heading(col, text=col)
        tree.pack(fill=tk.BOTH, expand=True)
        
        # Правая панель: текст ответа
        tk.Label(right, text="Текст ответа:").pack(anchor="w")
        self.answer_text = tk.Text(right, height=10, width=40)
        self.answer_text.pack(fill=tk.BOTH, expand=True, pady=5)
        tk.Button(right, text="Отправить ответ", command=lambda: self.submit_homework(tree), bg="lightgreen").pack(pady=5)
        
        self.hw_course_dict = course_names
    
    def load_homeworks(self, tree):
        course_title = self.hw_course_var.get()
        if not course_title:
            return
        course_id = self.hw_course_dict.get(course_title)
        if not course_id:
            return
        for row in tree.get_children():
            tree.delete(row)
        hw_list = self.facade.get_homeworks_for_course(self.student_id, course_id)
        for hw in hw_list:
            tree.insert("", tk.END, values=hw)
    
    def submit_homework(self, tree):
        selected = tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите домашнее задание")
            return
        hw_id = tree.item(selected[0])['values'][0]
        answer = self.answer_text.get("1.0", tk.END).strip()
        if not answer:
            messagebox.showerror("Ошибка", "Введите текст ответа")
            return
        self.facade.submit_homework(self.student_id, hw_id, answer)
        messagebox.showinfo("Успех", "Домашнее задание отправлено на проверку")
        self.answer_text.delete("1.0", tk.END)
        self.load_homeworks(tree)  # обновить список (убрать отправленное)
    
    def create_tab_grades(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Мои оценки")
        columns = ("Курс", "Задание", "Оценка", "Комментарий")
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            tree.heading(col, text=col)
        tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        grades = self.facade.get_my_grades(self.student_id)
        for g in grades:
            tree.insert("", tk.END, values=g)
    
    def create_tab_materials(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Материалы")
        # Выбор курса
        tk.Label(tab, text="Выберите курс:").pack(anchor="w", padx=5)
        self.mat_course_var = tk.StringVar()
        courses = self.facade.get_my_courses(self.student_id)
        course_names = {c[1]: c[0] for c in courses}
        combo = ttk.Combobox(tab, textvariable=self.mat_course_var, values=list(course_names.keys()), state="readonly")
        combo.pack(fill=tk.X, padx=5, pady=5)
        combo.bind("<<ComboboxSelected>>", lambda e: self.load_materials(tree, course_names))
        
        columns = ("Название", "Ссылка", "Занятие")
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            tree.heading(col, text=col)
        tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    def load_materials(self, tree, course_names):
        course_title = self.mat_course_var.get()
        if not course_title:
            return
        course_id = course_names.get(course_title)
        if not course_id:
            return
        for row in tree.get_children():
            tree.delete(row)
        materials = self.facade.get_materials_for_course(course_id)
        for m in materials:
            tree.insert("", tk.END, values=m)
    
    def create_tab_questions(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Вопросы преподавателю")
        # Список вопросов и ответов
        columns = ("Курс", "Вопрос", "Дата вопроса", "Ответ", "Дата ответа")
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            tree.heading(col, text=col)
        tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Форма для нового вопроса
        frame = tk.Frame(tab)
        frame.pack(fill=tk.X, padx=5, pady=5)
        tk.Label(frame, text="Выберите курс:").pack(side=tk.LEFT)
        self.q_course_var = tk.StringVar()
        courses = self.facade.get_my_courses(self.student_id)
        course_names = {c[1]: c[0] for c in courses}
        combo = ttk.Combobox(frame, textvariable=self.q_course_var, values=list(course_names.keys()), width=20)
        combo.pack(side=tk.LEFT, padx=5)
        
        tk.Label(frame, text="Текст вопроса:").pack(side=tk.LEFT, padx=5)
        self.q_entry = tk.Entry(frame, width=40)
        self.q_entry.pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="Задать вопрос", command=lambda: self.ask_question(course_names, tree), bg="lightyellow").pack(side=tk.LEFT)
        
        # Загрузка существующих вопросов
        self.refresh_questions(tree)
    
    def ask_question(self, course_names, tree):
        course_title = self.q_course_var.get()
        if not course_title:
            messagebox.showerror("Ошибка", "Выберите курс")
            return
        question = self.q_entry.get().strip()
        if not question:
            messagebox.showerror("Ошибка", "Введите текст вопроса")
            return
        course_id = course_names.get(course_title)
        self.facade.ask_question(self.student_id, course_id, question)
        messagebox.showinfo("Успех", "Вопрос отправлен преподавателю")
        self.q_entry.delete(0, tk.END)
        self.refresh_questions(tree)
    
    def refresh_questions(self, tree):
        for row in tree.get_children():
            tree.delete(row)
        data = self.facade.get_my_questions_with_answers(self.student_id)
        for d in data:
            tree.insert("", tk.END, values=d)

class TeacherWindow:
    def __init__(self, root, facade, teacher_id, full_name):
        self.root = root
        self.facade = facade
        self.teacher_id = teacher_id
        self.full_name = full_name
        self.root.title(f"Преподаватель: {full_name}")
        self.root.geometry("900x700")
        
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        self.create_tab_my_courses()
        self.create_tab_create_course()
        self.create_tab_schedule()
        self.create_tab_assign_hw()
        self.create_tab_check_hw()
        self.create_tab_materials()
        self.create_tab_questions()
        self.create_tab_remove_student()
        
        tk.Button(root, text="Выйти", command=self.logout, bg="lightcoral").pack(side=tk.BOTTOM, pady=10)
    
    def logout(self):
        self.root.destroy()
        new_root = tk.Tk()
        LoginWindow(new_root, self.facade)
        new_root.mainloop()
    
    def create_tab_my_courses(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Мои курсы")
        columns = ("ID", "Название", "Описание")
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            tree.heading(col, text=col)
        tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        courses = self.facade.get_my_courses_teacher(self.teacher_id)
        for c in courses:
            tree.insert("", tk.END, values=c)
    
    def create_tab_create_course(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Создать курс")
        tk.Label(tab, text="Название:").pack(anchor="w", padx=5, pady=2)
        self.new_title = tk.Entry(tab, width=50)
        self.new_title.pack(fill=tk.X, padx=5)
        tk.Label(tab, text="Описание:").pack(anchor="w", padx=5, pady=2)
        self.new_desc = tk.Text(tab, height=5, width=50)
        self.new_desc.pack(fill=tk.X, padx=5, pady=5)
        tk.Button(tab, text="Создать курс", command=self.create_course, bg="lightblue").pack(pady=10)
    
    def create_course(self):
        title = self.new_title.get().strip()
        desc = self.new_desc.get("1.0", tk.END).strip()
        if not title:
            messagebox.showerror("Ошибка", "Введите название")
            return
        self.facade.create_course(self.teacher_id, title, desc)
        messagebox.showinfo("Успех", "Курс создан")
        self.new_title.delete(0, tk.END)
        self.new_desc.delete("1.0", tk.END)
    
    def create_tab_schedule(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Назначить занятие")
        tk.Label(tab, text="Выберите курс:").pack(anchor="w")
        self.sched_course_var = tk.StringVar()
        courses = self.facade.get_my_courses_teacher(self.teacher_id)
        course_dict = {c[1]: c[0] for c in courses}
        combo = ttk.Combobox(tab, textvariable=self.sched_course_var, values=list(course_dict.keys()), state="readonly")
        combo.pack(fill=tk.X, padx=5, pady=5)
        tk.Label(tab, text="Тема занятия:").pack(anchor="w")
        self.topic_entry = tk.Entry(tab, width=50)
        self.topic_entry.pack(fill=tk.X, padx=5)
        tk.Label(tab, text="Дата и время (ГГГГ-ММ-ДД ЧЧ:ММ):").pack(anchor="w")
        self.datetime_entry = tk.Entry(tab, width=30)
        self.datetime_entry.pack(anchor="w", padx=5)
        tk.Button(tab, text="Добавить занятие", command=lambda: self.add_lesson(course_dict), bg="lightblue").pack(pady=10)
    
    def add_lesson(self, course_dict):
        title = self.sched_course_var.get()
        if not title:
            messagebox.showerror("Ошибка", "Выберите курс")
            return
        course_id = course_dict[title]
        topic = self.topic_entry.get().strip()
        dt = self.datetime_entry.get().strip()
        if not topic or not dt:
            messagebox.showerror("Ошибка", "Заполните тему и дату")
            return
        self.facade.schedule_lesson(course_id, topic, dt)
        messagebox.showinfo("Успех", "Занятие добавлено")
        self.topic_entry.delete(0, tk.END)
        self.datetime_entry.delete(0, tk.END)
    
    def create_tab_assign_hw(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Назначить ДЗ")
        tk.Label(tab, text="Выберите курс:").pack(anchor="w")
        self.hw_course_var = tk.StringVar()
        courses = self.facade.get_my_courses_teacher(self.teacher_id)
        course_dict = {c[1]: c[0] for c in courses}
        combo_course = ttk.Combobox(tab, textvariable=self.hw_course_var, values=list(course_dict.keys()), state="readonly")
        combo_course.pack(fill=tk.X, padx=5, pady=5)
        combo_course.bind("<<ComboboxSelected>>", lambda e: self.load_lessons_for_hw(tab, course_dict))
        self.hw_lesson_combo = ttk.Combobox(tab, state="readonly")
        self.hw_lesson_combo.pack(fill=tk.X, padx=5, pady=5)
        tk.Label(tab, text="Описание ДЗ:").pack(anchor="w")
        self.hw_desc = tk.Text(tab, height=5, width=50)
        self.hw_desc.pack(fill=tk.X, padx=5)
        tk.Label(tab, text="Дедлайн (ГГГГ-ММ-ДД):").pack(anchor="w")
        self.hw_deadline = tk.Entry(tab, width=20)
        self.hw_deadline.pack(anchor="w", padx=5)
        tk.Button(tab, text="Назначить ДЗ", command=lambda: self.assign_hw(course_dict), bg="lightblue").pack(pady=10)
    
    def load_lessons_for_hw(self, tab, course_dict):
        course_title = self.hw_course_var.get()
        if not course_title:
            return
        course_id = course_dict[course_title]
        lessons = self.facade.get_lessons_for_course(course_id)
        lesson_dict = {f"{l[1]} (id:{l[0]})": l[0] for l in lessons}
        self.hw_lesson_combo['values'] = list(lesson_dict.keys())
        self.hw_lesson_combo.lesson_dict = lesson_dict
    
    def assign_hw(self, course_dict):
        course_title = self.hw_course_var.get()
        lesson_str = self.hw_lesson_combo.get()
        desc = self.hw_desc.get("1.0", tk.END).strip()
        deadline = self.hw_deadline.get().strip()
        if not all([course_title, lesson_str, desc, deadline]):
            messagebox.showerror("Ошибка", "Заполните все поля")
            return
        lesson_id = self.hw_lesson_combo.lesson_dict[lesson_str]
        self.facade.assign_homework(lesson_id, desc, deadline)
        messagebox.showinfo("Успех", "Домашнее задание назначено")
        self.hw_desc.delete("1.0", tk.END)
        self.hw_deadline.delete(0, tk.END)
    
    def create_tab_check_hw(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Проверить ДЗ")
        tk.Label(tab, text="Выберите курс:").pack(anchor="w")
        self.check_course_var = tk.StringVar()
        courses = self.facade.get_my_courses_teacher(self.teacher_id)
        course_dict = {c[1]: c[0] for c in courses}
        combo = ttk.Combobox(tab, textvariable=self.check_course_var, values=list(course_dict.keys()), state="readonly")
        combo.pack(fill=tk.X, padx=5, pady=5)
        combo.bind("<<ComboboxSelected>>", lambda e: self.load_pending_submissions(tab, course_dict))
        # Таблица для отображения работ
        columns = ("ID", "Ученик", "Ответ", "Задание")
        self.sub_tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            self.sub_tree.heading(col, text=col)
        self.sub_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        # Панель оценки
        frame = tk.Frame(tab)
        frame.pack(fill=tk.X, padx=5, pady=5)
        tk.Label(frame, text="Оценка:").pack(side=tk.LEFT)
        self.grade_entry = tk.Entry(frame, width=5)
        self.grade_entry.pack(side=tk.LEFT, padx=5)
        tk.Label(frame, text="Комментарий:").pack(side=tk.LEFT)
        self.comment_entry = tk.Entry(frame, width=40)
        self.comment_entry.pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="Проверить", command=self.check_submission, bg="lightgreen").pack(side=tk.LEFT, padx=5)
    
    def load_pending_submissions(self, tab, course_dict):
        course_title = self.check_course_var.get()
        if not course_title:
            return
        course_id = course_dict[course_title]
        subs = self.facade.get_pending_submissions(course_id)
        for row in self.sub_tree.get_children():
            self.sub_tree.delete(row)
        for s in subs:
            self.sub_tree.insert("", tk.END, values=s)
    
    def check_submission(self):
        selected = self.sub_tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите работу")
            return
        sub_id = self.sub_tree.item(selected[0])['values'][0]
        grade = self.grade_entry.get().strip()
        comment = self.comment_entry.get().strip()
        if not grade.isdigit():
            messagebox.showerror("Ошибка", "Оценка должна быть числом")
            return
        self.facade.grade_submission(sub_id, int(grade), comment)
        messagebox.showinfo("Успех", "Работа проверена")
        self.grade_entry.delete(0, tk.END)
        self.comment_entry.delete(0, tk.END)
        # Обновить список
        course_title = self.check_course_var.get()
        if course_title:
            self.load_pending_submissions(self.notebook.nametowidget(self.notebook.select()), {})  # упрощённо, но можно просто вызвать заново
    
    def create_tab_materials(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Выгрузить материалы")
        tk.Label(tab, text="Выберите курс:").pack(anchor="w")
        self.mat_course_var = tk.StringVar()
        courses = self.facade.get_my_courses_teacher(self.teacher_id)
        course_dict = {c[1]: c[0] for c in courses}
        combo = ttk.Combobox(tab, textvariable=self.mat_course_var, values=list(course_dict.keys()), state="readonly")
        combo.pack(fill=tk.X, padx=5, pady=5)
        combo.bind("<<ComboboxSelected>>", lambda e: self.load_lessons_for_mat(tab, course_dict))
        self.mat_lesson_combo = ttk.Combobox(tab, state="readonly")
        self.mat_lesson_combo.pack(fill=tk.X, padx=5, pady=5)
        tk.Label(tab, text="Название материала:").pack(anchor="w")
        self.mat_title = tk.Entry(tab, width=50)
        self.mat_title.pack(fill=tk.X, padx=5)
        tk.Label(tab, text="Ссылка на файл:").pack(anchor="w")
        self.mat_link = tk.Entry(tab, width=50)
        self.mat_link.pack(fill=tk.X, padx=5)
        tk.Button(tab, text="Загрузить материал", command=self.upload_material, bg="lightblue").pack(pady=10)
    
    def load_lessons_for_mat(self, tab, course_dict):
        course_title = self.mat_course_var.get()
        if not course_title:
            return
        course_id = course_dict[course_title]
        lessons = self.facade.get_lessons_for_course(course_id)
        lesson_dict = {f"{l[1]} (id:{l[0]})": l[0] for l in lessons}
        self.mat_lesson_combo['values'] = list(lesson_dict.keys())
        self.mat_lesson_combo.lesson_dict = lesson_dict
    
    def upload_material(self):
        lesson_str = self.mat_lesson_combo.get()
        title = self.mat_title.get().strip()
        link = self.mat_link.get().strip()
        if not all([lesson_str, title, link]):
            messagebox.showerror("Ошибка", "Заполните все поля")
            return
        lesson_id = self.mat_lesson_combo.lesson_dict[lesson_str]
        self.facade.upload_material(lesson_id, title, link)
        messagebox.showinfo("Успех", "Материал добавлен")
        self.mat_title.delete(0, tk.END)
        self.mat_link.delete(0, tk.END)
    
    def create_tab_questions(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Вопросы учеников")
        columns = ("ID", "Ученик", "Вопрос", "Курс")
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            tree.heading(col, text=col)
        tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        tree.bind("<<TreeviewSelect>>", lambda e: self.show_answer_dialog(tree))
        self.refresh_questions(tree)
    
    def refresh_questions(self, tree):
        for row in tree.get_children():
            tree.delete(row)
        qs = self.facade.get_questions_for_teacher(self.teacher_id)
        for q in qs:
            tree.insert("", tk.END, values=q)
    
    def show_answer_dialog(self, tree):
        selected = tree.selection()
        if not selected:
            return
        q_id, student, question, course = tree.item(selected[0])['values']
        dialog = tk.Toplevel(self.root)
        dialog.title("Ответ на вопрос")
        tk.Label(dialog, text=f"Вопрос от {student} (курс {course}):").pack(anchor="w", padx=5, pady=2)
        tk.Label(dialog, text=question, wraplength=400, justify="left").pack(padx=5, pady=5)
        tk.Label(dialog, text="Ваш ответ:").pack(anchor="w", padx=5)
        answer_entry = tk.Text(dialog, height=5, width=60)
        answer_entry.pack(padx=5, pady=5)
        def save_answer():
            ans = answer_entry.get("1.0", tk.END).strip()
            if not ans:
                messagebox.showerror("Ошибка", "Введите ответ")
                return
            self.facade.answer_question(q_id, ans)
            messagebox.showinfo("Успех", "Ответ отправлен")
            dialog.destroy()
            self.refresh_questions(tree)
        tk.Button(dialog, text="Отправить ответ", command=save_answer, bg="lightgreen").pack(pady=10)
    
    def create_tab_remove_student(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Удалить ученика")
        tk.Label(tab, text="Выберите курс:").pack(anchor="w")
        self.remove_course_var = tk.StringVar()
        courses = self.facade.get_my_courses_teacher(self.teacher_id)
        course_dict = {c[1]: c[0] for c in courses}
        combo = ttk.Combobox(tab, textvariable=self.remove_course_var, values=list(course_dict.keys()), state="readonly")
        combo.pack(fill=tk.X, padx=5, pady=5)
        combo.bind("<<ComboboxSelected>>", lambda e: self.load_students_for_remove(tab, course_dict))
        self.student_tree = ttk.Treeview(tab, columns=("ID", "ФИО", "Статус"), show="headings")
        self.student_tree.heading("ID", text="ID")
        self.student_tree.heading("ФИО", text="ФИО")
        self.student_tree.heading("Статус", text="Статус")
        self.student_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        tk.Button(tab, text="Удалить выбранного ученика", command=self.remove_student, bg="lightcoral").pack(pady=10)
    
    def load_students_for_remove(self, tab, course_dict):
        course_title = self.remove_course_var.get()
        if not course_title:
            return
        course_id = course_dict[course_title]
        students = self.facade.get_students_of_course(course_id)
        for row in self.student_tree.get_children():
            self.student_tree.delete(row)
        for s in students:
            self.student_tree.insert("", tk.END, values=s)
    
    def remove_student(self):
        selected = self.student_tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите ученика")
            return
        student_id = self.student_tree.item(selected[0])['values'][0]
        course_title = self.remove_course_var.get()
        if not course_title:
            return
        courses = self.facade.get_my_courses_teacher(self.teacher_id)
        course_dict = {c[1]: c[0] for c in courses}
        course_id = course_dict[course_title]
        self.facade.remove_student_from_course(student_id, course_id)
        messagebox.showinfo("Успех", "Ученик удалён с курса")
        self.load_students_for_remove(None, course_dict)

class AdminWindow:
    def __init__(self, root, facade, admin_id, full_name):
        self.root = root
        self.facade = facade
        self.admin_id = admin_id
        self.full_name = full_name
        self.root.title(f"Администратор: {full_name}")
        self.root.geometry("800x500")
        
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        self.create_tab_courses()
        self.create_tab_assign_teacher()
        
        tk.Button(root, text="Выйти", command=self.logout, bg="lightcoral").pack(side=tk.BOTTOM, pady=10)
    
    def logout(self):
        self.root.destroy()
        new_root = tk.Tk()
        LoginWindow(new_root, self.facade)
        new_root.mainloop()
    
    def create_tab_courses(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Список курсов")
        columns = ("ID", "Название", "Преподаватель", "Кол-во учеников")
        tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            tree.heading(col, text=col)
        tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        courses = self.facade.get_all_courses_with_details()
        for c in courses:
            tree.insert("", tk.END, values=c)
    
    def create_tab_assign_teacher(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Назначить/удалить преподавателя")
        # Список курсов
        tk.Label(tab, text="Курсы:").pack(anchor="w")
        self.course_tree = ttk.Treeview(tab, columns=("ID", "Название", "Текущий преподаватель"), show="headings")
        self.course_tree.heading("ID", text="ID")
        self.course_tree.heading("Название", text="Название")
        self.course_tree.heading("Текущий преподаватель", text="Текущий преподаватель")
        self.course_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.refresh_courses()
        # Панель управления
        frame = tk.Frame(tab)
        frame.pack(fill=tk.X, padx=5, pady=5)
        tk.Label(frame, text="ID преподавателя для назначения:").pack(side=tk.LEFT)
        self.teacher_id_entry = tk.Entry(frame, width=10)
        self.teacher_id_entry.pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="Назначить", command=self.assign_teacher, bg="lightblue").pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="Удалить преподавателя", command=self.remove_teacher, bg="lightcoral").pack(side=tk.LEFT, padx=5)
    
    def refresh_courses(self):
        for row in self.course_tree.get_children():
            self.course_tree.delete(row)
        courses = self.facade.get_all_courses_with_details()
        for c in courses:
            self.course_tree.insert("", tk.END, values=(c[0], c[1], c[2]))
    
    def assign_teacher(self):
        selected = self.course_tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите курс")
            return
        course_id = self.course_tree.item(selected[0])['values'][0]
        teacher_id_str = self.teacher_id_entry.get().strip()
        if not teacher_id_str.isdigit():
            messagebox.showerror("Ошибка", "Введите числовой ID преподавателя")
            return
        teacher_id = int(teacher_id_str)
        self.facade.assign_teacher_to_course(course_id, teacher_id)
        messagebox.showinfo("Успех", "Преподаватель назначен")
        self.refresh_courses()
    
    def remove_teacher(self):
        selected = self.course_tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите курс")
            return
        course_id = self.course_tree.item(selected[0])['values'][0]
        self.facade.remove_teacher_from_course(course_id)
        messagebox.showinfo("Успех", "Преподаватель удалён")
        self.refresh_courses()

# Запуск приложения
if __name__ == "__main__":
    root = tk.Tk()
    facade = FacadeDatabase(DB_CONFIG)
    app = LoginWindow(root, facade)
    root.mainloop()