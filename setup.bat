@echo off
chcp 65001 >nul
cd /d "%~dp0"

if exist "venv" (
    echo 虚拟环境已存在，直接安装依赖...
) else (
    echo 正在创建虚拟环境...
    python -m venv venv
)

call venv\Scripts\activate.bat
pip install -r requirements.txt
echo.
echo 依赖安装完成！
pause
