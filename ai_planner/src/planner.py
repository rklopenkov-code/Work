"""
Локальный ИИ-ассистент планировщика дня
Работает полностью офлайн, все модели встроены в executable
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import json
import os
from datetime import datetime, timedelta
import threading
import re

# Простая эвристика для планирования (вместо тяжелой ML модели)
class SimplePlanner:
    def __init__(self):
        self.tasks = []
        
    def analyze_task(self, text):
        """Анализирует задачу и извлекает приоритет, время, категорию"""
        priority = "средний"
        duration = 30  # минут по умолчанию
        category = "общее"
        
        text_lower = text.lower()
        
        # Определение приоритета
        if any(word in text_lower for word in ["срочно", "важно", "критично", "приоритет"]):
            priority = "высокий"
        elif any(word in text_lower for word in ["не срочно", "потом", "когда будет время"]):
            priority = "низкий"
            
        # Определение времени выполнения
        time_patterns = [
            (r"(\d+)\s*(мин|минут|минуты)", lambda x: int(x)),
            (r"(\d+)\s*(час|часа|часов)", lambda x: int(x) * 60),
            (r"полтора\s*часа", lambda _: 90),
            (r"час", lambda _: 60),
            (r"полчаса", lambda _: 30),
        ]
        
        for pattern, converter in time_patterns:
            match = re.search(pattern, text_lower)
            if match:
                if match.group(1).isdigit():
                    duration = converter(match.group(1))
                else:
                    duration = converter(0)
                break
                
        # Определение категории
        categories = {
            "работа": ["работа", "отчет", "встреча", "звонок", "презентация", "проект"],
            "учеба": ["учеба", "курс", "лекция", "домашка", "экзамен", "чтение"],
            "здоровье": ["спорт", "тренировка", "врач", "прогулка", "йога", "бег"],
            "дом": ["уборка", "магазин", "готовка", "ремонт", "стирка"],
            "отдых": ["отдых", "фильм", "игра", "хобби", "прогулка", "друзья"],
        }
        
        for cat, keywords in categories.items():
            if any(keyword in text_lower for keyword in keywords):
                category = cat
                break
                
        return {
            "text": text,
            "priority": priority,
            "duration": duration,
            "category": category,
            "completed": False
        }
    
    def create_plan(self, tasks_text, start_hour=9, end_hour=18):
        """Создает план дня на основе списка задач"""
        lines = [line.strip() for line in tasks_text.split('\n') if line.strip()]
        
        if not lines:
            return "Пожалуйста, добавьте задачи для планирования."
        
        analyzed_tasks = [self.analyze_task(line) for line in lines]
        
        # Сортировка: сначала высокий приоритет, потом по длительности
        priority_order = {"высокий": 0, "средний": 1, "низкий": 2}
        analyzed_tasks.sort(key=lambda x: (priority_order[x["priority"]], -x["duration"]))
        
        # Создание расписания
        schedule = []
        current_time = datetime.now().replace(hour=start_hour, minute=0, second=0, microsecond=0)
        
        for task in analyzed_tasks:
            if current_time.hour >= end_hour:
                schedule.append(f"⚠️ Задача '{task['text']}' перенесена на завтра (не хватает времени сегодня)")
                continue
                
            start_str = current_time.strftime("%H:%M")
            end_time = current_time + timedelta(minutes=task["duration"])
            end_str = end_time.strftime("%H:%M")
            
            priority_icon = {"высокий": "🔴", "средний": "🟡", "низкий": "🟢"}[task["priority"]]
            category_icon = {
                "работа": "💼", "учеба": "📚", "здоровье": "💪", 
                "дом": "🏠", "общее": "📝", "отдых": "😌"
            }.get(task["category"], "📝")
            
            schedule.append(
                f"{start_str} - {end_str} | {priority_icon} {category_icon} {task['text']}\n"
                f"         Категория: {task['category']}, Приоритет: {task['priority']}\n"
            )
            
            # Добавляем перерыв 5 минут между задачами
            current_time = end_time + timedelta(minutes=5)
            
        # Добавляем итог
        schedule.append("\n" + "="*50)
        schedule.append("📊 ИТОГО ЗАДАЧ: " + str(len(analyzed_tasks)))
        total_time = sum(t["duration"] for t in analyzed_tasks)
        schedule.append(f"⏱️ ОБЩЕЕ ВРЕМЯ: {total_time // 60}ч {total_time % 60}мин")
        schedule.append("="*50)
        
        return "\n".join(schedule)


class AIPlannerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🤖 ИИ Планировщик Дня")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # Настройка стилей
        self.setup_styles()
        
        # Планировщик
        self.planner = SimplePlanner()
        
        # Создание интерфейса
        self.create_widgets()
        
        # Загрузка сохраненных задач
        self.load_tasks()
        
    def setup_styles(self):
        """Настройка стилей приложения"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Цветовая схема
        self.colors = {
            'bg': '#f0f0f0',
            'primary': '#4a90e2',
            'secondary': '#50c878',
            'accent': '#ff6b6b',
            'text': '#333333',
            'light': '#ffffff'
        }
        
        style.configure('TFrame', background=self.colors['bg'])
        style.configure('TLabel', background=self.colors['bg'], foreground=self.colors['text'])
        style.configure('Header.TLabel', font=('Arial', 16, 'bold'), foreground=self.colors['primary'])
        style.configure('TButton', font=('Arial', 10), padding=10)
        style.map('TButton', background=[('active', self.colors['primary'])])
        
    def create_widgets(self):
        """Создание элементов интерфейса"""
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Заголовок
        header_label = ttk.Label(main_frame, text="🤖 ИИ Планировщик Дня", style='Header.TLabel')
        header_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Левая панель - ввод задач
        left_frame = ttk.Frame(main_frame)
        left_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        
        ttk.Label(left_frame, text="📝 Ваши задачи:", font=('Arial', 12, 'bold')).grid(row=0, column=0, sticky=tk.W, pady=(0, 10))
        
        instruction_label = ttk.Label(left_frame, text="Введите список задач (каждая с новой строки).\nИИ автоматически определит приоритет,\nвремя выполнения и категорию.", 
                                     font=('Arial', 9), foreground='gray')
        instruction_label.grid(row=1, column=0, sticky=tk.W, pady=(0, 10))
        
        self.tasks_text = scrolledtext.ScrolledText(left_frame, wrap=tk.WORD, width=40, height=15, 
                                                   font=('Arial', 10), bg='white')
        self.tasks_text.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # Кнопки
        button_frame = ttk.Frame(left_frame)
        button_frame.grid(row=3, column=0, sticky=(tk.W, tk.E))
        
        plan_button = ttk.Button(button_frame, text="🚀 Создать план", command=self.create_plan)
        plan_button.grid(row=0, column=0, padx=(0, 5))
        
        clear_button = ttk.Button(button_frame, text="🗑️ Очистить", command=self.clear_all)
        clear_button.grid(row=0, column=1, padx=(0, 5))
        
        save_button = ttk.Button(button_frame, text="💾 Сохранить", command=self.save_tasks)
        save_button.grid(row=0, column=2)
        
        # Правая панель - результат
        right_frame = ttk.Frame(main_frame)
        right_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(10, 0))
        
        ttk.Label(right_frame, text="📅 Ваш план на день:", font=('Arial', 12, 'bold')).grid(row=0, column=0, sticky=tk.W, pady=(0, 10))
        
        self.result_text = scrolledtext.ScrolledText(right_frame, wrap=tk.WORD, width=45, height=20, 
                                                    font=('Consolas', 9), bg='#fafafa')
        self.result_text.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Настройка растягивания
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        left_frame.columnconfigure(0, weight=1)
        left_frame.rowconfigure(2, weight=1)
        right_frame.columnconfigure(0, weight=1)
        right_frame.rowconfigure(1, weight=1)
        
    def create_plan(self):
        """Создание плана дня"""
        tasks_text = self.tasks_text.get("1.0", tk.END).strip()
        
        if not tasks_text:
            messagebox.showwarning("Предупреждение", "Пожалуйста, введите хотя бы одну задачу!")
            return
        
        # Запуск в отдельном потоке для отзывчивости интерфейса
        def generate():
            try:
                plan = self.planner.create_plan(tasks_text)
                self.root.after(0, lambda: self.result_text.delete("1.0", tk.END))
                self.root.after(0, lambda: self.result_text.insert(tk.END, plan))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Произошла ошибка: {str(e)}"))
        
        thread = threading.Thread(target=generate)
        thread.start()
        
    def clear_all(self):
        """Очистка всех полей"""
        self.tasks_text.delete("1.0", tk.END)
        self.result_text.delete("1.0", tk.END)
        
    def save_tasks(self):
        """Сохранение задач в файл"""
        tasks = self.tasks_text.get("1.0", tk.END).strip()
        if not tasks:
            messagebox.showinfo("Информация", "Нет задач для сохранения!")
            return
            
        try:
            with open("saved_tasks.json", "w", encoding="utf-8") as f:
                json.dump({"tasks": tasks, "date": datetime.now().isoformat()}, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Успех", "Задачи успешно сохранены!")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить задачи: {str(e)}")
            
    def load_tasks(self):
        """Загрузка сохраненных задач"""
        if os.path.exists("saved_tasks.json"):
            try:
                with open("saved_tasks.json", "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.tasks_text.insert(tk.END, data.get("tasks", ""))
            except Exception:
                pass  # Игнорируем ошибки загрузки


def main():
    root = tk.Tk()
    app = AIPlannerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
