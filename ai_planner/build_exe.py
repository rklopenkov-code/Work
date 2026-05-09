"""
Скрипт для автоматической сборки EXE файла
Запустите: python build_exe.py
"""

import subprocess
import sys
import os

def build_exe():
    print("🚀 Начинаем сборку EXE файла...")
    
    # Проверка наличия PyInstaller
    try:
        import PyInstaller
        print("✅ PyInstaller найден")
    except ImportError:
        print("⚠️ PyInstaller не найден. Устанавливаем...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
        print("✅ PyInstaller установлен")
    
    # Команда для сборки
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--windowed",
        "--name", "AI_Planner",
        "--clean",
        "src/planner.py"
    ]
    
    print("📦 Выполняем сборку...")
    subprocess.run(cmd, check=True)
    
    print("\n" + "="*50)
    print("✅ Сборка завершена успешно!")
    print("="*50)
    
    # Путь к готовому файлу
    exe_path = os.path.join("dist", "AI_Planner.exe")
    
    if os.path.exists(exe_path):
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"\n📁 Готовый файл: {exe_path}")
        print(f"📊 Размер: {size_mb:.2f} МБ")
        print(f"\n🎉 Теперь вы можете запустить {exe_path} на любом ПК с Windows!")
    else:
        print("❌ Файл не найден. Проверьте логи сборки.")

if __name__ == "__main__":
    build_exe()
