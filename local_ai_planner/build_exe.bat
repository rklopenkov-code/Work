@echo off
echo ========================================
echo Сборка ИИ-Планировщика в EXE файл
echo ========================================
echo.

REM Проверка установки Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Python не найден! Установите Python 3.8+
    pause
    exit /b 1
)

echo [1/4] Установка зависимостей...
pip install -r requirements.txt
if errorlevel 1 (
    echo ОШИБКА: Не удалось установить зависимости
    pause
    exit /b 1
)

echo.
echo [2/4] Проверка структуры проекта...
if not exist "src\main.py" (
    echo ОШИБКА: Файл src\main.py не найден
    pause
    exit /b 1
)

echo.
echo [3/4] Создание EXE файла...
REM Создание exe с помощью PyInstaller
pyinstaller --onefile ^
            --windowed ^
            --name "AI_Planner" ^
            --icon=assets\icon.ico ^
            --add-data "src;src" ^
            src\main.py

if errorlevel 1 (
    echo.
    echo Попытка сборки без иконки...
    pyinstaller --onefile ^
                --windowed ^
                --name "AI_Planner" ^
                --add-data "src;src" ^
                src\main.py
)

echo.
echo [4/4] Завершение...
echo.
echo ========================================
if exist "dist\AI_Planner.exe" (
    echo ✅ Сборка успешна!
    echo.
    echo EXE файл находится в папке: dist\AI_Planner.exe
    echo.
    echo ВАЖНО: Для работы программы необходимо:
    echo 1. Установить Ollama: https://ollama.com
    echo 2. Выполнить в терминале: ollama pull llama3.2
    echo 3. Запустить Ollama перед использованием планировщика
    echo.
) else (
    echo ❌ Ошибка сборки. Проверьте логи выше.
)
echo ========================================
pause
