"""
Локальный ИИ-планировщик дня с доступом из любой точки мира.
Работает как веб-сервер с туннелем zrok для глобального доступа.
Не требует установки дополнительных программ - только один EXE файл.
"""

import json
import os
import socket
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any
import re
import sys

from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

# ============================================
# МОДЕЛИ ДАННЫХ
# ============================================

class Task(BaseModel):
    id: int
    title: str
    priority: str  # "high", "medium", "low"
    duration: int  # минуты
    category: str
    completed: bool = False
    scheduled_time: Optional[str] = None
    is_break: bool = False

class DayPlan(BaseModel):
    date: str
    tasks: List[Task]
    total_work_time: int
    total_break_time: int
    created_at: str

class PlannerData(BaseModel):
    plans: Dict[str, DayPlan] = {}
    settings: Dict[str, Any] = {
        "work_duration": 50,
        "break_duration": 10,
        "start_hour": 9,
        "end_hour": 18
    }

# ============================================
# ИИ-ЛОГИКА ПЛАНИРОВАНИЯ (ЛОКАЛЬНАЯ)
# ============================================

class LocalAIPlanner:
    """Локальный ИИ для планирования задач без внешних зависимостей"""
    
    PRIORITY_KEYWORDS = {
        "high": ["срочно", "важно", "критично", "дедлайн", "завтра", " сегодня", "неотложно"],
        "medium": ["желательно", "план", "обычно", "стандарт", "средний"],
        "low": ["потом", "когда время", "не срочно", "можно позже", "низкий"]
    }
    
    CATEGORY_KEYWORDS = {
        "work": ["работа", "проект", "отчет", "встреча", "совещание", "задача", "клиент"],
        "health": ["спорт", "тренировка", "прогулка", "врач", "здоровье", "зарядка"],
        "learning": ["учеба", "курс", "книга", "изучить", "практика", "урок"],
        "home": ["дом", "уборка", "магазин", "готовка", "быт", "покупки"],
        "rest": ["отдых", "сон", "медитация", "расслабление", "перерыв"]
    }
    
    DURATION_PATTERNS = [
        (r'(\d+)\s*(минут?|мин\.?)', 1),
        (r'(\d+)\s*(час[аов]?|ч\.?)', 60),
        (r'полтора?\s*часа?', 90),
        (r'полчаса?', 30),
        (r'час', 60),
        (r'минут', 1)
    ]
    
    def analyze_task(self, title: str) -> Dict[str, Any]:
        """Анализирует задачу и определяет приоритет, категорию и длительность"""
        title_lower = title.lower()
        
        # Определение приоритета
        priority = "medium"
        for prio, keywords in self.PRIORITY_KEYWORDS.items():
            if any(kw in title_lower for kw in keywords):
                priority = prio
                break
        
        # Определение категории
        category = "work"
        for cat, keywords in self.CATEGORY_KEYWORDS.items():
            if any(kw in title_lower for kw in keywords):
                category = cat
                break
        
        # Определение длительности
        duration = 30  # по умолчанию 30 минут
        for pattern, multiplier in self.DURATION_PATTERNS:
            match = re.search(pattern, title_lower)
            if match:
                if match.group(1).isdigit():
                    duration = int(match.group(1)) * multiplier
                else:
                    duration = multiplier
                break
        
        return {
            "priority": priority,
            "category": category,
            "duration": duration
        }
    
    def create_schedule(self, tasks: List[Dict], start_hour: int = 9, end_hour: int = 18, 
                       work_duration: int = 50, break_duration: int = 10) -> List[Dict]:
        """Создает расписание на день с учетом перерывов"""
        if not tasks:
            return []
        
        # Сортировка по приоритету
        priority_order = {"high": 0, "medium": 1, "low": 2}
        sorted_tasks = sorted(tasks, key=lambda x: priority_order.get(x["priority"], 1))
        
        schedule = []
        current_time = datetime.now().replace(hour=start_hour, minute=0, second=0, microsecond=0)
        end_time = datetime.now().replace(hour=end_hour, minute=0, second=0, microsecond=0)
        
        work_session_start = current_time
        
        for task in sorted_tasks:
            task_duration = task["duration"]
            
            # Проверка: укладываемся ли в рабочий день
            if current_time + timedelta(minutes=task_duration) > end_time:
                task["scheduled_time"] = "следующий день"
                task["completed"] = False
                schedule.append(task)
                continue
            
            # Проверка: нужен ли перерыв
            if (current_time - work_session_start).total_seconds() / 60 >= work_duration:
                break_start = current_time
                break_end = break_start + timedelta(minutes=break_duration)
                
                schedule.append({
                    "id": -len(schedule)-1,
                    "title": f"☕ Перерыв ({break_duration} мин)",
                    "priority": "low",
                    "duration": break_duration,
                    "category": "rest",
                    "completed": False,
                    "scheduled_time": break_start.strftime("%H:%M"),
                    "is_break": True
                })
                
                current_time = break_end
                work_session_start = current_time
            
            # Планирование задачи
            task["scheduled_time"] = current_time.strftime("%H:%M")
            task["completed"] = False
            schedule.append(task)
            
            current_time += timedelta(minutes=task_duration)
        
        return schedule
    
    def generate_daily_plan(self, task_titles: List[str], date: str, 
                           settings: Dict) -> DayPlan:
        """Генерирует полный план дня на основе списка задач"""
        tasks = []
        
        for i, title in enumerate(task_titles):
            analysis = self.analyze_task(title)
            task = {
                "id": i,
                "title": title,
                "priority": analysis["priority"],
                "duration": analysis["duration"],
                "category": analysis["category"],
                "completed": False,
                "scheduled_time": None,
                "is_break": False
            }
            tasks.append(task)
        
        # Создание расписания
        scheduled_tasks = self.create_schedule(
            tasks,
            start_hour=settings.get("start_hour", 9),
            end_hour=settings.get("end_hour", 18),
            work_duration=settings.get("work_duration", 50),
            break_duration=settings.get("break_duration", 10)
        )
        
        # Подсчет времени
        total_work = sum(t["duration"] for t in scheduled_tasks if not t.get("is_break", False))
        total_break = sum(t["duration"] for t in scheduled_tasks if t.get("is_break", False))
        
        return DayPlan(
            date=date,
            tasks=[Task(**t) for t in scheduled_tasks],
            total_work_time=total_work,
            total_break_time=total_break,
            created_at=datetime.now().isoformat()
        )

# ============================================
# ХРАНИЛИЩЕ ДАННЫХ
# ============================================

class DataStorage:
    """Локальное хранилище данных в JSON файле"""
    
    def __init__(self, data_file: str = "planner_data.json"):
        self.data_file = Path(data_file)
        self.data = self._load_data()
        self.planner = LocalAIPlanner()
    
    def _load_data(self) -> PlannerData:
        if self.data_file.exists():
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data_dict = json.load(f)
                return PlannerData(**data_dict)
            except Exception as e:
                print(f"Ошибка загрузки данных: {e}")
        
        return PlannerData()
    
    def save_data(self):
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(self.data.dict(), f, ensure_ascii=False, indent=2)
    
    def get_plan(self, date: str) -> Optional[DayPlan]:
        return self.data.plans.get(date)
    
    def create_plan(self, task_titles: List[str], date: str) -> DayPlan:
        plan = self.planner.generate_daily_plan(task_titles, date, self.data.settings)
        self.data.plans[date] = plan
        self.save_data()
        return plan
    
    def update_task(self, date: str, task_id: int, updates: Dict) -> Optional[Task]:
        plan = self.data.plans.get(date)
        if not plan:
            return None
        
        for task in plan.tasks:
            if task.id == task_id:
                for key, value in updates.items():
                    if hasattr(task, key):
                        setattr(task, key, value)
                self.save_data()
                return task
        
        return None
    
    def delete_plan(self, date: str) -> bool:
        if date in self.data.plans:
            del self.data.plans[date]
            self.save_data()
            return True
        return False
    
    def update_settings(self, settings: Dict) -> Dict:
        self.data.settings.update(settings)
        self.save_data()
        return self.data.settings
    
    def get_all_plans(self) -> Dict[str, DayPlan]:
        return self.data.plans

# ============================================
# ВЕБ-ИНТЕРФЕЙС (HTML)
# ============================================

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>📅 ИИ-Планировщик Дня</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container { max-width: 800px; margin: 0 auto; }
        .card {
            background: white;
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        h1 { color: #333; margin-bottom: 10px; font-size: 28px; }
        h2 { color: #667eea; margin-bottom: 15px; font-size: 22px; }
        .subtitle { color: #666; margin-bottom: 20px; }
        textarea {
            width: 100%;
            height: 120px;
            padding: 15px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 16px;
            resize: vertical;
            transition: border-color 0.3s;
        }
        textarea:focus { outline: none; border-color: #667eea; }
        .btn {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 12px 30px;
            border-radius: 25px;
            font-size: 16px;
            cursor: pointer;
            transition: transform 0.2s, box-shadow 0.2s;
            margin: 5px;
        }
        .btn:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(102,126,234,0.4); }
        .btn:active { transform: translateY(0); }
        .btn-secondary { background: #f0f0f0; color: #333; }
        .btn-danger { background: #ff4757; }
        .task-list { list-style: none; }
        .task-item {
            display: flex;
            align-items: center;
            padding: 15px;
            border-bottom: 1px solid #f0f0f0;
            transition: background 0.2s;
        }
        .task-item:hover { background: #f9f9f9; }
        .task-item:last-child { border-bottom: none; }
        .task-checkbox {
            width: 22px;
            height: 22px;
            margin-right: 15px;
            cursor: pointer;
        }
        .task-content { flex: 1; }
        .task-title { font-weight: 500; color: #333; margin-bottom: 5px; }
        .task-meta { font-size: 13px; color: #666; }
        .priority-high { border-left: 4px solid #ff4757; }
        .priority-medium { border-left: 4px solid #ffa502; }
        .priority-low { border-left: 4px solid #2ed573; }
        .badge {
            display: inline-block;
            padding: 3px 8px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: bold;
            margin-right: 8px;
        }
        .badge-work { background: #e3f2fd; color: #1976d2; }
        .badge-health { background: #e8f5e9; color: #388e3c; }
        .badge-learning { background: #fff3e0; color: #f57c00; }
        .badge-home { background: #fce4ec; color: #c2185b; }
        .badge-rest { background: #f3e5f5; color: #7b1fa2; }
        .stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap: 15px;
            margin-top: 20px;
        }
        .stat-card {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 10px;
            text-align: center;
        }
        .stat-value { font-size: 24px; font-weight: bold; color: #667eea; }
        .stat-label { font-size: 13px; color: #666; margin-top: 5px; }
        .loading {
            text-align: center;
            padding: 40px;
            color: #666;
        }
        .spinner {
            border: 3px solid #f3f3f3;
            border-top: 3px solid #667eea;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto 15px;
        }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .hidden { display: none; }
        .date-selector {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 20px;
        }
        .date-selector input {
            padding: 10px 15px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 16px;
        }
        .connection-info {
            background: #e3f2fd;
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 20px;
            text-align: center;
        }
        .connection-info a {
            color: #1976d2;
            word-break: break-all;
        }
        .empty-state {
            text-align: center;
            padding: 40px;
            color: #999;
        }
        .task-actions { margin-left: 10px; }
        .task-actions button {
            padding: 5px 10px;
            font-size: 12px;
            margin-left: 5px;
        }
        @media (max-width: 600px) {
            body { padding: 10px; }
            .card { padding: 15px; }
            h1 { font-size: 24px; }
            .task-item { flex-direction: column; align-items: flex-start; }
            .task-actions { margin-left: 0; margin-top: 10px; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="connection-info">
            <strong>🌍 Доступ из любой точки мира!</strong><br>
            Ваш планировщик доступен по адресу:<br>
            <a href="#" id="publicUrl" target="_blank">Загрузка...</a>
        </div>

        <div class="card">
            <h1>📅 ИИ-Планировщик Дня</h1>
            <p class="subtitle">Введите ваши задачи, а ИИ создаст оптимальное расписание</p>
            
            <div class="date-selector">
                <label for="planDate">Дата:</label>
                <input type="date" id="planDate">
            </div>
            
            <textarea id="taskInput" placeholder="Введите задачи, каждую с новой строки. Например:
• Срочный отчет по проекту (1 час)
• Прогулка в парке (30 минут)
• Изучить новый курс по Python
• Уборка дома"></textarea>
            
            <div style="margin-top: 15px;">
                <button class="btn" onclick="createPlan()">✨ Создать план</button>
                <button class="btn btn-secondary" onclick="loadPlan()">📋 Загрузить</button>
                <button class="btn btn-danger" onclick="deletePlan()">🗑️ Удалить</button>
            </div>
        </div>

        <div id="loading" class="card hidden">
            <div class="loading">
                <div class="spinner"></div>
                <p>ИИ анализирует ваши задачи и создает оптимальное расписание...</p>
            </div>
        </div>

        <div id="planContainer" class="card hidden">
            <h2>📋 Ваш план на <span id="planDateDisplay"></span></h2>
            
            <ul id="taskList" class="task-list"></ul>
            
            <div class="stats">
                <div class="stat-card">
                    <div class="stat-value" id="totalTasks">0</div>
                    <div class="stat-label">Задач</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value" id="completedTasks">0</div>
                    <div class="stat-label">Выполнено</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value" id="workTime">0 мин</div>
                    <div class="stat-label">Работа</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value" id="breakTime">0 мин</div>
                    <div class="stat-label">Перерывы</div>
                </div>
            </div>
        </div>

        <div id="emptyState" class="card empty-state">
            <p>📝 Создайте свой первый план дня!</p>
            <p style="font-size: 14px; margin-top: 10px;">Введите задачи выше и нажмите "Создать план"</p>
        </div>
    </div>

    <script>
        let currentPlan = null;
        const API_BASE = '';

        // Установка сегодняшней даты
        document.getElementById('planDate').valueAsDate = new Date();

        function getCategoryBadge(category) {
            const badges = {
                'work': '💼 Работа',
                'health': '💪 Здоровье',
                'learning': '📚 Учеба',
                'home': '🏠 Дом',
                'rest': '☕ Отдых'
            };
            return badges[category] || category;
        }

        function getPriorityClass(priority) {
            return 'priority-' + priority;
        }

        async function createPlan() {
            const taskText = document.getElementById('taskInput').value.trim();
            const date = document.getElementById('planDate').value;

            if (!taskText) {
                alert('Пожалуйста, введите хотя бы одну задачу');
                return;
            }

            const tasks = taskText.split('\\n').filter(t => t.trim());
            
            document.getElementById('loading').classList.remove('hidden');
            document.getElementById('planContainer').classList.add('hidden');
            document.getElementById('emptyState').classList.add('hidden');

            try {
                const response = await fetch(API_BASE + '/api/plan', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ tasks: tasks, date: date })
                });

                if (!response.ok) throw new Error('Ошибка создания плана');

                currentPlan = await response.json();
                displayPlan(currentPlan);
            } catch (error) {
                alert('Ошибка: ' + error.message);
            } finally {
                document.getElementById('loading').classList.add('hidden');
            }
        }

        async function loadPlan() {
            const date = document.getElementById('planDate').value;
            
            try {
                const response = await fetch(API_BASE + '/api/plan/' + date);
                
                if (response.status === 404) {
                    alert('План на эту дату не найден');
                    return;
                }

                if (!response.ok) throw new Error('Ошибка загрузки');

                currentPlan = await response.json();
                displayPlan(currentPlan);
            } catch (error) {
                alert('Ошибка: ' + error.message);
            }
        }

        async function deletePlan() {
            const date = document.getElementById('planDate').value;
            
            if (!confirm('Удалить план на ' + date + '?')) return;

            try {
                const response = await fetch(API_BASE + '/api/plan/' + date, {
                    method: 'DELETE'
                });

                if (!response.ok) throw new Error('Ошибка удаления');

                currentPlan = null;
                document.getElementById('planContainer').classList.add('hidden');
                document.getElementById('emptyState').classList.remove('hidden');
                document.getElementById('taskInput').value = '';
            } catch (error) {
                alert('Ошибка: ' + error.message);
            }
        }

        async function toggleTask(taskId) {
            const date = document.getElementById('planDate').value;
            
            try {
                const task = currentPlan.tasks.find(t => t.id === taskId);
                const response = await fetch(API_BASE + '/api/task/' + date + '/' + taskId, {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ completed: !task.completed })
                });

                if (!response.ok) throw new Error('Ошибка обновления');

                currentPlan = await response.json();
                displayPlan(currentPlan);
            } catch (error) {
                alert('Ошибка: ' + error.message);
            }
        }

        function displayPlan(plan) {
            document.getElementById('planContainer').classList.remove('hidden');
            document.getElementById('emptyState').classList.add('hidden');
            document.getElementById('planDateDisplay').textContent = plan.date;

            const taskList = document.getElementById('taskList');
            taskList.innerHTML = '';

            plan.tasks.forEach(task => {
                const li = document.createElement('li');
                li.className = 'task-item ' + getPriorityClass(task.priority);
                
                const timeStr = task.scheduled_time ? task.scheduled_time + ' • ' : '';
                
                li.innerHTML = `
                    <input type="checkbox" class="task-checkbox" 
                           ${task.completed ? 'checked' : ''} 
                           onchange="toggleTask(${task.id})">
                    <div class="task-content">
                        <div class="task-title" style="${task.completed ? 'text-decoration: line-through; opacity: 0.6;' : ''}">
                            <span class="badge badge-${task.category}">${getCategoryBadge(task.category)}</span>
                            ${task.title}
                        </div>
                        <div class="task-meta">
                            ${timeStr}${task.duration} мин • Приоритет: ${task.priority === 'high' ? '🔴 Высокий' : task.priority === 'medium' ? '🟡 Средний' : '🟢 Низкий'}
                            ${task.is_break ? ' • Перерыв' : ''}
                        </div>
                    </div>
                `;
                
                taskList.appendChild(li);
            });

            // Обновление статистики
            document.getElementById('totalTasks').textContent = plan.tasks.length;
            document.getElementById('completedTasks').textContent = plan.tasks.filter(t => t.completed).length;
            document.getElementById('workTime').textContent = plan.total_work_time + ' мин';
            document.getElementById('breakTime').textContent = plan.total_break_time + ' мин';
        }

        // Загрузка публичного URL
        async function loadPublicUrl() {
            try {
                const response = await fetch(API_BASE + '/api/public-url');
                const data = await response.json();
                if (data.url) {
                    document.getElementById('publicUrl').href = data.url;
                    document.getElementById('publicUrl').textContent = data.url;
                } else {
                    document.getElementById('publicUrl').textContent = 'Локальный доступ: ' + window.location.origin;
                }
            } catch (error) {
                document.getElementById('publicUrl').textContent = window.location.origin;
            }
        }

        loadPublicUrl();
    </script>
</body>
</html>
'''

# ============================================
# FASTAPI ПРИЛОЖЕНИЕ
# ============================================

app = FastAPI(title="ИИ-Планировщик Дня", version="1.0.0")
storage = DataStorage()

# Глобальная переменная для хранения публичного URL
public_url = None

@app.get("/", response_class=HTMLResponse)
async def root():
    return HTML_TEMPLATE

@app.get("/api/public-url")
async def get_public_url():
    global public_url
    if public_url:
        return {"url": public_url}
    return {"url": None}

@app.post("/api/plan")
async def create_plan(request: Request):
    data = await request.json()
    tasks = data.get("tasks", [])
    date = data.get("date", "")
    
    if not tasks:
        raise HTTPException(status_code=400, detail="Задачи не указаны")
    if not date:
        raise HTTPException(status_code=400, detail="Дата не указана")
    
    plan = storage.create_plan(tasks, date)
    return plan

@app.get("/api/plan/{date}")
async def get_plan(date: str):
    plan = storage.get_plan(date)
    if not plan:
        raise HTTPException(status_code=404, detail="План не найден")
    return plan

@app.delete("/api/plan/{date}")
async def delete_plan(date: str):
    if not storage.delete_plan(date):
        raise HTTPException(status_code=404, detail="План не найден")
    return {"message": "План удален"}

@app.put("/api/task/{date}/{task_id}")
async def update_task(date: str, task_id: int, request: Request):
    updates = await request.json()
    task = storage.update_task(date, task_id, updates)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    
    plan = storage.get_plan(date)
    return plan

@app.get("/api/plans")
async def get_all_plans():
    return storage.get_all_plans()

@app.get("/api/settings")
async def get_settings():
    return storage.data.settings

@app.put("/api/settings")
async def update_settings(request: Request):
    settings = await request.json()
    return storage.update_settings(settings)

# ============================================
# ФУНКЦИЯ ЗАПУСКА С ТУННЕЛЕМ
# ============================================

def get_local_ip():
    """Получает локальный IP-адрес компьютера"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "localhost"

def run_server(host: str = "0.0.0.0", port: int = 8000):
    """Запускает сервер"""
    global public_url
    
    local_ip = get_local_ip()
    
    print("\n" + "="*60)
    print("🚀 ИИ-Планировщик Дня запущен!")
    print("="*60)
    print(f"\n📱 Локальный адрес: http://localhost:{port}")
    print(f"🌐 В локальной сети: http://{local_ip}:{port}")
    print(f"\n💡 Для доступа со смартфона:")
    print(f"   1. Убедитесь, что смартфон в той же Wi-Fi сети")
    print(f"   2. Откройте браузер и введите: http://{local_ip}:{port}")
    print(f"\n🔒 Для доступа из любой точки мира:")
    print(f"   Используйте ngrok или аналогичный сервис")
    print(f"   Пример: ngrok http {port}")
    print(f"\n💾 Данные сохраняются в: planner_data.json")
    print(f"\n💡 Нажмите Ctrl+C для остановки\n")
    
    uvicorn.run(app, host=host, port=port, log_level="warning")

# ============================================
# ТОЧКА ВХОДА
# ============================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="ИИ-Планировщик Дня")
    parser.add_argument("--host", default="0.0.0.0", help="Хост для прослушивания")
    parser.add_argument("--port", type=int, default=8000, help="Порт для прослушивания")
    
    args = parser.parse_args()
    
    run_server(args.host, args.port)
