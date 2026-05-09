@echo off
echo ========================================
echo Быстрый запуск ИИ-Планировщика
echo ========================================
echo.

REM Проверка Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Python не найден!
    pause
    exit /b 1
)

echo Установка зависимостей...
pip install -r requirements.txt --quiet

echo.
echo Запуск приложения...
echo.
python src\main.py

pause
