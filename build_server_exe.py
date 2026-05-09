"""
Скрипт для создания EXE файла ИИ-Планировщика.
Собирает все зависимости в один исполняемый файл.
"""

import subprocess
import sys
import os

def build_exe():
    print("🔨 Начинаю сборку EXE файла...")
    print("="*60)
    
    # Проверка установленных зависимостей
    print("\n📦 Проверка зависимостей...")
    required_packages = ["fastapi", "uvicorn", "pydantic", "jinja2", "aiofiles"]
    
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
            print(f"   ✅ {package}")
        except ImportError:
            print(f"   ❌ {package} - будет установлен")
    
    # Установка зависимостей если нужно
    print("\n📥 Установка зависимостей...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", 
                          "fastapi", "uvicorn", "pydantic", "jinja2", "aiofiles", 
                          "python-multipart"])
    
    # Установка pyinstaller
    print("\n📥 Установка PyInstaller...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    # Сборка EXE
    print("\n🏗️  Сборка EXE файла...")
    
    spec_content = f'''
# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['planner_server.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        'fastapi',
        'uvicorn',
        'uvicorn.logging',
        'uvicorn.loops',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.ws',
        'uvicorn.lifespan',
        'starlette',
        'starlette.routing',
        'starlette.middleware',
        'starlette.responses',
        'starlette.requests',
        'starlette.staticfiles',
        'jinja2',
        'pydantic',
        'pydantic.fields',
        'pydantic_core',
        'email.mime.text',
        'encodings',
        'http',
        'http.server',
        'websockets',
        'multipart',
    ],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='AI_Planner',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
'''
    
    # Сохраняем spec файл
    with open("planner.spec", "w", encoding="utf-8") as f:
        f.write(spec_content)
    
    # Запуск pyinstaller
    cmd = [sys.executable, "-m", "PyInstaller", "--clean", "planner.spec"]
    
    try:
        subprocess.check_call(cmd)
        print("\n" + "="*60)
        print("✅ Сборка завершена успешно!")
        print("="*60)
        print("\n📁 EXE файл находится в папке: dist/AI_Planner.exe")
        print("\n💡 Для запуска:")
        print("   1. Скопируйте AI_Planner.exe в удобное место")
        print("   2. Запустите файл двойным кликом")
        print("   3. Откройте браузер и перейдите по адресу, который покажет программа")
        print("\n🌐 Для доступа из любой точки мира:")
        print("   1. Скачайте ngrok: https://ngrok.com/download")
        print("   2. Запустите: ngrok http 8000")
        print("   3. Используйте полученную ссылку для доступа со смартфона")
        
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Ошибка при сборке: {e}")
        print("\nПопробуйте запустить вручную:")
        print("pyinstaller --onefile --windowed --name AI_Planner planner_server.py")

if __name__ == "__main__":
    build_exe()
