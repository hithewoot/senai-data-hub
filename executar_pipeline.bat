@echo off
title Pipeline ETL - WorldSkills

echo ======================================
echo INICIANDO PIPELINE ETL WORLDSKILLS
echo ======================================
echo.

cd /d "%~dp0"

echo Ativando ambiente virtual...
call .venv\Scripts\activate

echo.
echo Executando pipeline completo...
python -m app.run_pipeline

echo.
echo ======================================
echo PROCESSO FINALIZADO
echo ======================================
echo.

pause