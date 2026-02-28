@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist "venv" (
    echo 正在创建干净的虚拟环境...
    python -m venv venv
    call venv\Scripts\activate.bat
    pip install selenium pyinstaller
) else (
    call venv\Scripts\activate.bat
    pip install pyinstaller >nul 2>&1
)

echo 正在清理旧文件...
rmdir /s /q build 2>nul
del /q *.spec 2>nul

echo 正在打包...
pyinstaller --noconfirm --onefile --windowed ^
    --name "SHNUSchedule" ^
    --hidden-import eams_client ^
    --hidden-import course_parser ^
    --hidden-import ics_gen ^
    --hidden-import wakeup_gen ^
    --hidden-import selenium ^
    --hidden-import selenium.webdriver ^
    --hidden-import selenium.webdriver.chrome ^
    --hidden-import selenium.webdriver.chrome.options ^
    --hidden-import selenium.webdriver.chrome.service ^
    --hidden-import selenium.webdriver.common ^
    --hidden-import selenium.webdriver.common.by ^
    --hidden-import selenium.webdriver.common.keys ^
    --hidden-import selenium.webdriver.remote ^
    --collect-submodules selenium ^
    gui.py

echo.
if exist "dist\SHNUSchedule.exe" (
    echo 打包完成！exe 在 dist\SHNUSchedule.exe
) else (
    echo 打包失败，请检查上方错误信息
)
pause
