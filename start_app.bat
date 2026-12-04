@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [UMT Tool] Dang tao moi truong ao Python (.venv)...
  python -m venv .venv
  if errorlevel 1 (
    echo Khong tim thay Python. Vui long cai dat Python 3.11+ truoc.
    pause
    exit /b 1
  )
  echo [UMT Tool] Dang cai dat thu vien trong requirements.txt...
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

echo [UMT Tool] Dang khoi dong giao dien Web tai http://127.0.0.1:8765 ...
".venv\Scripts\python.exe" -m src.umt_tool.web
if errorlevel 1 (
  echo [LOI] Khong the khoi dong Web UI. Vui long kiem tra thong bao loi o tren.
  pause
)
