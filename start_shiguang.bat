@echo off
chcp 65001 >nul
title 拾光集市 - 启动器

cd /d "%~dp0"

echo.
echo  ============================================
echo    拾光集市 · 校园二手交易平台
echo    正在启动服务，请稍候...
echo  ============================================
echo.

echo  [1/3] 启动后端 (Flask)...
start "拾光集市-后端" cmd /k "cd /d "%~dp0" && uv run python app.py"

echo  [2/3] 启动前端 (Vite)...
start "拾光集市-前端" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo  [3/3] 等待服务就绪 (约 8 秒)...
timeout /t 8 /nobreak >nul

start http://localhost:5173

echo.
echo  ✓ 已在浏览器打开拾光集市！
echo  ✓ 管理员账号: 00000001 / admin12345
echo.
echo  关闭本窗口不影响运行。
echo  停止服务: 关闭「后端」和「前端」两个窗口即可。
echo.
timeout /t 5 >nul