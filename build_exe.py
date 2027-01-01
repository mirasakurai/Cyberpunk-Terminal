# builds the app into a standalone exe folder
# run: python build_exe.py

import os
import shutil
import subprocess
import sys

def main():
    # clean old builds
    for folder in ["dist", "build"]:
        if os.path.exists(folder):
            print(f"Removing old {folder}/...")
            shutil.rmtree(folder)

    if os.path.exists("CyberpunkTerminal.spec"):
        os.remove("CyberpunkTerminal.spec")

    # pyinstaller command
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "main.py",
        "--onedir",
        "--windowed",
        "--name=CyberpunkTerminal",
        "--add-data=data;data",
        "--add-data=assets;assets",
        "--add-data=src;src",
        "--add-data=config_tg.json;.",
        "--hidden-import=PyQt6.QtWebEngineWidgets",
        "--hidden-import=PyQt6.QtWebEngineCore",
        "--hidden-import=PyQt6.QtMultimedia",
        "--hidden-import=PyQt6.QtMultimediaWidgets",
        "--collect-all=telegram",
        "--hidden-import=numpy",
        "--noconfirm",
    ]

    print("Building...")
    print(" ".join(cmd))

    result = subprocess.run(cmd)

    if result.returncode == 0:
        print("\n" + "="*50)
        print("Build complete!")
        print("Your app is in: dist/CyberpunkTerminal/")
        print("Run: dist/CyberpunkTerminal/CyberpunkTerminal.exe")
        print("="*50)
    else:
        print("\nBuild failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()
