@echo off
REM Unified startup script:
REM 1) choose backend (mongodb/sqlite)
REM 2) ensure Mongo service is ready when needed
REM 3) migrate + import seed + runserver

set PYTHON_EXE=python
if exist "F:\Anaconda\envs\ai25\python.exe" set PYTHON_EXE=F:\Anaconda\envs\ai25\python.exe

REM Default backend is mongodb.
if "%STREAM_DATA_BACKEND%"=="" set STREAM_DATA_BACKEND=mongodb
if /I "%~1"=="mongo" set STREAM_DATA_BACKEND=mongodb
if /I "%~1"=="mongodb" set STREAM_DATA_BACKEND=mongodb
if /I "%~1"=="sqlite" set STREAM_DATA_BACKEND=sqlite

REM Default Mongo connection env.
if "%MONGODB_URI%"=="" set MONGODB_URI=mongodb://127.0.0.1:27017
if "%MONGODB_DB%"=="" set MONGODB_DB=website_news_analysis
if "%MONGODB_COLLECTION%"=="" set MONGODB_COLLECTION=stream_payload

echo STREAM_DATA_BACKEND=%STREAM_DATA_BACKEND%
if /I "%STREAM_DATA_BACKEND%"=="mongodb" (
  REM Try to auto-start MongoDB service before Django commands.
  %PYTHON_EXE% mongo_bootstrap.py
  if errorlevel 1 (
    echo MongoDB bootstrap failed. Fallback to sqlite for this run.
    set STREAM_DATA_BACKEND=sqlite
  ) else (
    set MONGO_BOOTSTRAP_DONE=1
  )
)

REM Django relational DB migration.
%PYTHON_EXE% manage.py migrate
if errorlevel 1 goto :fail

REM Seed stream payload into selected backend from CSV.
%PYTHON_EXE% manage.py import_stream_csv
if errorlevel 1 goto :fail

REM Start web server.
%PYTHON_EXE% manage.py runserver
if errorlevel 1 goto :fail
goto :eof

:fail
echo Startup aborted due to previous error.
exit /b 1
