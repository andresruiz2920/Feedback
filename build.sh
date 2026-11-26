#!/usr/bin/env bash
# Build de Render: se ejecuta en cada despliegue.
set -o errexit

echo "==> 1/3 Compilando el frontend (React + Vite)"
cd frontend
npm install --no-audit --no-fund
npm run build
cd ..

echo "==> 2/3 Instalando dependencias de Python"
pip install -r backend/requirements.txt

echo "==> 3/3 Inicializando la base de datos y el administrador"
cd backend
python init_db.py
