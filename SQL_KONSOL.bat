@echo off
rem Spark SQL konsolunu acar. Cift tiklayin ya da PowerShell'de .\SQL_KONSOL.bat yazin.
chcp 65001 > nul
cd /d "%~dp0"
if "%SMA_VENV%"=="" set SMA_VENV=C:\dev\venvs\sma311
set PYTHONIOENCODING=utf-8
if not exist data\interim\tweets_clean.parquet (
  echo Temiz veri bulunamadi. Once KURULUM.bat, sonra CALISTIR.bat calistirin.
  pause & exit /b 1
)
"%SMA_VENV%\Scripts\python.exe" src\sql_calistir.py konsol 2> nul
pause
