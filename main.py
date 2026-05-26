import json
import os
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk
from tkcalendar import DateEntry

DATA_FILE = "expenses.json"


class ExpenseTracker:

    def __init__(self, root):
        self.root = root
        self.root.title("Expense Tracker — Учет расходов")
        self.root.geometry("750x600")

        self.categories = [
            "Все категории",
            "Еда",
            "Транспорт",
            "Развлечения",
            "Жилье",
            "Другое",
        ]
        self.expenses = []

        self.setup_ui()
        self.load_data()
        self.refresh_table(self.expenses)

    def setup_ui(self):
        # --- Левая панель: Форма добавления ---
        form_frame = ttk.LabelFrame(self.root, text=" Добавить расход ", padding=10)
        form_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        ttk.Label(form_frame, text="Сумма:").pack(anchor=tk.W, pady=2)
        self.amount_entry = ttk.Entry(form_frame, width=20)
        self.amount_entry.pack(fill=tk.X, pady=5)

        ttk.Label(form_frame, text="Категория:").pack(anchor=tk.W, pady=2)
        # Исключаем "Все категории" из списка для добавления
        self.category_box = ttk.Combobox(
            form_frame, values=self.categories[1:], state="readonly"
        )
        self.category_box.pack(fill=tk.X, pady=5)
        self.category_box.current(0)

        ttk.Label(form_frame, text="Дата:").pack(anchor=tk.W, pady=2)
        self.date_entry = DateEntry(
            form_frame, width=12, background="darkblue", date_pattern="yyyy-mm-dd"
        )
        self.date_entry.pack(fill=tk.X, pady=5)

        add_btn = ttk.Button(
            form_frame, text="Добавить расход", command=self.add_expense
        )
        add_btn.pack(fill=tk.X, pady=15)

        # --- Правая панель: Фильтры, Таблица и Итоги ---
        right_frame = ttk.Frame(self.root, padding=10)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Блок фильтрации
        filter_frame = ttk.LabelFrame(right_frame, text=" Фильтры ", padding=10)
        filter_frame.pack(fill=tk.X, pady=5)

        ttk.Label(filter_frame, text="Категория:").grid(
            row=0, column=0, padx=5, pady=5, sticky=tk.W
        )
        self.filter_cat = ttk.Combobox(
            filter_frame, values=self.categories, state="readonly", width=15
        )
        self.filter_cat.grid(row=0, column=1, padx=5, pady=5)
        self.filter_cat.current(0)

        ttk.Label(filter_frame, text="С:").grid(row=0, column=2, padx=5, pady=5)
        self.filter_start_date = DateEntry(
            filter_frame, width=10, date_pattern="yyyy-mm-dd"
        )
        self.filter_start_date.grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(filter_frame, text="По:").grid(row=0, column=4, padx=5, pady=5)
        self.filter_end_date = DateEntry(
            filter_frame, width=10, date_pattern="yyyy-mm-dd"
        )
        self.filter_end_date.grid(row=0, column=5, padx=5, pady=5)

        filter_btn = ttk.Button(
            filter_frame, text="Применить", command=self.apply_filters
        )
        filter_btn.grid(row=1, column=0, columnspan=3, pady=10, sticky=tk.EW)

        reset_btn = ttk.Button(
            filter_frame, text="Сбросить", command=self.reset_filters
        )
        reset_btn.grid(row=1, column=3, columnspan=3, pady=10, sticky=tk.EW)

        # Таблица расходов
        self.tree = ttk.Treeview(
            right_frame, columns=("Дата", "Категория", "Сумма"), show="headings"
        )
        self.tree.heading("Дата", text="Дата", anchor=tk.W)
        self.tree.heading("Категория", text="Категория", anchor=tk.W)
        self.tree.heading("Сумма", text="Сумма (руб.)", anchor=tk.W)
        self.tree.pack(fill=tk.BOTH, expand=True, pady=5)

        # Общая сумма за период
        self.total_label = ttk.Label(
            right_frame,
            text="Итого за период: 0.00 руб.",
            font=("Arial", 12, "bold"),
        )
        self.total_label.pack(anchor=tk.E, pady=10)

    # --- Логика приложения ---

    def add_expense(self):
        amount_str = self.amount_entry.get().strip()

        # Валидация суммы (положительное число)
        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Ошибка ввода", "Сумма должна быть положительным числом!"
            )
            return

        # Валидация даты (DateEntry гарантирует формат, но добавим проверку)
        date_str = self.date_entry.get()
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror(
                "Ошибка ввода", "Некорректный формат даты (требуется YYYY-MM-DD)"
            )
            return

        category = self.category_box.get()

        # Создание записи
        expense = {"date": date_str, "category": category, "amount": amount}

        self.expenses.append(expense)
        self.save_data()
        self.reset_filters()  # Сбрасываем фильтры, чтобы увидеть новую запись
        self.amount_entry.delete(0, tk.END)

    def apply_filters(self):
        selected_cat = self.filter_cat.get()
        start_date_str = self.filter_start_date.get()
        end_date_str = self.filter_end_date.get()

        start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()

        if start_date > end_date:
            messagebox.showerror(
                "Ошибка фильтра", "Дата начала не может быть позже даты конца!"
            )
            return

        filtered_list = []
        for exp in self.expenses:
            exp_date = datetime.strptime(exp["date"], "%Y-%m-%d").date()

            # Фильтр по категории
            if selected_cat != "Все категории" and exp["category"] != selected_cat:
                continue

            # Фильтр по диапазону дат
            if not (start_date <= exp_date <= end_date):
                continue

            filtered_list.append(exp)

        self.refresh_table(filtered_list)

    def reset_filters(self):
        self.filter_cat.current(0)
        # Ставим текущую дату в фильтры по умолчанию
        self.filter_start_date.set_date(datetime.now())
        self.filter_end_date.set_date(datetime.now())
        self.refresh_table(self.expenses)

    def refresh_table(self, data_list):
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)

        total = 0.0
        # Сортируем расходы по дате (от новых к старым)
        sorted_data = sorted(
            data_list,
            key=lambda x: datetime.strptime(x["date"], "%Y-%m-%d"),
            reverse=True,
        )

        for exp in sorted_data:
            self.tree.insert(
                "", "end", values=(exp["date"], exp["category"], f"{exp['amount']:.2f}")
            )
            total += exp["amount"]

        # Обновление подсчета суммы за выбранный (отфильтрованный) период
        self.total_label.config(text=f"Итого за период: {total:.2f} руб.")

    # --- Работа с JSON ---

    def save_data(self):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(self.expenses, f, indent=4, ensure_ascii=False)

    def load_data(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    self.expenses = json.load(f)
            except json.JSONDecodeError:
                self.expenses = []
                messagebox.showwarning(
                    "Предупреждение",
                    "Файл данных поврежден. Создан новый список.",
                )


if __name__ == "__main__":
    root = tk.Tk()
    app = ExpenseTracker(root)
    root.mainloop()
