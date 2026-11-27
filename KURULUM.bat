@echo off
rem ==== Proje kurulumu (Windows) ====
rem 1) Java 17 kontrolu  2) Python 3.11 sanal ortami  3) Paketler  4) Veri setinin indirilmesi
rem Sanal ortam ASCII karakterli bir yola kurulur (Spark, Turkce karakterli yollarda calismaz).
chcp 65001 > nul
cd /d "%~dp0"
if "%SMA_VENV%"=="" set SMA_VENV=C:\dev\venvs\sma311

echo [1/4] Java kontrol ediliyor...
if "%JAVA_HOME%"=="" (
  echo HATA: JAVA_HOME tanimli degil. Java 17 kurun, ornegin:
  echo     winget install EclipseAdoptium.Temurin.17.JDK
  echo Kurulumdan sonra yeni bir pencerede bu dosyayi tekrar calistirin.
  pause & exit /b 1
)
"%JAVA_HOME%\bin\java.exe" -version

echo [2/4] Python 3.11 sanal ortami: %SMA_VENV%
if exist "%SMA_VENV%\Scripts\python.exe" goto venv_hazir
where uv > nul 2>&1
if errorlevel 1 goto py_launcher
uv venv --seed --python 3.11 "%SMA_VENV%"
goto venv_hazir
:py_launcher
py -3.11 -m venv "%SMA_VENV%"
:venv_hazir
if not exist "%SMA_VENV%\Scripts\python.exe" (
  echo HATA: Python 3.11 bulunamadi. https://www.python.org/downloads/release/python-3119/ adresinden kurun
  echo veya uv kurun: powershell -c "irm https://astral.sh/uv/install.ps1 ^| iex"
  pause & exit /b 1
)

echo [3/4] Paketler kuruluyor (pyspark ~317 MB, birkac dakika surebilir)...
"%SMA_VENV%\Scripts\python.exe" -m pip install -q --upgrade pip
"%SMA_VENV%\Scripts\python.exe" -m pip install -q -r requirements.txt || (pause & exit /b 1)

echo [4/4] Veri seti indiriliyor...
set PYTHONIOENCODING=utf-8
"%SMA_VENV%\Scripts\python.exe" src\veri_indir.py || (pause & exit /b 1)

echo.
echo Kurulum tamam. Simdi CALISTIR.bat ile analizi calistirin (yaklasik 10 dakika).
pause
