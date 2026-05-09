"""
Графический интерфейс для ИИ-планировщика
"""
import customtkinter as ctk
from tkinter import messagebox, filedialog
from planner import AIPlanner
import threading


class PlannerUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.planner = AIPlanner()
        self.title("ИИ-Планировщик Дня")
        self.geometry("900x700")
        self.minsize(800, 600)
        
        # Настройка темы
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self.create_widgets()
        self.check_model_status()
    
    def create_widgets(self):
        """Создание элементов интерфейса"""
        
        # Заголовок
        self.title_label = ctk.CTkLabel(
            self, 
            text="🤖 ИИ-Планировщик Дня", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.title_label.pack(pady=20)
        
        # Статус модели
        self.status_label = ctk.CTkLabel(
            self,
            text="Проверка статуса модели...",
            font=ctk.CTkFont(size=12)
        )
        self.status_label.pack(pady=5)
        
        # Основной фрейм
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Поле ввода задач
        self.tasks_label = ctk.CTkLabel(
            self.main_frame,
            text="Ваши задачи на день:",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.tasks_label.pack(pady=(10, 5))
        
        self.tasks_text = ctk.CTkTextbox(
            self.main_frame,
            width=700,
            height=200,
            font=ctk.CTkFont(size=13)
        )
        self.tasks_text.pack(pady=5)
        self.tasks_text.insert("0.0", "Пример:\n- Подготовить презентацию к совещанию (важно)\n- Ответить на письма\n- Звонок клиенту в 14:00\n- Работа над проектом Х\n- Планирование следующей недели")
        
        # Настройки времени
        self.time_frame = ctk.CTkFrame(self.main_frame)
        self.time_frame.pack(pady=10)
        
        self.start_label = ctk.CTkLabel(self.time_frame, text="Начало дня:")
        self.start_label.grid(row=0, column=0, padx=10, pady=5)
        
        self.start_time = ctk.CTkEntry(self.time_frame, width=100)
        self.start_time.grid(row=0, column=1, padx=5, pady=5)
        self.start_time.insert(0, "09:00")
        
        self.end_label = ctk.CTkLabel(self.time_frame, text="Конец дня:")
        self.end_label.grid(row=0, column=2, padx=10, pady=5)
        
        self.end_time = ctk.CTkEntry(self.time_frame, width=100)
        self.end_time.grid(row=0, column=3, padx=5, pady=5)
        self.end_time.insert(0, "18:00")
        
        # Кнопки
        self.button_frame = ctk.CTkFrame(self.main_frame)
        self.button_frame.pack(pady=15)
        
        self.plan_button = ctk.CTkButton(
            self.button_frame,
            text="📅 Спланировать день",
            command=self.generate_plan,
            width=200,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.plan_button.grid(row=0, column=0, padx=10)
        
        self.save_button = ctk.CTkButton(
            self.button_frame,
            text="💾 Сохранить план",
            command=self.save_plan,
            width=200,
            height=40,
            state="disabled"
        )
        self.save_button.grid(row=0, column=1, padx=10)
        
        self.clear_button = ctk.CTkButton(
            self.button_frame,
            text="🗑️ Очистить",
            command=self.clear_all,
            width=150,
            height=40,
            fg_color="gray"
        )
        self.clear_button.grid(row=0, column=2, padx=10)
        
        # Поле вывода плана
        self.result_label = ctk.CTkLabel(
            self.main_frame,
            text="Ваш план:",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.result_label.pack(pady=(10, 5))
        
        self.result_text = ctk.CTkTextbox(
            self.main_frame,
            width=700,
            height=250,
            font=ctk.CTkFont(size=12)
        )
        self.result_text.pack(pady=5)
        
        # Индикатор загрузки
        self.progress_bar = ctk.CTkProgressBar(self.main_frame)
        self.progress_bar.pack(pady=10)
        self.progress_bar.set(0)
    
    def check_model_status(self):
        """Проверка доступности модели"""
        def check():
            is_available = self.planner.check_model_availability()
            if is_available:
                self.status_label.configure(
                    text="✅ Модель готова к работе",
                    text_color="green"
                )
            else:
                self.status_label.configure(
                    text="❌ Модель недоступна. Установите Ollama: ollama pull llama3.2",
                    text_color="red"
                )
        
        threading.Thread(target=check, daemon=True).start()
    
    def generate_plan(self):
        """Генерация плана"""
        tasks = self.tasks_text.get("0.0", "end").strip()
        start_time = self.start_time.get().strip()
        end_time = self.end_time.get().strip()
        
        if not tasks:
            messagebox.showwarning("Предупреждение", "Введите задачи для планирования!")
            return
        
        # Блокировка интерфейса
        self.plan_button.configure(state="disabled")
        self.progress_bar.set(0)
        self.result_text.delete("0.0", "end")
        self.result_text.insert("0.0", "Генерация плана... Пожалуйста, подождите.\nЭто может занять 30-60 секунд.")
        
        def generate():
            try:
                plan = self.planner.create_plan(tasks, start_time, end_time)
                
                # Обновление UI в главном потоке
                self.after(0, lambda: self.update_result(plan))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Ошибка", str(e)))
            finally:
                self.after(0, lambda: self.plan_button.configure(state="normal"))
        
        threading.Thread(target=generate, daemon=True).start()
    
    def update_result(self, plan):
        """Обновление поля результата"""
        self.result_text.delete("0.0", "end")
        self.result_text.insert("0.0", plan)
        self.save_button.configure(state="normal")
        self.progress_bar.set(1)
    
    def save_plan(self):
        """Сохранение плана в файл"""
        plan = self.result_text.get("0.0", "end").strip()
        
        if not plan:
            messagebox.showwarning("Предупреждение", "Нет плана для сохранения!")
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile=f"plan_{ctk.CTkInputDialog().get_input('Дата', 'Введите дату:')}.txt"
        )
        
        if filename:
            try:
                saved_file = self.planner.save_plan_to_file(plan, filename)
                messagebox.showinfo("Успех", f"План сохранён в:\n{saved_file}")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось сохранить план:\n{str(e)}")
    
    def clear_all(self):
        """Очистка всех полей"""
        self.tasks_text.delete("0.0", "end")
        self.result_text.delete("0.0", "end")
        self.save_button.configure(state="disabled")
        self.progress_bar.set(0)


def main():
    app = PlannerUI()
    app.mainloop()


if __name__ == "__main__":
    main()
