# Feedback SENA — React + FastAPI + PostgreSQL

Actualizado a la versión más reciente del proyecto original (Flask): modelo sin
`ficha`/`programaformacion`/`competencia`, carga masiva con sincronización,
formularios por trimestre con preguntas propias, comentario obligatorio,
reporte PDF por trimestre, recuperación de contraseña por correo, etc.

## 1. Base de datos (PostgreSQL)
```bash
createdb -U postgres FeedBack
psql -U postgres -d FeedBack -f database/feedback_postgres.sql
```
HeidiSQL también sirve: sesión de tipo *PostgreSQL (TCP/IP)* → abrir la base
`FeedBack` → *Archivo > Cargar archivo SQL*.

Usuarios de ejemplo del script: admin `1020304050` / `admin1020304050`;
instructor `1023377746` / `instructor1023377746`;
aprendiz `1024507392` / `aprendiz1024507392`.

## 2. Backend
```bash
cd backend
python -m venv venv && venv\Scripts\activate      # Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                             # y completa tus datos (DB, correo, SESSION_SECRET)
uvicorn app:app --reload --port 8000
```
Documentación interactiva de la API: http://localhost:8000/docs

## 3. Frontend
```bash
cd frontend
npm install
npm run dev        # http://localhost:5173  (el proxy de Vite envía /api y /static al backend)
```

## Notas
- Las credenciales de correo van en `backend/.env`, no en el código. Usa una
  contraseña de aplicación nueva (la que estaba escrita en el proyecto
  original conviene revocarla).
- Trimestre activo: `USAR_FECHA_DISPOSITIVO` en `backend/helpers.py`
  (False = el que el admin marque como activo; True = según la fecha de hoy).
- Un aprendiz solo ve instructores si hay un formulario activo del trimestre
  activo cuyo período incluya la fecha de hoy (crea uno desde el panel admin).
- `backend/compat.py` conserva la lógica del original (rutas escritas al estilo
  Flask) sobre FastAPI.
