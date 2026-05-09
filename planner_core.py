import json
import os
from datetime import datetime, timedelta
from typing import List, Optional

DATA_FILE = "planner_data.json"

class Task:
    def __init__(self, id: int, title: str, duration: int, priority: str, category: str, status: str = "pending"):
        self.id = id
        self.title = title
        self.duration = duration  # минут
        self.priority = priority  # low, medium, high
        self.category = category
        self.status = status
        self.scheduled_time: Optional[str] = None

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "duration": self.duration,
            "priority": self.priority,
            "category": self.category,
            "status": self.status,
            "scheduled_time": self.scheduled_time
        }

class PlannerAI:
    def __init__(self):
        self.tasks: List[Task] = []
        self.load_data()
        self.next_id = len(self.tasks) + 1 if self.tasks else 1

    def load_data(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.tasks = [Task(**t) for t in data]
                    if self.tasks:
                        self.next_id = max(t.id for t in self.tasks) + 1
            except Exception as e:
                print(f"Ошибка загрузки данных: {e}")
                self.tasks = []

    def save_data(self):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump([t.to_dict() for t in self.tasks], f, ensure_ascii=False, indent=2)

    def add_task(self, title: str, duration: int = 30, priority: str = "medium", category: str = "work") -> Task:
        task = Task(self.next_id, title, duration, priority, category)
        self.tasks.append(task)
        self.next_id += 1
        self.save_data()
        return task

    def analyze_and_plan(self) -> str:
        """Эвристика для планирования дня"""
        pending = [t for t in self.tasks if t.status == "pending"]
        if not pending:
            return "✅ Все задачи выполнены или отсутствуют!"

        # Сортировка: Сначала важные, потом длительные
        priority_map = {"high": 3, "medium": 2, "low": 1}
        pending.sort(key=lambda x: (priority_map.get(x.priority, 1), -x.duration), reverse=True)

        schedule = []
        current_time = datetime.now().replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        
        plan_text = f"📅 **План на сегодня** ({current_time.strftime('%H:%M')}):\n\n"
        
        for task in pending:
            start_str = current_time.strftime("%H:%M")
            end_time = current_time + timedelta(minutes=task.duration)
            end_str = end_time.strftime("%H:%M")
            
            task.scheduled_time = f"{start_str}-{end_str}"
            task.status = "scheduled"
            
            emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(task.priority, "⚪")
            plan_text += f"{emoji} **{start_str} - {end_str}**: {task.title}\n"
            
            current_time = end_time + timedelta(minutes=10)  # Перерыв 10 мин
        
        self.save_data()
        return plan_text

    def get_pending_tasks(self) -> str:
        pending = [t for t in self.tasks if t.status == "pending"]
        if not pending:
            return "Нет активных задач."
        return "\n".join([f"{t.id}. {t.title} ({t.duration} мин, {t.priority})" for t in pending])

    def complete_task(self, task_id: int) -> str:
        for t in self.tasks:
            if t.id == task_id:
                t.status = "completed"
                self.save_data()
                return f"✅ Задача '{t.title}' выполнена!"
        return "❌ Задача не найдена."

    def get_all_tasks(self) -> List[dict]:
        return [t.to_dict() for t in self.tasks]

# Глобальный экземпляр
planner = PlannerAI()
