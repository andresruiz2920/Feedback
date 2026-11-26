"""Inicializa la base de datos en el despliegue (equivale al `migrate` + `createsuperuser` de Django).

- Si la BD está VACÍA aplica database/feedback_schema.sql (solo estructura).
  Con LOAD_DEMO_DATA=true aplica database/feedback_postgres.sql (estructura + datos de ejemplo).
- Si ya tiene tablas NO la toca (es seguro ejecutarlo en cada despliegue).
- Crea el administrador inicial si ADMIN_USERNAME y ADMIN_PASSWORD están definidos
  y ese usuario aún no existe.
"""
import os
import sys

from database import conectar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def leer_sql(nombre):
    ruta = os.path.join(RAIZ, "database", nombre)
    with open(ruta, encoding="utf-8") as f:
        # se descartan metacomandos de psql (\restrict, \connect, ...)
        return "\n".join(l for l in f.read().split("\n") if not l.startswith("\\"))


def main():
    conn = conectar()
    conn.autocommit = True
    cur = conn.cursor()

    cur.execute("SELECT to_regclass('public.administracion')")
    existe = cur.fetchone()[0] is not None

    if not existe:
        demo = os.getenv("LOAD_DEMO_DATA", "").lower() in ("1", "true", "yes", "si")
        archivo = "feedback_postgres.sql" if demo else "feedback_schema.sql"
        print(f"[init_db] Base vacía: aplicando {archivo} ...")
        cur.execute(leer_sql(archivo))
        # el script vacía el search_path de la sesión: se restablece
        cur.execute("SET search_path TO public")
        print("[init_db] Esquema creado.")
    else:
        print("[init_db] La base ya tiene tablas: no se modifica el esquema.")

    usuario = os.getenv("ADMIN_USERNAME", "").strip()
    clave = os.getenv("ADMIN_PASSWORD", "")
    if not usuario or not clave:
        print("[init_db] ADMIN_USERNAME / ADMIN_PASSWORD no definidos: no se crea administrador.")
    else:
        cur.execute('SELECT 1 FROM administracion WHERE nombreusuario = %s', (usuario,))
        if cur.fetchone():
            print(f"[init_db] El administrador '{usuario}' ya existe.")
        else:
            cur.execute(
                'INSERT INTO administracion (nombres, apellidos, numdoc, correo, "contraseña", nombreusuario) '
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (os.getenv("ADMIN_NOMBRES", "Administrador"),
                 os.getenv("ADMIN_APELLIDOS", "SENA"),
                 os.getenv("ADMIN_DOC", usuario),
                 os.getenv("ADMIN_EMAIL", f"{usuario}@feedback.local"),
                 clave, usuario))
            print(f"[init_db] Administrador '{usuario}' creado.")

    cur.close()
    conn.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # el despliegue debe fallar de forma visible
        print("[init_db] ERROR:", e)
        sys.exit(1)
