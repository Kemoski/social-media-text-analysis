@echo off
rem ==== Tum analizi calistirir: Ogrenci 1 -> 5 (yaklasik 10 dakika) ====
rem Olceklenebilirlik deneyi uzun surdugu (~25 dk) icin atlanir; sonuclari reports/tables/s5_olcek_*.csv icinde hazirdir.
rem Deneyi de calistirmak icin:  CALISTIR.bat tam
chcp 65001 > nul
cd /d "%~dp0"
if "%SMA_VENV%"=="" set SMA_VENV=C:\dev\venvs\sma311
set PYTHONIOENCODING=utf-8
if not exist data\raw\training.1600000.processed.noemoticon.csv (
  echo Veri bulunamadi. Once KURULUM.bat calistirin.
  pause & exit /b 1
)
if /i "%1"=="tam" (
  "%SMA_VENV%\Scripts\python.exe" src\run_all.py 2> nul
) else (
  "%SMA_VENV%\Scripts\python.exe" src\run_all.py --olcek-atla 2> nul
)
echo.
echo Bitti. Sonuclar: reports\   SQL konsolu: SQL_KONSOL.bat
pause
