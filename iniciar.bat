@echo off
title Servidor Quiz
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Criando ambiente virtual...
    py -m venv .venv
    echo Instalando dependencias...
    .venv\Scripts\python.exe -m pip install -r requirements.txt
)

echo Abrindo navegador...
start "" http://127.0.0.1:5000

echo Iniciando servidor...
.venv\Scripts\python.exe app.py
pause