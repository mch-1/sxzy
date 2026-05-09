@echo off
chcp 65001 >nul
echo ========================================
echo     智能文化平台 启动脚本
echo ========================================
echo.

cd /d "%~dp0"

echo [1/3] 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请先安装Python
    pause
    exit /b 1
)

echo [2/3] 安装依赖...
pip install -q fastapi uvicorn python-dotenv requests pydantic python-multipart

echo [3/3] 启动后端服务...
start "智能文化平台-后端" cmd /k "cd /d %~dp0backend && python app.py"

echo.
echo 等待后端启动...
timeout /t 5 /nobreak >nul

echo.
echo 正在打开前端页面...
start "" "%~dp0frontend\index.html"

echo.
echo ========================================
echo     平台已启动！
echo ========================================
echo.
echo 后端API: http://localhost:8000
echo 前端页面: frontend/index.html
echo.
echo 按任意键退出此窗口（后端服务继续运行）...
pause >nul
