"""Autenticación, recuperación de contraseña y dashboards (API JSON para React).

Portado desde el proyecto original (Flask). En el original estas rutas
devolvían HTML (render_template); aquí devuelven JSON y es React quien dibuja
las pantallas.
"""
import os
from datetime import datetime, timedelta

from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature

from compat import route, request, session, jsonify
from database import ejecutar
from helpers import obtener_trimestre_activo
from mailer import enviar_correo, render_plantilla

SECRET_KEY = os.getenv("SESSION_SECRET") or os.urandom(24).hex()
SALT_RECUPERACION = "recuperar-password-seva"
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
LOGO_URL = os.getenv("MAIL_LOGO_URL", "")


def set_secret_key(valor):
    global SECRET_KEY
    SECRET_KEY = valor


# =========================================================
# LOGIN / SESIÓN / LOGOUT
# =========================================================
@route("/api/login", methods=["POST"])
def login():
    datos = request.get_json() or {}
    identificacion = (datos.get("identificacion") or "").strip()
    contrasena = datos.get("contrasena") or ""

    if not identificacion or not contrasena:
        return jsonify({"success": False,
                        "message": "Número de identificación y contraseña son obligatorios."}), 400

    # Detectar automáticamente el tipo de usuario mediante su número de documento.
    rol = None
    usuario = ejecutar(
        "SELECT * FROM administracion WHERE NumDoc = %s AND \"contraseña\" = %s",
        (identificacion, contrasena), fetchone=True)
    if usuario:
        rol = "admin"
    else:
        usuario = ejecutar(
            "SELECT * FROM instructor WHERE NumDoc = %s AND Contrasena = %s",
            (identificacion, contrasena), fetchone=True)
        if usuario:
            rol = "instructor"
        else:
            usuario = ejecutar(
                "SELECT * FROM aprendiz WHERE NumDoc = %s AND Contrasena = %s",
                (identificacion, contrasena), fetchone=True)
            if usuario:
                rol = "aprendiz"

    if not usuario:
        return jsonify({"success": False,
                        "message": "Número de identificación o contraseña incorrectos."}), 401

    session.clear()
    session["rol"] = rol
    session["identificacion"] = identificacion

    if rol == "aprendiz":
        session["id_aprendiz"] = usuario["idaprendiz"]
        session["nombre"] = f"{usuario['nombres']} {usuario['apellidos']}"
        # La ficha y el programa viven directamente en la tabla aprendiz.
        session["ficha"] = str(usuario.get("numeroficha") or "")
        session["programa"] = usuario.get("programa") or ""
    elif rol == "instructor":
        session["id_instructor"] = usuario["idinstructor"]
        session["nombre"] = f"{usuario['nombres']} {usuario['apellidos']}"
        session["programa"] = "Instructor SENA"
        session["foto_url"] = usuario.get("foto_url") or ""
    elif rol == "admin":
        session["id_admin"] = usuario["idadmin"]
        session["nombre"] = f"{usuario['nombres']} {usuario['apellidos']}"
        session["programa"] = "Administrador SENA"

    return jsonify({"success": True, "rol": rol, "nombre": session.get("nombre")})


@route("/api/session")
def obtener_sesion():
    rol = session.get("rol")
    if not rol:
        return jsonify({"autenticado": False})
    return jsonify({
        "autenticado": True,
        "rol": rol,
        "nombre": session.get("nombre"),
        "identificacion": session.get("identificacion"),
    })


@route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True})


# =========================================================
# RECUPERAR CONTRASEÑA - Enviar correo con enlace
# =========================================================
@route("/api/recuperar-password", methods=["POST"])
def recuperar_password():
    try:
        datos = request.get_json()
        if not datos:
            return jsonify({"success": False, "message": "No se recibieron los datos."}), 400

        documento = (datos.get("documento") or "").strip()
        correo = (datos.get("correo") or "").strip()

        if not documento:
            return jsonify({"success": False, "message": "Debes ingresar tu número de documento."}), 400
        if not correo:
            return jsonify({"success": False, "message": "Debes ingresar tu correo electrónico."}), 400
        if "@" not in correo or "." not in correo:
            return jsonify({"success": False, "message": "Ingresa un correo electrónico válido."}), 400

        rol = None
        usuario_datos = {}

        aprendiz = ejecutar(
            """SELECT a.IdAprendiz, a.Nombres, a.Apellidos, a.NumDoc,
                      a.NumeroFicha, a.Programa
               FROM aprendiz a
               WHERE a.NumDoc = %s AND a.Correo = %s""",
            (documento, correo), fetchone=True)

        if aprendiz:
            rol = "aprendiz"
            usuario_datos = {
                "nombre": f"{aprendiz['nombres']} {aprendiz['apellidos']}",
                "documento": aprendiz["numdoc"],
                "ficha": aprendiz["numeroficha"] if aprendiz["numeroficha"] else "N/A",
                "programa": aprendiz["programa"] if aprendiz["programa"] else "",
            }

        if not rol:
            # El instructor puede usar su correo personal o su correo @SENA.
            instructor = ejecutar(
                """SELECT IdInstructor, Nombres, Apellidos, NumDoc
                   FROM instructor
                   WHERE NumDoc = %s
                     AND (Correo_Personal = %s OR Correo_Sena = %s)""",
                (documento, correo, correo), fetchone=True)
            if instructor:
                rol = "instructor"
                usuario_datos = {
                    "nombre": f"{instructor['nombres']} {instructor['apellidos']}",
                    "documento": instructor["numdoc"],
                    "ficha": None,
                    "programa": "",
                }

        if not rol:
            return jsonify({"success": False,
                            "message": "Documento y correo no coinciden con ninguna cuenta."}), 200

        serializer = URLSafeTimedSerializer(SECRET_KEY)
        token = serializer.dumps({"documento": documento, "rol": rol}, salt=SALT_RECUPERACION)

        tabla = "aprendiz" if rol == "aprendiz" else "instructor"
        expiracion = datetime.now() + timedelta(hours=1)
        ejecutar(
            f"""UPDATE {tabla}
               SET token_recuperacion = %s, token_expiracion = %s
               WHERE NumDoc = %s""",
            (token, expiracion, documento))

        # El enlace apunta a la pantalla de React /restablecer-password/<token>
        enlace = f"{FRONTEND_URL}/restablecer-password/{token}"

        fila_ficha = ""
        if rol == "aprendiz" and usuario_datos.get("ficha"):
            fila_ficha = f"""
                            <tr>
                                <td style="padding: 4px 0; color: #005a28; font-size: 14px;">
                                    <strong>📚 Ficha:</strong>
                                </td>
                                <td style="padding: 4px 0; color: #005a28; font-size: 14px;">
                                    {usuario_datos['ficha']} — {usuario_datos.get('programa', '')}
                                </td>
                            </tr>
            """

        html = render_plantilla(
            "correo_recuperacion.html",
            logo_url=LOGO_URL,
            rol=rol.capitalize(),
            nombre=usuario_datos["nombre"],
            documento=usuario_datos["documento"],
            fila_ficha=fila_ficha,
            enlace=enlace,
        )
        enviado = enviar_correo(correo, "FeedBack - Recuperación de contraseña", html)
        if not enviado:
            return jsonify({"success": False,
                            "message": "Ocurrió un error al enviar el correo. Intenta de nuevo más tarde."}), 200

        return jsonify({
            "success": True,
            "message": "Se ha enviado un correo con las instrucciones para restablecer tu contraseña. "
                       "Revisa tu bandeja de entrada (y la carpeta de spam).",
        }), 200

    except Exception as e:
        print("Error en recuperación:", e)
        return jsonify({"success": False,
                        "message": "Ocurrió un error al enviar el correo. Intenta de nuevo más tarde."}), 200


# =========================================================
# RESTABLECER CONTRASEÑA (validar token / guardar nueva contraseña)
# =========================================================
def _validar_token(token):
    """Devuelve (datos_token, usuario_datos, error)."""
    serializer = URLSafeTimedSerializer(SECRET_KEY)
    try:
        datos = serializer.loads(token, salt=SALT_RECUPERACION, max_age=3600)
    except SignatureExpired:
        return None, None, "El enlace ha expirado. Solicita uno nuevo desde el login."
    except BadSignature:
        return None, None, "El enlace no es válido o ha sido alterado."

    documento = datos.get("documento")
    rol = datos.get("rol")
    tabla = "aprendiz" if rol == "aprendiz" else "instructor"

    resultado = ejecutar(
        f"SELECT token_recuperacion, token_expiracion FROM {tabla} WHERE NumDoc = %s",
        (documento,), fetchone=True)

    if not resultado or resultado.get("token_recuperacion") != token:
        return None, None, "El enlace ya fue utilizado o no es válido."

    if resultado.get("token_expiracion") and resultado["token_expiracion"] < datetime.now():
        return None, None, "El enlace ha expirado. Solicita uno nuevo desde el login."

    usuario_datos = {}
    if rol == "aprendiz":
        ap = ejecutar(
            """SELECT Nombres, Apellidos, NumDoc, NumeroFicha, Programa
               FROM aprendiz WHERE NumDoc = %s""", (documento,), fetchone=True)
        if ap:
            usuario_datos = {
                "nombre": f"{ap['nombres']} {ap['apellidos']}",
                "documento": ap["numdoc"],
                "ficha": ap["numeroficha"] if ap["numeroficha"] else "N/A",
                "programa": ap["programa"] if ap["programa"] else "",
            }
    else:
        ins = ejecutar(
            "SELECT Nombres, Apellidos, NumDoc FROM instructor WHERE NumDoc = %s",
            (documento,), fetchone=True)
        if ins:
            usuario_datos = {
                "nombre": f"{ins['nombres']} {ins['apellidos']}",
                "documento": ins["numdoc"],
                "ficha": None,
                "programa": "",
            }
    return datos, usuario_datos, None


@route("/api/restablecer-password/<token>", methods=["GET"])
def restablecer_password_validar(token):
    datos, usuario_datos, error = _validar_token(token)
    if error:
        return jsonify({"valido": False, "message": error})
    return jsonify({"valido": True, "rol": datos.get("rol"),
                    "documento": datos.get("documento"), "usuario_datos": usuario_datos})


@route("/api/restablecer-password/<token>", methods=["POST"])
def restablecer_password_guardar(token):
    datos, _, error = _validar_token(token)
    if error:
        return jsonify({"success": False, "message": error}), 400

    cuerpo = request.get_json() or {}
    nueva = (cuerpo.get("nueva_contrasena") or "").strip()
    confirmar = (cuerpo.get("confirmar_contrasena") or "").strip()

    if not nueva or not confirmar:
        return jsonify({"success": False, "message": "Debes completar ambos campos."}), 400
    if nueva != confirmar:
        return jsonify({"success": False, "message": "Las contraseñas no coinciden."}), 400
    if len(nueva) < 6:
        return jsonify({"success": False,
                        "message": "La contraseña debe tener al menos 6 caracteres."}), 400

    tabla = "aprendiz" if datos.get("rol") == "aprendiz" else "instructor"
    ejecutar(
        f"""UPDATE {tabla}
           SET Contrasena = %s, token_recuperacion = NULL, token_expiracion = NULL
           WHERE NumDoc = %s""",
        (nueva, datos.get("documento")))

    return jsonify({
        "success": True,
        "message": "Tu contraseña ha sido actualizada correctamente. "
                   "Ya puedes iniciar sesión con tu nueva contraseña.",
    })


# =========================================================
# DASHBOARDS (aprendiz / instructor / admin)
# =========================================================
@route("/api/aprendiz/dashboard")
def aprendiz_dashboard():
    if session.get("rol") != "aprendiz":
        return jsonify({"success": False, "message": "No autorizado."}), 403

    id_aprendiz = session.get("id_aprendiz")
    # La ficha del aprendiz ahora es su número de ficha (cadena), guardado
    # en la sesión al iniciar sesión. Es la clave para enlazar con las
    # asignaciones de instructor (asignacion_instructor.numeroficha).
    numero_ficha = session.get("ficha")

    # Verificar estado del aprendiz
    estado_aprendiz = ejecutar(
        "SELECT estado FROM aprendiz WHERE IdAprendiz = %s",
        (id_aprendiz,), fetchone=True
    )
    estado = estado_aprendiz["estado"] if estado_aprendiz else "En formación"

    # Obtener trimestre activo
    trimestre = obtener_trimestre_activo()
    id_trimestre = trimestre["idtrimestre"] if trimestre else None
    nombre_trimestre = trimestre["nombretrimestre"] if trimestre else "N/A"

    # Obtener formulario de evaluación activo del trimestre actual
    formulario = None
    if trimestre:
        formulario = ejecutar(
            """SELECT idformulario, fecha_inicio, fecha_fin
               FROM formulario_evaluacion
               WHERE estado = TRUE
                 AND idtrimestre = %s
                 AND CURRENT_DATE BETWEEN fecha_inicio AND fecha_fin
               ORDER BY fecha_creacion DESC
               LIMIT 1""",
            (trimestre["idtrimestre"],), fetchone=True
        )

    # Obtener criterios del formulario activo
    criterios_formulario = []
    if formulario:
        criterios_formulario = ejecutar(
            """SELECT c.idcriterio, c.textocriterio
               FROM formulario_criterio fc
               JOIN criterio c ON fc.idcriterio = c.idcriterio
               WHERE fc.idformulario = %s
               ORDER BY c.idcriterio""",
            (formulario["idformulario"],), fetchall=True
        )

    instructores = []
    puede_evaluar = False

    # Solo aprendices "En formación" pueden evaluar
    if id_trimestre and numero_ficha and formulario and estado == "En formación":
        puede_evaluar = True
        instructores = ejecutar("""
            SELECT i.IdInstructor AS id, i.Nombres || ' ' || i.Apellidos AS nombre,
                   ai.NumeroFicha AS ficha,
                   i.Foto_URL AS imagen
            FROM asignacion_instructor ai
            JOIN instructor i ON ai.IdInstructor = i.IdInstructor
            WHERE ai.NumeroFicha = %s AND ai.idtrimestre = %s AND ai.Habilitado = TRUE
        """, (numero_ficha, id_trimestre), fetchall=True)

        # Verificar si ya evaluó a cada instructor
        for inst in instructores:
            ev = ejecutar(
                """SELECT idevaluacion, fecha FROM evaluacion 
                   WHERE IdAprendiz = %s AND IdInstructor = %s AND idtrimestre = %s""",
                (id_aprendiz, inst["id"], id_trimestre), fetchone=True
            )
            inst["evaluado"] = ev is not None
            inst["fecha_evaluacion"] = str(ev["fecha"]) if ev and ev.get("fecha") else None

    # ===== INSTRUCTORES DE TRIMESTRES ANTERIORES =====
    instructores_anteriores = []
    if id_trimestre and numero_ficha and trimestre and trimestre.get("fechainicio"):
        instructores_anteriores = ejecutar("""
            SELECT 
                i.IdInstructor AS id,
                i.Nombres || ' ' || i.Apellidos AS nombre,
                ai.NumeroFicha AS ficha,
                i.Foto_URL AS imagen,
                t.NombreTrimestre AS trimestre
            FROM asignacion_instructor ai
            JOIN instructor i ON ai.IdInstructor = i.IdInstructor
            JOIN trimestre t ON ai.idtrimestre = t.idtrimestre
            WHERE ai.NumeroFicha = %s 
              AND t.FechaFin < %s
              AND ai.Habilitado = TRUE
            ORDER BY t.FechaInicio DESC
        """, (numero_ficha, trimestre["fechainicio"]), fetchall=True)
    return jsonify({
        "nombre": session.get("nombre"),
        "identificacion": session.get("identificacion"),
        "ficha": session.get("ficha"),
        "programa": session.get("programa"),
        "trimestre": nombre_trimestre,
        "instructores": instructores or [],
        "instructores_anteriores": instructores_anteriores or [],
        "puede_evaluar": puede_evaluar,
        "formulario": formulario,
        "criterios_formulario": criterios_formulario,
        "estado_aprendiz": estado,
    })


@route("/api/instructor/dashboard")
def instructor_dashboard():
    if session.get("rol") != "instructor":
        return jsonify({"success": False, "message": "No autorizado."}), 403

    id_instructor = session.get("id_instructor")

    # ===== TRIMESTRE ACTIVO =====
    trimestre_activo = obtener_trimestre_activo()
    id_trimestre_activo = trimestre_activo["idtrimestre"] if trimestre_activo else None
    nombre_trimestre = trimestre_activo["nombretrimestre"] if trimestre_activo else "N/A"

    # Fichas/competencias asignadas a este instructor.
    # Las tablas ficha y programaformacion ya no existen: la ficha se
    # identifica por su número (asignacion_instructor.numeroficha) y el
    # nombre del programa se toma de los aprendices de esa ficha.
    asignaciones = ejecutar("""
        SELECT ai.NumeroFicha,
               t.NombreTrimestre, ai.NumeroFicha AS ficha_num,
               ai.idtrimestre
        FROM asignacion_instructor ai
        JOIN trimestre t ON ai.idtrimestre = t.idtrimestre
        WHERE ai.IdInstructor = %s AND ai.Habilitado = TRUE
    """, (id_instructor,), fetchall=True)

    fichas_data = {}
    for a in asignaciones:
        ficha_key = str(a["numeroficha"])

        # Solo mostrar evaluaciones del trimestre ACTIVO
        if a["idtrimestre"] != id_trimestre_activo:
            continue

        # Estadísticas — SOLO aprendices "En formación" cuentan
        stats = ejecutar("""
            SELECT AVG(de.Calificacion) as promedio, COUNT(DISTINCT e.idevaluacion) as total
            FROM evaluacion e
            JOIN detalle_evaluacion de ON e.idevaluacion = de.IdEvaluacion
            JOIN aprendiz ap ON e.IdAprendiz = ap.IdAprendiz
            WHERE e.IdInstructor = %s AND e.idtrimestre = %s
              AND ap.NumeroFicha = %s
              AND ap.estado = 'En formación'::TipoEstadoAprendiz
        """, (id_instructor, a["idtrimestre"], a["numeroficha"]), fetchone=True)

        
        promedio = float(stats["promedio"]) if stats and stats["promedio"] else 0.0
        total = stats["total"] if stats else 0

        # Comentarios recientes — SOLO de aprendices "En formación"
        comentarios_db = ejecutar("""
            SELECT e.idevaluacion, e.comentario, COALESCE(AVG(de.Calificacion), 0) as promedio_cal
            FROM evaluacion e
            LEFT JOIN detalle_evaluacion de ON e.idevaluacion = de.IdEvaluacion
            JOIN aprendiz ap ON e.IdAprendiz = ap.IdAprendiz
            WHERE e.IdInstructor = %s AND e.idtrimestre = %s AND ap.NumeroFicha = %s
              AND e.comentario IS NOT NULL AND e.comentario != ''
              AND ap.estado = 'En formación'::TipoEstadoAprendiz
            GROUP BY e.idevaluacion, e.comentario
            ORDER BY e.fecha DESC LIMIT 5
        """, (id_instructor, a["idtrimestre"], a["numeroficha"]), fetchall=True)

        comentarios = []
        for c in comentarios_db:
            promedio = float(c["promedio_cal"]) if c["promedio_cal"] else 0.0
            estrellas = max(1, min(5, int(promedio)))
            if promedio >= 4:
                tipo = "positivo"
            elif promedio >= 3:
                tipo = "neutro"
            else:
                tipo = "negativo"

            comentarios.append({
                "estrellas": estrellas,
                "texto": c["comentario"],
                "tipo": tipo
            })

        # Obtener aprendices asignados a esta ficha — SOLO "En formación"
        aprendices_rows = ejecutar(
            """SELECT Nombres, Apellidos FROM aprendiz 
               WHERE NumeroFicha = %s AND estado = 'En formación'::TipoEstadoAprendiz
               ORDER BY Nombres, Apellidos""",
            (a["numeroficha"],), fetchall=True
        )

        
        cantidad_aprendices = len(aprendices_rows) if aprendices_rows else 0
        aprendices_lista = [f"{r['nombres']} {r['apellidos']}" for r in aprendices_rows] if aprendices_rows else []

        # ===== ESTADÍSTICAS POR CRITERIO (para esta ficha/trimestre) =====
        por_criterio = ejecutar("""
            SELECT c.idcriterio, c.textocriterio,
                   COALESCE(AVG(de.calificacion), 0) AS promedio,
                   COUNT(de.calificacion) AS total
            FROM evaluacion e
            JOIN detalle_evaluacion de ON e.idevaluacion = de.idevaluacion
            JOIN criterio c ON de.idcriterio = c.idcriterio
            JOIN aprendiz ap ON e.idaprendiz = ap.idaprendiz
            WHERE e.idinstructor = %s AND e.idtrimestre = %s
              AND ap.numeroficha = %s
              AND ap.estado = 'En formación'::TipoEstadoAprendiz
            GROUP BY c.idcriterio, c.textocriterio
            ORDER BY c.idcriterio
        """, (id_instructor, a["idtrimestre"], a["numeroficha"]), fetchall=True)

        por_criterio_lista = []
        for c in por_criterio:
            por_criterio_lista.append({
                "id": c["idcriterio"],
                "texto": c["textocriterio"],
                "promedio": round(float(c["promedio"]), 1),
                "total": c["total"]
            })

        # ===== DISTRIBUCIÓN DE CALIFICACIONES 1-5 =====
        dist_rows = ejecutar("""
            SELECT de.calificacion, COUNT(*) AS cantidad
            FROM evaluacion e
            JOIN detalle_evaluacion de ON e.idevaluacion = de.idevaluacion
            JOIN aprendiz ap ON e.idaprendiz = ap.idaprendiz
            WHERE e.idinstructor = %s AND e.idtrimestre = %s
              AND ap.numeroficha = %s
              AND ap.estado = 'En formación'::TipoEstadoAprendiz
            GROUP BY de.calificacion
            ORDER BY de.calificacion
        """, (id_instructor, a["idtrimestre"], a["numeroficha"]), fetchall=True)

        distribucion = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        for d in dist_rows:
            distribucion[d["calificacion"]] = d["cantidad"]

        # El nombre del programa ahora vive en los aprendices de la ficha
        # (ya no existe la tabla programaformacion). Tomamos el de cualquier
        # aprendiz de esa ficha.
        prog_row = ejecutar(
            """SELECT Programa FROM aprendiz
               WHERE NumeroFicha = %s AND Programa IS NOT NULL AND Programa != ''
               LIMIT 1""",
            (a["numeroficha"],), fetchone=True
        )
        nombre_programa = prog_row["programa"] if prog_row else ""

        fichas_data[ficha_key] = {
            "programa": nombre_programa,
            "promedio": round(promedio, 1),
            "total": total,
            "porcentaje": min(int((promedio / 5) * 100), 100),
            "rendimiento": "Excelente" if promedio >= 4 else "Bueno" if promedio >= 3 else "Regular",
            "mensaje": "¡Vas por buen camino! Sigue así." if promedio >= 4 else "Hay espacio para mejorar en la claridad de las explicaciones.",
            "comentarios": comentarios,
            "aprendices": cantidad_aprendices,
            "aprendices_lista": aprendices_lista,
            "por_criterio": por_criterio_lista,
            "distribucion": distribucion
        }
    return jsonify({
        "nombre": session.get("nombre"),
        "identificacion": session.get("identificacion"),
        "foto_url": session.get("foto_url", ""),
        "fichas_data": fichas_data,
        "trimestre": nombre_trimestre,
        "tiene_trimestre_activo": id_trimestre_activo is not None,
    })


@route("/api/admin/dashboard")
def admin_dashboard():
    if session.get("rol") != "admin":
        return jsonify({"success": False, "message": "No autorizado."}), 403

    total_aprendices = ejecutar("SELECT COUNT(*) as total FROM aprendiz", fetchone=True)
    total_instructores = ejecutar("SELECT COUNT(*) as total FROM instructor", fetchone=True)
    total_evaluaciones = ejecutar("SELECT COUNT(*) as total FROM evaluacion", fetchone=True)
    return jsonify({
        "nombre": session.get("nombre"),
        "identificacion": session.get("identificacion"),
        "total_aprendices": total_aprendices["total"] if total_aprendices else 0,
        "total_instructores": total_instructores["total"] if total_instructores else 0,
        "total_evaluaciones": total_evaluaciones["total"] if total_evaluaciones else 0,
    })
