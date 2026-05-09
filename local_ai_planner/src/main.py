"""
Основной файл запуска ИИ-планировщика
"""
import sys
import os

# Добавляем путь к src для импортов
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from ui import main

if __name__ == "__main__":
    main()
