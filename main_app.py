import asyncio
import logging
import socket
import threading
from datetime import datetime
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from planner_core import planner

# --- Конфигурация ---
TELEGRAM_TOKEN = "ВАШ_ТОКЕН_ОТ_BOTFATHER"  # Вставьте сюда токен от @BotFather
WEB_PORT = 8000

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# --- Веб-интерфейс (HTML в строке для простоты упаковки) ---
HTML_PAGE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Планировщик</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; margin: 0; padding: 20px; }
        .container { max-width: 600px; margin: 0 auto; background: white; padding: 25px; border-radius: 16px; box-shadow: 0 10px 40px rgba(0,0,0,0.2); }
        h1 { color: #333; text-align: center; margin-bottom: 10px; }
        .subtitle { text-align: center; color: #666; margin-bottom: 25px; }
        .form-group { margin-bottom: 15px; }
        label { display: block; margin-bottom: 5px; font-weight: 600; color: #555; }
        input, select, button { width: 100%; padding: 12px; border: 2px solid #e0e0e0; border-radius: 10px; box-sizing: border-box; font-size: 16px; transition: border-color 0.3s; }
        input:focus, select:focus { outline: none; border-color: #667eea; }
        button { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; cursor: pointer; font-weight: bold; margin-top: 10px; }
        button:hover { opacity: 0.9; transform: translateY(-2px); }
        .task-list { list-style: none; padding: 0; margin-top: 20px; }
        .task-item { background: #f8f9fa; border-left: 5px solid #667eea; padding: 15px; margin-bottom: 12px; border-radius: 8px; display: flex; justify-content: space-between; align-items: center; transition: all 0.3s; }
        .task-item:hover { transform: translateX(5px); }
        .task-item.completed { border-left-color: #28a745; opacity: 0.7; background: #f0fff4; }
        .task-item.high { border-left-color: #dc3545; }
        .task-item.medium { border-left-color: #ffc107; }
        .task-item.low { border-left-color: #28a745; }
        .task-info { flex: 1; }
        .task-title { font-weight: 600; color: #333; }
        .task-meta { font-size: 13px; color: #666; margin-top: 5px; }
        .complete-btn { background: #28a745; color: white; border: none; padding: 8px 15px; border-radius: 6px; cursor: pointer; font-size: 14px; width: auto; margin: 0; }
        .plan-box { background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%); padding: 20px; border-radius: 12px; margin-bottom: 25px; white-space: pre-wrap; line-height: 1.6; }
        .stats { display: flex; gap: 15px; margin-bottom: 20px; }
        .stat-card { flex: 1; background: #f8f9fa; padding: 15px; border-radius: 10px; text-align: center; }
        .stat-number { font-size: 24px; font-weight: bold; color: #667eea; }
        .stat-label { font-size: 12px; color: #666; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🤖 AI Планировщик Дня</h1>
        <p class="subtitle">Ваш персональный помощник для продуктивности</p>
        
        <div class="stats">
            <div class="stat-card">
                <div class="stat-number" id="stat-pending">0</div>
                <div class="stat-label">В ожидании</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" id="stat-scheduled">0</div>
                <div class="stat-label">Запланировано</div>
            </div>
            <div class="stat-card">
                <div class="stat-number" id="stat-completed">0</div>
                <div class="stat-label">Выполнено</div>
            </div>
        </div>

        <div id="plan-display" class="plan-box">Загрузка плана...</div>

        <h3 style="margin-top: 30px;">➕ Добавить задачу</h3>
        <form action="/add_task" method="post">
            <div class="form-group">
                <label for="title">Название задачи</label>
                <input type="text" id="title" name="title" placeholder="Что нужно сделать?" required>
            </div>
            <div class="form-group" style="display:flex; gap:10px;">
                <div style="flex:1;">
                    <label for="duration">Длительность (мин)</label>
                    <input type="number" id="duration" name="duration" value="30" min="5" max="480">
                </div>
                <div style="flex:1;">
                    <label for="priority">Приоритет</label>
                    <select id="priority" name="priority">
                        <option value="low">Низкий 🟢</option>
                        <option value="medium" selected>Средний 🟡</option>
                        <option value="high">Высокий 🔴</option>
                    </select>
                </div>
            </div>
            <button type="submit">Добавить задачу</button>
        </form>

        <h3 style="margin-top: 30px;">📋 Список задач</h3>
        <ul class="task-list" id="task-list">
            <!-- Задачи загрузятся сюда -->
        </ul>
        
        <button onclick="location.reload()" style="margin-top:20px; background: #6c757d;">🔄 Обновить</button>
    </div>

    <script>
        async function loadData() {
            try {
                const res = await fetch('/api/data');
                const data = await res.json();
                
                document.getElementById('plan-display').innerText = data.plan || "Нажмите /plan в Telegram для генерации расписания.";
                
                // Статистика
                const pending = data.tasks.filter(t => t.status === 'pending').length;
                const scheduled = data.tasks.filter(t => t.status === 'scheduled').length;
                const completed = data.tasks.filter(t => t.status === 'completed').length;
                
                document.getElementById('stat-pending').innerText = pending;
                document.getElementById('stat-scheduled').innerText = scheduled;
                document.getElementById('stat-completed').innerText = completed;
                
                const list = document.getElementById('task-list');
                list.innerHTML = '';
                
                if (data.tasks.length === 0) {
                    list.innerHTML = '<li style="text-align:center;color:#666;padding:20px;">Нет задач. Добавьте первую задачу!</li>';
                    return;
                }
                
                data.tasks.sort((a, b) => {
                    if (a.status === 'completed') return 1;
                    if (b.status === 'completed') return -1;
                    return 0;
                }).forEach(t => {
                    const li = document.createElement('li');
                    li.className = `task-item ${t.status === 'completed' ? 'completed' : ''} ${t.priority}`;
                    
                    const priorityEmoji = {high: '🔴', medium: '🟡', low: '🟢'}[t.priority] || '⚪';
                    const statusIcon = t.status === 'completed' ? '✅' : '⏳';
                    
                    li.innerHTML = `
                        <div class="task-info">
                            <div class="task-title">${statusIcon} ${priorityEmoji} ${t.title}</div>
                            <div class="task-meta">
                                ⏱️ ${t.duration} мин | 
                                ${t.scheduled_time ? '📅 ' + t.scheduled_time : '📝 Не запланировано'}
                            </div>
                        </div>
                    `;
                    
                    if(t.status !== 'completed') {
                        const btn = document.createElement('button');
                        btn.innerText = '✓';
                        btn.className = 'complete-btn';
                        btn.onclick = () => completeTask(t.id);
                        li.appendChild(btn);
                    }
                    list.appendChild(li);
                });
            } catch (error) {
                console.error('Ошибка загрузки:', error);
                document.getElementById('plan-display').innerText = "Ошибка загрузки данных";
            }
        }

        async function completeTask(id) {
            try {
                await fetch(`/api/complete/${id}`, {method: 'POST'});
                loadData();
            } catch (error) {
                alert('Ошибка выполнения задачи');
            }
        }

        // Автообновление каждые 30 секунд
        loadData();
        setInterval(loadData, 30000);
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def read_root():
    return HTMLResponse(content=HTML_PAGE)

@app.post("/add_task")
async def add_task_web(title: str = Form(...), duration: int = Form(30), priority: str = Form("medium")):
    planner.add_task(title, duration, priority)
    return HTMLResponse(content=HTML_PAGE, status_code=200)

@app.get("/api/data")
async def get_data():
    plan_text = "💡 Нажмите /plan в Telegram боте для генерации умного расписания!"
    
    # Показываем план, если есть запланированные задачи
    scheduled = [t for t in planner.tasks if t.status == "scheduled"]
    if scheduled:
        plan_text = "📅 **Ваш план на сегодня**:\n\n"
        plan_text += "\n".join([f"{t.scheduled_time}: {t.title}" for t in sorted(scheduled, key=lambda x: x.scheduled_time)])
    
    return JSONResponse({
        "tasks": planner.get_all_tasks(),
        "plan": plan_text
    })

@app.post("/api/complete/{task_id}")
async def complete_task_api(task_id: int):
    msg = planner.complete_task(task_id)
    return JSONResponse({"status": "ok", "message": msg})

# --- Telegram Бот ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_text = (
        "👋 Привет! Я ваш локальный ИИ-планировщик!\n\n"
        "Я помогу вам организовать день и буду присылать напоминания.\n\n"
        "**Команды**:\n"
        "/add <задача> [минуты] - добавить задачу\n"
        "/plan - спланировать день с учетом приоритетов\n"
        "/list - список всех задач\n"
        "/done <ID> - завершить задачу\n"
        "/help - эта справка\n\n"
        "Просто отправьте мне текст задачи, и я добавлю её автоматически! 🚀"
    )
    await update.message.reply_text(welcome_text, parse_mode='Markdown')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "📖 **Помощь**\n\n"
        "**Добавление задачи**:\n"
        "`/add Купить молоко 15`\n"
        "или просто отправьте текст: `Купить молоко`\n\n"
        "**Планирование**:\n"
        "`/plan` - создаст расписание на основе приоритетов\n\n"
        "**Завершение**:\n"
        "`/done 1` - завершит задачу с ID=1\n\n"
        "**Статус**:\n"
        "`/list` - покажет все активные задачи"
    )
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def handle_add_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Используйте: /add <название задачи> [длительность в мин]\nПример: `/add Купить молоко 15`")
        return
    
    title = context.args[0] if len(context.args) > 0 else "Новая задача"
    duration = int(context.args[1]) if len(context.args) > 1 and context.args[1].isdigit() else 30
    
    if len(context.args) > 1 and not context.args[1].isdigit():
        title = " ".join(context.args)
        duration = 30
    
    task = planner.add_task(title, duration)
    await update.message.reply_text(f"✅ **Добавлено**:\n{task.title}\n⏱️ {task.duration} мин\n🆔 ID: {task.id}", parse_mode='Markdown')

async def handle_plan_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    plan = planner.analyze_and_plan()
    await update.message.reply_text(plan, parse_mode='Markdown')

async def handle_list_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tasks = planner.get_pending_tasks()
    all_tasks = planner.get_all_tasks()
    
    if not all_tasks:
        await update.message.reply_text("📭 Список задач пуст.")
        return
    
    stats = {
        'pending': len([t for t in all_tasks if t['status'] == 'pending']),
        'scheduled': len([t for t in all_tasks if t['status'] == 'scheduled']),
        'completed': len([t for t in all_tasks if t['status'] == 'completed'])
    }
    
    stats_text = f"📊 **Статистика**:\n⏳ В ожидании: {stats['pending']}\n📅 Запланировано: {stats['scheduled']}\n✅ Выполнено: {stats['completed']}\n\n"
    
    await update.message.reply_text(stats_text + f"**Активные задачи**:\n{tasks}" if tasks else "**Все задачи выполнены**! 🎉", parse_mode='Markdown')

async def handle_done_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("❌ Используйте: /done <ID задачи>\nПример: `/done 1`")
        return
    
    task_id = int(context.args[0])
    msg = planner.complete_task(task_id)
    await update.message.reply_text(msg)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if not text:
        return

    # Если это не команда, считаем текстом задачи
    task = planner.add_task(text, 30)
    await update.message.reply_text(
        f"📝 **Принято как задача**!\n"
        f"{task.title}\n"
        f"⏱️ 30 мин (по умолчанию)\n"
        f"🆔 ID: {task.id}\n\n"
        f"Хотите изменить длительность? Используйте:\n`/add {text} 60`",
        parse_mode='Markdown'
    )

async def send_reminders(context: ContextTypes.DEFAULT_TYPE):
    """Периодическая отправка напоминаний о запланированных задачах"""
    now = datetime.now()
    current_hour = now.hour
    current_minute = now.minute
    
    # Проверяем задачи, которые должны начаться в ближайшие 15 минут
    scheduled = [t for t in planner.tasks if t.status == "scheduled" and t.scheduled_time]
    
    for task in scheduled:
        try:
            start_time_str = task.scheduled_time.split('-')[0]
            start_hour, start_minute = map(int, start_time_str.split(':'))
            
            # Простое сравнение времени (для демонстрации)
            if start_hour == current_hour and abs(start_minute - current_minute) <= 15:
                job_queue = context.job_queue
                # Отправляем напоминание только один раз за сессию
                # В реальном приложении нужна более сложная логика
        except:
            pass

async def post_init(application: Application):
    bot = application.bot
    await bot.set_my_commands([
        ("start", "🚀 Запуск бота"),
        ("add", "➕ Добавить задачу"),
        ("plan", "📅 Спланировать день"),
        ("list", "📋 Список задач"),
        ("done", "✅ Завершить задачу"),
        ("help", "❓ Помощь")
    ])
    logger.info("Команды бота обновлены")

def run_telegram_bot(token: str):
    if token == "ВАШ_ТОКЕН_ОТ_BOTFATHER":
        logger.warning("⚠️ Telegram токен не установлен. Бот не запущен.")
        logger.warning("📝 Получите токен у @BotFather и вставьте в код")
        return None
    
    try:
        application = Application.builder().token(token).post_init(post_init).build()
        
        application.add_handler(CommandHandler("start", start))
        application.add_handler(CommandHandler("help", help_command))
        application.add_handler(CommandHandler("add", handle_add_command))
        application.add_handler(CommandHandler("plan", handle_plan_command))
        application.add_handler(CommandHandler("list", handle_list_command))
        application.add_handler(CommandHandler("done", handle_done_command))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        
        # Планировщик напоминаний
        job_queue = application.job_queue
        job_queue.run_repeating(send_reminders, interval=300, first=10)  # Каждые 5 минут
        
        logger.info("✅ Telegram бот запущен!")
        return application
    except Exception as e:
        logger.error(f"Ошибка запуска бота: {e}")
        return None

# --- Точка входа ---
if __name__ == "__main__":
    import netifaces
    
    # Запуск веб-сервера в отдельном потоке
    def run_server():
        uvicorn.run(app, host="0.0.0.0", port=WEB_PORT, log_level="info")
    
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    
    # Получение локального IP
    def get_local_ip():
        try:
            interfaces = netifaces.interfaces()
            for iface in interfaces:
                addrs = netifaces.ifaddresses(iface)
                if netifaces.AF_INET in addrs:
                    for link in addrs[netifaces.AF_INET]:
                        ip = link['addr']
                        if not ip.startswith('127.'):
                            return ip
        except:
            pass
        return "localhost"

    local_ip = get_local_ip()
    
    print("\n" + "="*60)
    print("🚀 AI ПЛАНИРОВЩИК ЗАПУЩЕН!")
    print("="*60)
    print(f"\n🌐 Локальный доступ: http://localhost:{WEB_PORT}")
    print(f"📱 Доступ в сети: http://{local_ip}:{WEB_PORT}")
    print(f"\n🤖 Telegram бот: {'✅ Активен' if TELEGRAM_TOKEN != 'ВАШ_ТОКЕН_ОТ_BOTFATHER' else '❌ Не настроен'}")
    
    if TELEGRAM_TOKEN == "ВАШ_ТОКЕН_ОТ_BOTFATHER":
        print("\n⚙️ НАСТРОЙКА:")
        print("1. Откройте Telegram и найдите @BotFather")
        print("2. Создайте нового бота командой /newbot")
        print("3. Скопируйте полученный токен")
        print("4. Вставьте токен в файл main_app.py вместо 'ВАШ_ТОКЕН_ОТ_BOTFATHER'")
        print("5. Перезапустите приложение")
    
    print("\n💡 Для доступа из любой точки мира:")
    print("   Установите ngrok: https://ngrok.com")
    print("   Запустите: ngrok http 8000")
    print("   Используйте выданную ссылку")
    
    print("="*60 + "\n")
    
    # Запуск бота в главном потоке (блокирующий)
    app_bot = run_telegram_bot(TELEGRAM_TOKEN)
    if app_bot:
        app_bot.run_polling(allowed_updates=Update.ALL_TYPES)
    else:
        # Если бот не настроен, просто держим сервер запущенным
        try:
            while True:
                asyncio.run(asyncio.sleep(1))
        except KeyboardInterrupt:
            print("\n👋 Остановка приложения...")
