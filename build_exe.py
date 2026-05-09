#!/usr/bin/env python3
"""
Скрипт для сборки AI Планировщика в EXE файл
Запустите: python build_exe.py
"""

import PyInstaller.__main__
import os
import shutil

print("🔧 Подготовка к сборке EXE файла...")

# Удаляем старые сборки
for folder in ["dist", "build"]:
    if os.path.exists(folder):
        print(f"🗑️  Удаляем старую папку {folder}...")
        shutil.rmtree(folder)

print("\n🚀 Запуск PyInstaller...")

PyInstaller.__main__.run([
    'main_app.py',
    '--onefile',                    # Один файл
    '--name=AI_Planner',            # Имя приложения
    '--hidden-import=netifaces',    # Скрытые импорты
    '--hidden-import=telegram',
    '--hidden-import=apscheduler',
    '--hidden-import=fastapi',
    '--hidden-import=uvicorn',
    '--collect-all=telegram',       # Сбор всех модулей telegram
    '--noconfirm',                  # Без подтверждений
    '--clean',                      # Очистка перед сборкой
    '--console'                     # Консоль для логов
])

print("\n" + "="*60)
if os.path.exists("dist/AI_Planner"):
    print("✅ СБОРКА УСПЕШНА!")
    print("="*60)
    print(f"\n📦 EXE файл создан: dist/AI_Planner")
    print("\n📋 ИНСТРУКЦИЯ:")
    print("1. Скопируйте файл AI_Planner на свой компьютер")
    print("2. Откройте main_app.py и вставьте токен от @BotFather")
    print("3. Запустите AI_Planner.exe")
    print("4. Откройте браузер по адресу http://localhost:8000")
    print("5. Или подключитесь через Telegram бота")
else:
    print("❌ ОШИБКА СБОРКИ!")
    print("Проверьте логи выше для деталей")
print("="*60)
