"""
Модуль планирования с использованием локальной ИИ-модели
"""
import json
from datetime import datetime, timedelta
import ollama


class AIPlanner:
    def __init__(self, model_name="llama3.2"):
        self.model_name = model_name
        self.plan_history = []
    
    def check_model_availability(self):
        """Проверка доступности модели"""
        try:
            ollama.chat(model=self.model_name, messages=[{"role": "user", "content": "test"}])
            return True
        except Exception as e:
            return False
    
    def create_plan(self, tasks: str, start_time: str = "09:00", end_time: str = "18:00") -> str:
        """
        Создание плана дня на основе задач
        
        Args:
            tasks: Список задач от пользователя
            start_time: Время начала рабочего дня
            end_time: Время окончания рабочего дня
            
        Returns:
            Сформированный план дня
        """
        prompt = f"""
Ты - профессиональный ассистент по планированию дня. 
Создай детальный почасовой план на основе следующих задач пользователя:

{tasks}

Рабочий день: с {start_time} до {end_time}

Учти:
1. Приоритет важных задач
2. Перерывы 10-15 минут между задачами
3. Обеденный перерыв 1 час в середине дня
4. Реалистичное время выполнения каждой задачи
5. Буферное время для непредвиденных обстоятельств

Форматируй ответ четко по времени, например:
09:00 - 10:30: Задача 1
10:30 - 10:45: Перерыв
10:45 - 12:00: Задача 2
...

Дай также краткие рекомендации по эффективному выполнению плана.
"""
        
        try:
            response = ollama.chat(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}]
            )
            plan = response['message']['content']
            
            # Сохранение в историю
            self.plan_history.append({
                "date": datetime.now().isoformat(),
                "tasks": tasks,
                "plan": plan
            })
            
            return plan
            
        except Exception as e:
            return f"Ошибка при создании плана: {str(e)}\n\nУбедитесь, что Ollama запущен и модель {self.model_name} установлена."
    
    def save_plan_to_file(self, plan: str, filename: str = None):
        """Сохранение плана в файл"""
        if filename is None:
            filename = f"plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"План создан: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n")
            f.write("=" * 50 + "\n\n")
            f.write(plan)
        
        return filename
    
    def get_history(self):
        """Получение истории планов"""
        return self.plan_history


if __name__ == "__main__":
    # Тестирование
    planner = AIPlanner()
    print("Проверка доступности модели...")
    if planner.check_model_availability():
        print("✅ Модель доступна")
    else:
        print("❌ Модель недоступна. Установите Ollama и выполните: ollama pull llama3.2")
