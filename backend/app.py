"""FeedBack SENA - API (FastAPI + PostgreSQL).

Ejecutar:  uvicorn app:app --reload --port 8000
"""
import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

import routes_auth
from compat import router
import routes_api  # noqa: F401  (registra las rutas en el router)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Clave de sesión / tokens: debe ser fija para que no se invaliden al reiniciar.
SESSION_SECRET = os.getenv("SESSION_SECRET")
if not SESSION_SECRET:
    SESSION_SECRET = os.urandom(24).hex()
    print("AVISO: define SESSION_SECRET en el .env (las sesiones se perderán al reiniciar).")
routes_auth.set_secret_key(SESSION_SECRET)

app = FastAPI(title="Feedback SENA API")

# En Render (variable RENDER presente) la cookie de sesión solo viaja por HTTPS.
EN_RENDER = "RENDER" in os.environ
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET,
                   same_site="lax", https_only=EN_RENDER)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def evitar_cache(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = (
        "no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0"
    )
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


app.include_router(router)

# Fotos de instructores, logos, etc.
os.makedirs(os.path.join(BASE_DIR, "static", "img", "instructores"), exist_ok=True)
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")


# ---------------------------------------------------------------------------
# Frontend (React compilado): un solo servicio sirve la API y la interfaz.
# build.sh genera frontend/dist; en desarrollo se usa `npm run dev` (Vite).
# ---------------------------------------------------------------------------
DIST_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend", "dist"))


@app.get("/api/health", include_in_schema=False)
def health():
    """Ruta de comprobación para Render (Health Check Path)."""
    return {"status": "ok"}


@app.get("/{ruta:path}", include_in_schema=False)
def servir_frontend(ruta: str):
    if ruta.startswith(("api/", "static/")) or ruta in ("api", "static"):
        return JSONResponse({"message": "Recurso no encontrado."}, status_code=404)
    if os.path.isdir(DIST_DIR):
        candidato = os.path.abspath(os.path.join(DIST_DIR, ruta))
        # evita salir de la carpeta dist (path traversal)
        if ruta and candidato.startswith(DIST_DIR + os.sep) and os.path.isfile(candidato):
            return FileResponse(candidato)
        return FileResponse(os.path.join(DIST_DIR, "index.html"))
    return JSONResponse(
        {"message": "Frontend no compilado. En desarrollo ejecuta `npm run dev` en /frontend."},
        status_code=404)
