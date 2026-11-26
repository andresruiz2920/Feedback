"""API del panel de administración, evaluaciones, cargas masivas y reportes.

Portado desde el proyecto original (Flask) conservando la lógica y las URLs.
"""
import csv
import io
import os
import re
import uuid
import unicodedata
from datetime import datetime, timedelta
import base64

import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import cm
from reportlab.lib import colors as rl_colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                Table, TableStyle, PageBreak)
from xml.sax.saxutils import escape as xml_escape

from compat import route, request, session, jsonify, send_file
from database import ejecutar
from helpers import *  # noqa: F401,F403  (utilidades de la carga masiva, fotos, correo)
from helpers import (
    CARPETA_FOTOS_INSTRUCTOR, RUTA_PUBLICA_FOTOS_INSTRUCTOR,
    EXTENSIONES_IMAGEN_PERMITIDAS, USAR_FECHA_DISPOSITIVO,
)

# API: CREAR APRENDIZ
# =========================================================
@route("/api/crear-aprendiz", methods=["POST"])
def crear_aprendiz():
    # FUNCIONALIDAD ELIMINADA: ya no se crean aprendices uno a uno.
    # Los aprendices se registran únicamente mediante la carga masiva
    # del reporte de SENA (ver /api/cargar-aprendices-csv).
    return jsonify({
        "success": False,
        "message": "La creación individual de aprendices fue eliminada. Usa la carga masiva."
    }), 410

# =========================================================
# API: CREAR INSTRUCTOR
# =========================================================
@route("/api/crear-instructor", methods=["POST"])
def crear_instructor():
    # FUNCIONALIDAD ELIMINADA: ya no se crean instructores uno a uno.
    # Los instructores se registran únicamente mediante la carga masiva
    # (ver /api/cargar-instructores-csv).
    return jsonify({
        "success": False,
        "message": "La creación individual de instructores fue eliminada. Usa la carga masiva."
    }), 410

# =========================================================
# API: EVALUAR INSTRUCTOR
# =========================================================
@route("/api/evaluar-instructor", methods=["POST"])
def evaluar_instructor():
    try:
        if session.get("rol") != "aprendiz":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No se recibieron datos."}), 400

        id_aprendiz = session.get("id_aprendiz")
        instructor_id = data.get("instructor_id")
        ratings = data.get("ratings", {})
        comentario = (data.get("comentario") or "").strip()

        if not instructor_id:
            return jsonify({"success": False, "message": "Falta el instructor."}), 400
        if not ratings:
            return jsonify({"success": False, "message": "Califica al menos un criterio."}), 400
        # El comentario es obligatorio: toda evaluación debe incluir una
        # observación escrita del aprendiz.
        if not comentario:
            return jsonify({"success": False, "message": "El comentario es obligatorio."}), 400

        # Obtener trimestre activo
        trimestre = obtener_trimestre_activo()
        if not trimestre:
            return jsonify({"success": False, "message": "No hay un trimestre activo."}), 400
        id_trimestre = trimestre["idtrimestre"]

        # Verificar que hay un formulario activo vigente para este trimestre
        formulario = ejecutar(
            """SELECT idformulario FROM formulario_evaluacion
               WHERE estado = TRUE AND idtrimestre = %s
                 AND CURRENT_DATE BETWEEN fecha_inicio AND fecha_fin
               ORDER BY fecha_creacion DESC LIMIT 1""",
            (id_trimestre,), fetchone=True
        )
        if not formulario:
            return jsonify({"success": False, "message": "No hay un período de evaluación activo para este trimestre."}), 400

        # Verificar si ya existe evaluación
        existe = ejecutar(
            """SELECT idevaluacion FROM evaluacion 
               WHERE IdAprendiz = %s AND IdInstructor = %s AND idtrimestre = %s""",
            (id_aprendiz, instructor_id, id_trimestre), fetchone=True
        )

        if existe:
            id_eval = existe["idevaluacion"]
            ejecutar(
                "UPDATE evaluacion SET comentario = %s, fecha = CURRENT_TIMESTAMP, evaluado = TRUE WHERE idevaluacion = %s",
                (comentario, id_eval)
            )
            ejecutar("DELETE FROM detalle_evaluacion WHERE IdEvaluacion = %s", (id_eval,))
        else:
            result = ejecutar(
                """INSERT INTO evaluacion (inicio, fin, comentario, evaluado, IdAprendiz, IdInstructor, idtrimestre)
                   VALUES (CURRENT_DATE, CURRENT_DATE, %s, TRUE, %s, %s, %s) RETURNING idevaluacion""",
                (comentario, id_aprendiz, instructor_id, id_trimestre), fetchone=True
            )
            id_eval = result["idevaluacion"]

        # Insertar detalles de evaluación (ratings viene como {idcriterio: calificacion})
        for id_criterio_str, calificacion in ratings.items():
            id_criterio = int(id_criterio_str)
            ejecutar(
                "INSERT INTO detalle_evaluacion (IdEvaluacion, IdCriterio, Calificacion) VALUES (%s, %s, %s)",
                (id_eval, id_criterio, int(calificacion))
            )

        return jsonify({"success": True, "message": "Evaluación guardada correctamente."})

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500

# =========================================================
# API: VER MI EVALUACIÓN (solo lectura para el aprendiz)
# =========================================================
@route("/api/mi-evaluacion/<int:id_instructor>", methods=["GET"])
def mi_evaluacion(id_instructor):
    try:
        if session.get("rol") != "aprendiz":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        id_aprendiz = session.get("id_aprendiz")
        trimestre = obtener_trimestre_activo()

        if not trimestre:
            return jsonify({"success": False, "message": "No hay un trimestre activo."}), 400

        id_trimestre = trimestre["idtrimestre"]

        eval_row = ejecutar(
            """SELECT idevaluacion, comentario, fecha FROM evaluacion 
               WHERE IdAprendiz = %s AND IdInstructor = %s AND idtrimestre = %s""",
            (id_aprendiz, id_instructor, id_trimestre), fetchone=True
        )

        if not eval_row:
            return jsonify({"success": False, "message": "Evaluación no encontrada."}), 404

        detalles = ejecutar(
            """SELECT de.IdCriterio, de.Calificacion, c.textocriterio
               FROM detalle_evaluacion de
               JOIN criterio c ON de.idcriterio = c.idcriterio
               WHERE de.IdEvaluacion = %s""",
            (eval_row["idevaluacion"],), fetchall=True
        )

        ratings = {}
        criterios_info = []
        for d in detalles:
            ratings[str(d["idcriterio"])] = d["calificacion"]
            criterios_info.append({
                "id": d["idcriterio"],
                "texto": d["textocriterio"],
                "calificacion": d["calificacion"]
            })

        return jsonify({
            "success": True,
            "ratings": ratings,
            "criterios": criterios_info,
            "comentario": eval_row["comentario"] or "",
            "fecha": str(eval_row["fecha"]) if eval_row.get("fecha") else None
        })

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500

# =========================================================
# API: CARGAR APRENDICES CSV
# =========================================================
@route("/api/cargar-aprendices-csv", methods=["POST"])
def cargar_aprendices_csv():
    """
    Carga masiva de aprendices a partir del archivo de reporte de SENA.
    Acepta .xls, .xlsx y .csv con la estructura del reporte 'Reporte de
    Aprendices' (ficha + programa en la misma celda, encabezados de tabla
    y filas de aprendices).

    El MISMO archivo sirve para CREAR, EDITAR y DAR DE BAJA:
      - Si la ficha NO existe aún en la base de datos -> PRIMERA carga
        (modo creación): se insertan los aprendices 'EN FORMACION' y se
        les envían las credenciales por correo.
      - Si la ficha YA existe -> SINCRONIZACIÓN: se compara cada aprendiz
        con lo que hay en la base y:
          * si cambió algún dato (nombres, apellidos, correo, tipo de doc,
            ficha, programa o estado) -> se ACTUALIZA (sin tocar la
            contraseña y sin reenviar correo);
          * si el reporte lo marca cancelado/retirado (cualquier estado
            distinto de 'EN FORMACION') -> se da de BAJA pasándolo a
            'Deserción' (borrado lógico: la fila se conserva para no perder
            sus evaluaciones);
          * si no cambió nada -> se deja igual;
          * si es un documento nuevo 'EN FORMACION' -> se crea + correo.

    Otras reglas:
      - La ficha y el programa se leen de la fila 'Ficha de Caracterización'.
      - La contraseña de cada aprendiz es: 'aprendiz' + número de documento.
      - No se usa la fecha de nacimiento ni la fecha del reporte.
    """
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        if "archivo" not in request.files:
            return jsonify({"success": False, "message": "No se envió ningún archivo."}), 400

        archivo = request.files["archivo"]
        if archivo.filename == "":
            return jsonify({"success": False, "message": "Nombre de archivo vacío."}), 400

        nombre = archivo.filename.lower()
        if not (nombre.endswith(".xls") or nombre.endswith(".xlsx") or nombre.endswith(".csv")):
            return jsonify({"success": False, "message": "Solo se permiten archivos .xls, .xlsx o .csv."}), 400

        id_admin = session.get("id_admin", 1)

        # 1) Leer el archivo del reporte de SENA
        numero_ficha, nombre_programa, aprendices = leer_archivo_aprendices_sena(archivo)

        if not aprendices:
            return jsonify({
                "success": True,
                "message": "No se encontraron aprendices 'EN FORMACION' en el archivo.",
                "creados": 0, "errores": 0, "detalle_errores": []
            })

        # 2) Ya NO se crean tablas ficha/programa: el número de ficha y el
        #    nombre del programa se guardan directamente en cada aprendiz.
        numero_ficha = str(numero_ficha).strip()
        nombre_programa = (nombre_programa or "").strip()

        # ¿La ficha ya existe en el sistema?
        #   - Si NO existe  -> PRIMERA carga de la ficha = CREACIÓN
        #     (se insertan los aprendices EN FORMACIÓN y se envían credenciales).
        #   - Si YA existe  -> la carga se interpreta como SINCRONIZACIÓN:
        #     se editan los datos que cambiaron y se dan de baja (Deserción)
        #     los que el reporte marca como cancelados/retirados. Los que
        #     siguen igual se dejan intactos y NO se reenvían correos.
        ficha_existente = ejecutar(
            "SELECT 1 FROM aprendiz WHERE NumeroFicha = %s LIMIT 1",
            (numero_ficha,), fetchone=True
        )
        modo = "sincronizacion" if ficha_existente else "creacion"

        def _estado_enum(estado_norm):
            # 'EN FORMACION' -> 'En formación'; cualquier otro estado del
            # reporte (CANCELADO, RETIRO VOLUNTARIO, TRASLADADO, etc.) -> 'Deserción'
            return "En formación" if estado_norm == "EN FORMACION" else "Deserción"

        creados = 0
        actualizados = 0
        dados_de_baja = 0
        sin_cambios = 0
        errores = 0
        correos_enviados = 0
        correos_fallidos = 0
        detalle_errores = []

        # 3) Recorrer cada aprendiz del reporte y decidir crear / editar / baja
        for ap in aprendices:
            try:
                num_doc = str(ap["numeroDocumento"]).strip()
                # Tipo de documento: debe coincidir con el ENUM TipoIdent (CC/TI/CE/...)
                tipo_doc = normalizar_texto(ap["tipoDocumento"]) or "CC"
                estado_norm = ap.get("estadoNorm", "")
                estado_db = _estado_enum(estado_norm)

                existente = ejecutar(
                    """SELECT idaprendiz, nombres, apellidos, correo, tipodoc,
                              numeroficha, programa, estado
                       FROM aprendiz WHERE NumDoc = %s""",
                    (num_doc,), fetchone=True
                )

                # -----------------------------------------------------------
                # CASO A: el aprendiz NO existe todavía -> posible creación
                # -----------------------------------------------------------
                if not existente:
                    # Solo se crean aprendices EN FORMACIÓN. Un aprendiz que ya
                    # aparece cancelado y que nunca estuvo en el sistema se ignora.
                    if estado_norm != "EN FORMACION":
                        continue

                    # Contraseña automática = 'aprendiz' + número de documento
                    password = "aprendiz" + num_doc
                    ejecutar("""
                        INSERT INTO aprendiz (Nombres, Apellidos, Correo, Contrasena,
                                              TipoDoc, NumDoc, IdAdmin, NumeroFicha,
                                              Programa, Estado)
                        VALUES (%s, %s, %s, %s, %s::TipoIdent, %s, %s, %s, %s,
                                %s::TipoEstadoAprendiz)
                    """, (
                        ap["nombre"], ap["apellido"], ap["correo"], password,
                        tipo_doc, num_doc, id_admin, numero_ficha,
                        nombre_programa, estado_db
                    ))
                    creados += 1

                    # Enviar credenciales SOLO en la creación (si hay correo válido).
                    correo_ap = (ap.get("correo") or "").strip()
                    if correo_ap and "@" in correo_ap and "." in correo_ap:
                        try:
                            enviado = enviar_correo_registro(
                                correo_ap,
                                {
                                    "nombre": ap["nombre"],
                                    "apellido": ap["apellido"],
                                    "password": password,
                                    "tipoDocumento": tipo_doc,
                                    "numeroDocumento": num_doc,
                                    "ficha": numero_ficha,
                                },
                                es_aprendiz=True,
                                raise_on_error=True,
                            )
                        except Exception as e:
                            enviado = False
                            detalle_errores.append(
                                f"Correo del aprendiz {num_doc}: {e}"
                            )
                        if enviado:
                            correos_enviados += 1
                        else:
                            correos_fallidos += 1
                    else:
                        correos_fallidos += 1
                        detalle_errores.append(
                            f"Aprendiz {num_doc}: el archivo no contiene un correo válido."
                        )
                    continue

                # -----------------------------------------------------------
                # CASO B: el aprendiz YA existe -> comparar y editar / dar de baja
                # -----------------------------------------------------------
                cambios = (
                    (existente["nombres"] or "") != ap["nombre"]
                    or (existente["apellidos"] or "") != ap["apellido"]
                    or (existente["correo"] or "") != ap["correo"]
                    or (existente["tipodoc"] or "") != tipo_doc
                    or (str(existente["numeroficha"] or "")) != numero_ficha
                    or (existente["programa"] or "") != nombre_programa
                    or (existente["estado"] or "") != estado_db
                )

                # Si todo sigue igual, se deja tal cual (no se toca nada).
                if not cambios:
                    sin_cambios += 1
                    continue

                paso_a_baja = (
                    (existente["estado"] or "") == "En formación"
                    and estado_db == "Deserción"
                )

                # Se actualizan los datos SIN tocar la contraseña (conserva sus
                # credenciales) y SIN reenviar correo: edición/baja no notifican.
                ejecutar("""
                    UPDATE aprendiz
                       SET Nombres = %s, Apellidos = %s, Correo = %s,
                           TipoDoc = %s::TipoIdent, NumeroFicha = %s,
                           Programa = %s, Estado = %s::TipoEstadoAprendiz
                     WHERE idaprendiz = %s
                """, (
                    ap["nombre"], ap["apellido"], ap["correo"], tipo_doc,
                    numero_ficha, nombre_programa, estado_db,
                    existente["idaprendiz"]
                ))

                if paso_a_baja:
                    dados_de_baja += 1
                else:
                    actualizados += 1

            except Exception as e:
                errores += 1
                detalle_errores.append(f"Documento {ap.get('numeroDocumento', '?')}: {str(e)}")

        if modo == "creacion":
            mensaje = (f"Primera carga de la ficha {numero_ficha} "
                       f"({nombre_programa or 'Sin programa'}). "
                       f"{creados} aprendices creados. "
                       f"Correos enviados: {correos_enviados}, no enviados: {correos_fallidos}.")
        else:
            mensaje = (f"Ficha {numero_ficha} ya registrada: sincronización. "
                       f"{creados} nuevos, {actualizados} actualizados, "
                       f"{dados_de_baja} dados de baja (Deserción), "
                       f"{sin_cambios} sin cambios. "
                       f"Correos enviados a nuevos: {correos_enviados}.")
        error_correo = next(
            (error for error in detalle_errores
             if error.startswith(("Correo del aprendiz ", "Aprendiz "))),
            None
        )
        if error_correo:
            mensaje += f" Detalle del correo: {error_correo[:240]}"

        return jsonify({
            "success": True,
            "modo": modo,
            "message": mensaje,
            "creados": creados,
            "actualizados": actualizados,
            "dados_de_baja": dados_de_baja,
            "sin_cambios": sin_cambios,
            "errores": errores,
            "correos_enviados": correos_enviados,
            "correos_fallidos": correos_fallidos,
            "detalle_errores": detalle_errores
        })

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500



# =========================================================
# API: CARGAR INSTRUCTORES CSV
# =========================================================
@route("/api/cargar-instructores-csv", methods=["POST"])
def cargar_instructores_csv():
    """
    Carga masiva de instructores desde un archivo .xls, .xlsx o .csv.

    El MISMO archivo sirve para CREAR, ACTUALIZAR y ELIMINAR (igual que la
    carga masiva de aprendices):
      - Documento que NO existe  -> se CREA y se le envían las credenciales.
      - Documento que YA existe y cambió algo (nombre, apellidos, tipo de
        documento, planta/contrato o alguno de los correos) -> se ACTUALIZA
        sin tocar la contraseña ni los tokens y SIN reenviar correo.
      - Documento que YA existe sin cambios -> se deja igual.
      - Instructor que YA NO aparece en el archivo -> se ELIMINA físicamente
        (en cascada: detalle_evaluacion -> evaluacion -> asignacion_instructor
        -> instructor), aunque ya hubiera sido evaluado.

    GUARD: si el archivo no trae ningún documento válido, NO se elimina nada.

    Reglas:
      - La contraseña de cada instructor es: 'instructor' + número de documento.
      - No se usa la fecha de nacimiento.
      - La competencia YA NO se maneja (se eliminó por completo).

    El archivo debe tener una fila de encabezados que contenga, como mínimo,
    una columna de número de documento y una columna de nombre.

    Formatos soportados:
      - Instructor.xlsx (SENA): columnas
        'NOMBRES Y APELLIDOS COMPLETOS' (se divide en nombres y apellidos),
        'NUMERO DOCUMENTO', 'PLANTA / CONTRATO',
        'CORREO ELECTRÓNICO PERSONAL' y 'CORREO ELECTRÓNICO @SENA.EDU.CO'.
      - Formato antiguo: columnas separadas 'Nombre'/'Nombres', 'Apellidos',
        'Tipo de Documento', 'Número de Documento' y 'Correo Electrónico'.

    Para el correo se prioriza el CORREO PERSONAL; si no hay, se usa el
    @SENA.EDU.CO; y si tampoco, el correo genérico (formato antiguo).
    """
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        if "archivo" not in request.files:
            return jsonify({"success": False, "message": "No se envió ningún archivo."}), 400

        archivo = request.files["archivo"]
        if archivo.filename == "":
            return jsonify({"success": False, "message": "Nombre de archivo vacío."}), 400

        nombre = archivo.filename.lower()
        if not (nombre.endswith(".xls") or nombre.endswith(".xlsx") or nombre.endswith(".csv")):
            return jsonify({"success": False, "message": "Solo se permiten archivos .xls, .xlsx o .csv."}), 400

        contenido = archivo.stream.read()

        # 1) Leer el archivo completo como tabla cruda
        if nombre.endswith(".csv"):
            texto = contenido.decode("utf-8-sig", errors="replace")
            df = pd.read_csv(io.StringIO(texto), header=None, dtype=str,
                             keep_default_na=False)
        elif nombre.endswith(".xlsx"):
            df = pd.read_excel(io.BytesIO(contenido), header=None, dtype=str,
                               engine="openpyxl")
        else:
            df = pd.read_excel(io.BytesIO(contenido), header=None, dtype=str,
                               engine="xlrd")
        df = df.fillna("")

        # 2) Buscar la fila de encabezados
        fila_encabezados = None
        for i in range(len(df)):
            celdas = [normalizar_texto(x) for x in df.iloc[i].tolist()]
            texto_fila = " ".join(celdas)
            if (
                "NUMERO DE DOCUMENTO" in texto_fila or 
                "NUMERO DOCUMENTO" in texto_fila or 
                "NUMERODOCUMENTO" in texto_fila or 
                "NUMDOC" in texto_fila
            ) and ("NOMBRE" in texto_fila or "NOMBRES" in texto_fila):
                fila_encabezados = i
                break

        if fila_encabezados is None:
            return jsonify({"success": False,
                            "message": "No se encontró la fila de encabezados (Número de Documento y Nombre)."}), 400

        encabezados = [normalizar_texto(x) for x in df.iloc[fila_encabezados].tolist()]

        def columna(*nombres_posibles):
            for nom in nombres_posibles:
                if nom in encabezados:
                    return encabezados.index(nom)
            return None

        col_tipo = columna("TIPO DE DOCUMENTO", "TIPO DOCUMENTO")
        col_doc = columna("NUMERO DE DOCUMENTO", "NUMERO DOCUMENTO")
        # Formato Instructor.xlsx: una sola columna con el nombre completo.
        col_nombre_completo = columna(
            "NOMBRES Y APELLIDOS COMPLETOS", "NOMBRE Y APELLIDOS COMPLETOS",
            "NOMBRES Y APELLIDOS", "NOMBRE Y APELLIDOS",
            "NOMBRE COMPLETO", "NOMBRES COMPLETOS"
        )
        # Formato antiguo: nombre y apellidos en columnas separadas.
        col_nombre = columna("NOMBRE", "NOMBRES")
        col_apellido = columna("APELLIDOS", "APELLIDO")

        # Correos: se buscan por el contenido del encabezado.
        #   - Correo PERSONAL  -> encabezado que contiene "PERSONAL".
        #   - Correo @SENA     -> encabezado que contiene "SENA".
        #   - Correo genérico  -> "CORREO ELECTRONICO" / "CORREO" (formato antiguo).
        col_correo_personal = None
        col_correo_sena = None
        for idx, h in enumerate(encabezados):
            if "CORREO" in h or "EMAIL" in h or "E-MAIL" in h:
                if "PERSONAL" in h and col_correo_personal is None:
                    col_correo_personal = idx
                elif "SENA" in h and col_correo_sena is None:
                    col_correo_sena = idx
        col_correo = columna("CORREO ELECTRONICO", "CORREO", "EMAIL", "E-MAIL")

        # Planta / contrato (formato Instructor.xlsx). Si no viene, queda NULL.
        col_planta = columna(
            "PLANTA / CONTRATO", "PLANTA/CONTRATO", "PLANTA CONTRATO",
            "PLANTA - CONTRATO", "PLANTA", "CONTRATO"
        )

        # Se exige el documento y, al menos, una columna de nombre
        # (combinada o la de nombre del formato antiguo).
        if col_doc is None or (col_nombre_completo is None and col_nombre is None):
            return jsonify({"success": False,
                            "message": "El archivo no tiene las columnas mínimas (Número de Documento y Nombre)."}), 400

        def dividir_nombre_completo(texto):
            """
            Divide 'NOMBRES Y APELLIDOS COMPLETOS' en (nombres, apellidos).
            Como el encabezado pone los nombres primero, se asume que los
            dos últimos tokens son los apellidos y el resto son los nombres.
            Casos: 1 token -> todo nombres; 2 -> 1 nombre + 1 apellido;
            3+ -> últimos 2 apellidos, el resto nombres.
            """
            partes = [p for p in str(texto).split() if p]
            if len(partes) == 0:
                return "", ""
            if len(partes) == 1:
                return partes[0], ""
            if len(partes) == 2:
                return partes[0], partes[1]
            return " ".join(partes[:-2]), " ".join(partes[-2:])

        creados = 0
        actualizados = 0
        eliminados = 0
        sin_cambios = 0
        errores = 0
        correos_enviados = 0
        correos_fallidos = 0
        detalle_errores = []
        id_admin = session.get("id_admin", 1)

        # Conjunto de documentos presentes en el archivo. Sirve para, al final,
        # eliminar físicamente los instructores que YA NO aparezcan en el
        # archivo (igual que la sincronización de aprendices).
        documentos_archivo = set()

        # 3) Recorrer el archivo: crear / actualizar cada instructor
        for i in range(fila_encabezados + 1, len(df)):
            fila = [str(x).strip() for x in df.iloc[i].tolist()]

            def celda(idx):
                if idx is None or idx >= len(fila):
                    return ""
                return fila[idx].strip()

            num_doc = celda(col_doc)

            # Resolver el nombre del instructor (columna combinada o separadas)
            if col_nombre_completo is not None:
                nombre_inst, apellido = dividir_nombre_completo(celda(col_nombre_completo))
            else:
                nombre_inst = celda(col_nombre)
                apellido = celda(col_apellido)

            if not num_doc or not nombre_inst:
                continue  # fila vacía -> se omite

            # Este documento sí aparece en el archivo: no debe eliminarse luego.
            documentos_archivo.add(num_doc)

            try:
                tipo_doc = normalizar_texto(celda(col_tipo)) if col_tipo is not None else "CC"
                tipo_doc = tipo_doc or "CC"

                # Planta/contrato y correos (NULL si vienen vacíos en el archivo).
                planta = celda(col_planta) or None
                correo_personal = celda(col_correo_personal) or None
                correo_sena = celda(col_correo_sena) or None
                correo_generico = celda(col_correo) or None
                # Para notificar se prioriza el PERSONAL; si no hay, el @SENA;
                # y si tampoco, el genérico del formato antiguo.
                correo_envio = correo_personal or correo_sena or correo_generico

                existente = ejecutar(
                    """SELECT IdInstructor, Nombres, Apellidos,
                              Planta_Contrato, Correo_Personal, Correo_Sena
                       FROM instructor WHERE NumDoc = %s""",
                    (num_doc,), fetchone=True
                )

                # -----------------------------------------------------------
                # CASO A: el instructor NO existe -> CREACIÓN + credenciales
                # -----------------------------------------------------------
                if not existente:
                    # Contraseña automática = 'instructor' + número de documento
                    password = "instructor" + num_doc
                    ejecutar("""
                        INSERT INTO instructor (Nombres, Apellidos, Planta_Contrato,
                                                Correo_Personal, Correo_Sena, Contrasena,
                                                NumDoc, IdAdmin)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        nombre_inst, apellido, planta,
                        correo_personal, correo_sena, password,
                        num_doc, id_admin
                    ))
                    creados += 1

                    # Los instructores nuevos SIEMPRE reciben sus credenciales
                    # (al correo con prioridad personal -> @SENA -> genérico).
                    if correo_envio and "@" in correo_envio and "." in correo_envio:
                        try:
                            enviado = enviar_correo_registro(
                                correo_envio,
                                {
                                    "nombre": nombre_inst,
                                    "apellido": apellido,
                                    "password": password,
                                    "tipoDocumento": tipo_doc,
                                    "numeroDocumento": num_doc,
                                },
                                es_aprendiz=False,
                                raise_on_error=True,
                            )
                        except Exception as e:
                            enviado = False
                            detalle_errores.append(
                                f"Correo del instructor {num_doc}: {e}"
                            )
                        if enviado:
                            correos_enviados += 1
                        else:
                            correos_fallidos += 1
                    else:
                        correos_fallidos += 1
                        detalle_errores.append(
                            f"Instructor {num_doc}: el archivo no contiene un correo válido."
                        )
                    continue

                # -----------------------------------------------------------
                # CASO B: el instructor YA existe -> comparar y actualizar
                # -----------------------------------------------------------
                cambios = (
                    (existente["nombres"] or "") != nombre_inst
                    or (existente["apellidos"] or "") != apellido
                    or (existente["planta_contrato"] or "") != (planta or "")
                    or (existente["correo_personal"] or "") != (correo_personal or "")
                    or (existente["correo_sena"] or "") != (correo_sena or "")
                )

                if not cambios:
                    sin_cambios += 1
                    continue

                # Se actualizan los datos SIN tocar la contraseña ni los tokens
                # y SIN reenviar correo (igual que la edición de aprendices).
                ejecutar("""
                    UPDATE instructor
                       SET Nombres = %s, Apellidos = %s,
                           Planta_Contrato = %s, Correo_Personal = %s, Correo_Sena = %s
                     WHERE IdInstructor = %s
                """, (
                    nombre_inst, apellido,
                    planta, correo_personal, correo_sena,
                    existente["idinstructor"]
                ))
                actualizados += 1

            except Exception as e:
                errores += 1
                detalle_errores.append(f"Documento {num_doc or '?'}: {str(e)}")

        # -----------------------------------------------------------------
        # 4) ELIMINAR físicamente los instructores que ya no aparecen en el
        #    archivo (aunque ya hayan sido evaluados). Se borra en cascada
        #    manual: detalle_evaluacion -> evaluacion -> asignacion_instructor
        #    -> instructor (mismo patrón que /api/instructor DELETE).
        #
        #    GUARD CRÍTICO: si el archivo no trajo NINGÚN documento válido,
        #    NO se elimina nada (evita un borrado masivo por un archivo vacío
        #    o mal formado).
        # -----------------------------------------------------------------
        if documentos_archivo:
            existentes_bd = ejecutar(
                "SELECT IdInstructor, NumDoc, foto_url FROM instructor",
                fetchall=True
            ) or []
            for inst in existentes_bd:
                if str(inst["numdoc"]) in documentos_archivo:
                    continue
                try:
                    idi = inst["idinstructor"]
                    # 1) Detalles de las evaluaciones recibidas por el instructor
                    ejecutar(
                        """DELETE FROM detalle_evaluacion
                           WHERE idevaluacion IN (
                               SELECT idevaluacion FROM evaluacion WHERE idinstructor = %s
                           )""",
                        (idi,)
                    )
                    # 2) Evaluaciones recibidas
                    ejecutar("DELETE FROM evaluacion WHERE idinstructor = %s", (idi,))
                    # 3) Asignaciones a fichas/trimestres
                    ejecutar("DELETE FROM asignacion_instructor WHERE idinstructor = %s", (idi,))
                    # 4) El instructor
                    ejecutar("DELETE FROM instructor WHERE IdInstructor = %s", (idi,))
                    # 5) Su foto de perfil del disco (si la tenía)
                    borrar_foto_instructor_si_existe(inst.get("foto_url"))
                    eliminados += 1
                except Exception as e:
                    errores += 1
                    detalle_errores.append(
                        f"No se pudo eliminar el documento {inst.get('numdoc', '?')}: {str(e)}"
                    )

        mensaje = (
            f"Sincronización completada. {creados} instructores nuevos, "
            f"{actualizados} actualizados, {eliminados} eliminados, "
            f"{sin_cambios} sin cambios. "
            f"Credenciales enviadas a nuevos: {correos_enviados}, no enviadas: {correos_fallidos}."
        )
        error_correo = next(
            (error for error in detalle_errores
             if error.startswith(("Correo del instructor ", "Instructor "))),
            None
        )
        if error_correo:
            mensaje += f" Detalle del correo: {error_correo[:240]}"

        return jsonify({
            "success": True,
            "message": mensaje,
            "creados": creados,
            "actualizados": actualizados,
            "eliminados": eliminados,
            "sin_cambios": sin_cambios,
            "errores": errores,
            "correos_enviados": correos_enviados,
            "correos_fallidos": correos_fallidos,
            "detalle_errores": detalle_errores
        })

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: CARGAR FICHAS CSV
# =========================================================
@route("/api/cargar-fichas-csv", methods=["POST"])
def cargar_fichas_csv():
    # FUNCIONALIDAD ELIMINADA: la tabla ficha ya no existe. El número de
    # ficha se guarda en cada aprendiz durante la carga masiva del reporte
    # de SENA (ver /api/cargar-aprendices-csv).
    return jsonify({
        "success": False,
        "message": "La carga de fichas fue eliminada. La ficha se registra con cada aprendiz."
    }), 410


# =========================================================
# API: CARGAR PROGRAMAS CSV
# =========================================================
@route("/api/cargar-programas-csv", methods=["POST"])
def cargar_programas_csv():
    # FUNCIONALIDAD ELIMINADA: la tabla programaformacion ya no existe. El
    # nombre del programa se guarda en cada aprendiz durante la carga masiva
    # del reporte de SENA (ver /api/cargar-aprendices-csv).
    return jsonify({
        "success": False,
        "message": "La carga de programas fue eliminada. El programa se registra con cada aprendiz."
    }), 410

# =========================================================
# API: LISTAR PROGRAMAS DE FORMACIÓN
# =========================================================
@route("/api/programas", methods=["GET"])
def listar_programas():
    try:
        # Las tablas programaformacion/ficha ya no existen. La lista de
        # programas se deriva de los programas distintos guardados en los
        # aprendices. El 'id' es el propio nombre del programa (cadena).
        programas = ejecutar(
            "SELECT DISTINCT Programa AS nombreprograma "
            "FROM aprendiz "
            "WHERE Programa IS NOT NULL AND Programa <> '' "
            "ORDER BY Programa",
            fetchall=True
        )
        resultado = []
        for p in programas:
            resultado.append({
                "id": p["nombreprograma"],
                "nombre": p["nombreprograma"]
            })
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify([]), 200

# =========================================================
# API: LISTAR NIVELES DE FORMACIÓN
# =========================================================
NIVELES_FORMACION = [
    "Operario", "Auxiliar", "Técnico", "Tecnólogo",
    "Especialización Técnica", "Especialización Tecnológica"
]


@route("/api/niveles", methods=["GET"])
def listar_niveles():
    """
    Devuelve los niveles de formación leídos directamente del ENUM
    TipoNivelFormacion (ya no existe la tabla nivelformacion).
    El 'id' es el propio nombre del nivel, porque el ENUM es el valor
    que se guarda en ficha.nivel.
    """
    try:
        niveles = ejecutar(
            "SELECT unnest(enum_range(NULL::TipoNivelFormacion)) AS nivel "
            "ORDER BY nivel",
            fetchall=True
        )
        if niveles:
            return jsonify([{"id": n["nivel"], "nombre": n["nivel"]} for n in niveles]), 200
    except Exception:
        pass
    return jsonify([{"id": n, "nombre": n} for n in NIVELES_FORMACION]), 200

# =========================================================
# API: CREAR PROGRAMA DE FORMACIÓN
# =========================================================
@route("/api/crear-programa", methods=["POST"])
def crear_programa():
    # FUNCIONALIDAD ELIMINADA: los programas se crean automáticamente
    # a partir del reporte de SENA durante la carga masiva de aprendices.
    return jsonify({
        "success": False,
        "message": "La creación manual de programas fue eliminada."
    }), 410

# =========================================================
# API: CREAR COMPETENCIA
# =========================================================
@route("/api/crear-competencia", methods=["POST"])
def crear_competencia():
    # FUNCIONALIDAD ELIMINADA: las competencias ya no se gestionan
    # ni se evalúan en el sistema.
    return jsonify({
        "success": False,
        "message": "La gestión de competencias fue eliminada."
    }), 410

# =========================================================
# API: CREAR FICHA
# =========================================================
@route("/api/crear-ficha", methods=["POST"])
def crear_ficha():
    # FUNCIONALIDAD ELIMINADA: las fichas se crean automáticamente
    # a partir del reporte de SENA durante la carga masiva de aprendices.
    return jsonify({
        "success": False,
        "message": "La creación manual de fichas fue eliminada."
    }), 410

# =========================================================
# API: LISTAR TRIMESTRES
# =========================================================
@route("/api/trimestres", methods=["GET"])
def listar_trimestres():
    try:
        trimestres = ejecutar(
            "SELECT idtrimestre, NombreTrimestre, FechaInicio, FechaFin, Estado "
            "FROM trimestre ORDER BY FechaInicio",
            fetchall=True
        )
        resultado = []
        for t in trimestres:
            resultado.append({
                "id": t["idtrimestre"],
                "nombre": t["nombretrimestre"],
                "fechaInicio": str(t["fechainicio"]),
                "fechaFin": str(t["fechafin"]),
                "estado": t["estado"]
            })
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify([]), 200

# =========================================================
# API: CREAR TRIMESTRE
# =========================================================
@route("/api/crear-trimestre", methods=["POST"])
def crear_trimestre():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No se recibieron datos."}), 400

        nombre = str(data.get("nombre", "")).strip()
        inicio = str(data.get("fechaInicio", "")).strip()
        fin = str(data.get("fechaFin", "")).strip()
        estado = data.get("estado", True)

        if not nombre or not inicio or not fin:
            return jsonify({"success": False, "message": "Nombre, fecha inicio y fecha fin son obligatorios."}), 400

        if fin < inicio:
            return jsonify({"success": False, "message": "La fecha de fin no puede ser anterior a la de inicio."}), 400

        existe = ejecutar(
            "SELECT idtrimestre FROM trimestre WHERE NombreTrimestre = %s",
            (nombre,), fetchone=True
        )
        if existe:
            return jsonify({"success": False, "message": "Ya existe un trimestre con ese nombre."}), 409

        # Si el nuevo trimestre es activo, desactivar los demás
        if estado:
            ejecutar("UPDATE trimestre SET Estado = FALSE WHERE Estado = TRUE")

        ejecutar("""
            INSERT INTO trimestre (NombreTrimestre, FechaInicio, FechaFin, Estado)
            VALUES (%s, %s, %s, %s)
        """, (nombre, inicio, fin, estado))

        return jsonify({"success": True, "message": "Trimestre creado correctamente."}), 201

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500

# =========================================================
# API: ACTIVAR/DESACTIVAR TRIMESTRE
# =========================================================
@route("/api/trimestre-toggle", methods=["PUT"])
def toggle_trimestre():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No se recibieron datos."}), 400

        id_trimestre = data.get("id")
        nuevo_estado = data.get("estado")  # TRUE para activar, FALSE para desactivar

        if id_trimestre is None or nuevo_estado is None:
            return jsonify({"success": False, "message": "Se requiere id y estado."}), 400

        # Verificar que existe
        trim = ejecutar(
            "SELECT idtrimestre FROM trimestre WHERE idtrimestre = %s",
            (int(id_trimestre),), fetchone=True
        )
        if not trim:
            return jsonify({"success": False, "message": "Trimestre no encontrado."}), 404

        # Si se va a activar, desactivar los demás (solo puede haber uno activo)
        if nuevo_estado:
            ejecutar("UPDATE trimestre SET Estado = FALSE WHERE Estado = TRUE")

        ejecutar(
            "UPDATE trimestre SET Estado = %s WHERE idtrimestre = %s",
            (bool(nuevo_estado), int(id_trimestre))
        )

        mensaje = "Trimestre activado" if nuevo_estado else "Trimestre desactivado"
        return jsonify({"success": True, "message": mensaje + " correctamente."}), 200

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500

# =========================================================
# API: LISTAR INSTRUCTORES (para el panel de admin)
# =========================================================
@route("/api/instructores", methods=["GET"])
def listar_instructores():
    try:
        instructores = ejecutar(
            """SELECT IdInstructor, Nombres, Apellidos, NumDoc,
                      Planta_Contrato, Correo_Personal, Correo_Sena, foto_url
               FROM instructor ORDER BY Nombres""",
            fetchall=True
        )
        resultado = []
        for i in instructores:
            # El correo que se muestra prioriza el personal; si no hay, el @SENA.
            correo = i["correo_personal"] or i["correo_sena"] or ""
            resultado.append({
                "id": i["idinstructor"],
                "nombre": f"{i['nombres']} {i['apellidos']}",
                "numDoc": i["numdoc"],
                "plantaContrato": i["planta_contrato"] or "",
                "correoPersonal": i["correo_personal"] or "",
                "correoSena": i["correo_sena"] or "",
                "correo": correo,
                "fotoUrl": i["foto_url"]
            })
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify([]), 200

# =========================================================
# API: LISTAR FICHAS
# =========================================================
@route("/api/fichas", methods=["GET"])
def listar_fichas():
    try:
        # Las tablas ficha/programaformacion ya no existen. La lista de fichas
        # se obtiene de los números de ficha distintos presentes en aprendiz.
        fichas = ejecutar(
            """SELECT a.NumeroFicha,
                      MAX(a.Programa) AS programa
               FROM aprendiz a
               WHERE a.NumeroFicha IS NOT NULL AND a.NumeroFicha != ''
               GROUP BY a.NumeroFicha
               ORDER BY a.NumeroFicha""",
            fetchall=True
        )
        resultado = []
        for f in (fichas or []):
            numero = str(f["numeroficha"])
            resultado.append({
                # 'id' y 'numero' comparten el número de ficha: ahora esa es la
                # única clave de la ficha en todo el sistema.
                "id": numero,
                "numero": numero,
                "inicio": "",
                "fin": "",
                "programa": f["programa"] or ""
            })
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify([]), 200

# =========================================================
# API: LISTAR COMPETENCIAS
# =========================================================
@route("/api/competencias", methods=["GET"])
def listar_competencias():
    # FUNCIONALIDAD ELIMINADA: las competencias ya no se gestionan
    # ni se evalúan en el sistema.
    return jsonify([]), 200

# =========================================================
# API: OBTENER COMPETENCIAS DE UN INSTRUCTOR
# =========================================================
@route("/api/instructor-competencias/<int:id_instructor>", methods=["GET"])
def instructor_competencias(id_instructor):
    # FUNCIONALIDAD ELIMINADA: las competencias ya no se gestionan
    # ni se evalúan en el sistema.
    return jsonify([]), 200

# =========================================================
# API: ASIGNAR INSTRUCTOR A FICHA
# =========================================================
@route("/api/asignar-instructor", methods=["POST"])
def asignar_instructor():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No se recibieron datos."}), 400

        # Nuevo esquema: trimestre + ficha + varios instructores.
        # La competencia ya NO interviene (la columna fue eliminada).
        id_trimestre = data.get("idTrimestre")
        numero_ficha = data.get("numeroFicha")
        # Acepta una lista (idInstructores) o un solo valor (idInstructor).
        ids_instructores = data.get("idInstructores")
        if not ids_instructores:
            uno = data.get("idInstructor")
            ids_instructores = [uno] if uno else []
        habilitado = data.get("habilitado", True)

        if not id_trimestre or not numero_ficha or not ids_instructores:
            return jsonify({"success": False, "message": "Trimestre, ficha y al menos un instructor son obligatorios."}), 400

        # La ficha ya no es una tabla: basta con que exista al menos un
        # aprendiz con ese número de ficha. Guardamos la ficha como cadena
        # directamente en asignacion_instructor.numeroficha.
        numero_ficha = str(numero_ficha)
        existe_ficha = ejecutar(
            "SELECT 1 FROM aprendiz WHERE NumeroFicha = %s LIMIT 1",
            (numero_ficha,), fetchone=True
        )
        if not existe_ficha:
            return jsonify({"success": False, "message": f"No existe ningún aprendiz con el número de ficha {numero_ficha}."}), 404

        # Verificar que el trimestre existe
        trim = ejecutar(
            "SELECT idtrimestre FROM trimestre WHERE idtrimestre = %s",
            (int(id_trimestre),), fetchone=True
        )
        if not trim:
            return jsonify({"success": False, "message": "Trimestre no encontrado."}), 404

        creadas = 0
        actualizadas = 0
        omitidas = []

        for raw_id in ids_instructores:
            try:
                id_instructor = int(raw_id)
            except (TypeError, ValueError):
                continue

            inst = ejecutar(
                "SELECT IdInstructor FROM instructor WHERE IdInstructor = %s",
                (id_instructor,), fetchone=True
            )
            if not inst:
                omitidas.append(str(raw_id))
                continue

            # Unique nuevo: (IdInstructor, NumeroFicha, idtrimestre).
            existe = ejecutar(
                """SELECT IdAsignacion FROM asignacion_instructor
                   WHERE IdInstructor = %s AND NumeroFicha = %s AND idtrimestre = %s""",
                (id_instructor, numero_ficha, int(id_trimestre)),
                fetchone=True
            )
            if existe:
                ejecutar(
                    "UPDATE asignacion_instructor SET Habilitado = %s WHERE IdAsignacion = %s",
                    (bool(habilitado), existe["idasignacion"])
                )
                actualizadas += 1
            else:
                ejecutar(
                    """INSERT INTO asignacion_instructor
                       (IdInstructor, NumeroFicha, idtrimestre, Habilitado)
                       VALUES (%s, %s, %s, %s)""",
                    (id_instructor, numero_ficha, int(id_trimestre), bool(habilitado))
                )
                creadas += 1

        partes = []
        if creadas:
            partes.append(f"{creadas} asignación(es) creada(s)")
        if actualizadas:
            partes.append(f"{actualizadas} actualizada(s)")
        mensaje = ", ".join(partes) if partes else "Sin cambios"
        if omitidas:
            mensaje += f". Instructores no encontrados: {', '.join(omitidas)}"

        return jsonify({"success": True, "message": mensaje + "."}), 201

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500

# =========================================================
# API: LISTAR ASIGNACIONES ACTUALES
# =========================================================
@route("/api/asignaciones", methods=["GET"])
def listar_asignaciones():
    try:
        asigs = ejecutar("""
            SELECT ai.IdAsignacion, ai.Habilitado,
                   i.Nombres || ' ' || i.Apellidos AS instructor,
                   i.NumDoc,
                   ai.NumeroFicha,
                   t.NombreTrimestre, t.Estado AS trimestre_activo
            FROM asignacion_instructor ai
            JOIN instructor i ON ai.IdInstructor = i.IdInstructor
            JOIN trimestre t ON ai.idtrimestre = t.idtrimestre
            ORDER BY t.FechaInicio DESC, i.Nombres
        """, fetchall=True)

        # El nombre del programa ahora vive en cada aprendiz; lo tomamos del
        # primer aprendiz que comparta ese número de ficha.
        resultado = []
        for a in asigs:
            numero = str(a["numeroficha"])
            prog_row = ejecutar(
                "SELECT Programa FROM aprendiz WHERE NumeroFicha = %s AND Programa IS NOT NULL LIMIT 1",
                (numero,), fetchone=True
            )
            resultado.append({
                "id": a["idasignacion"],
                "instructor": a["instructor"],
                "numDoc": a["numdoc"],
                "ficha": numero,
                "programa": (prog_row["programa"] if prog_row else "") or "",
                "trimestre": a["nombretrimestre"],
                "trimestreActivo": a["trimestre_activo"],
                "habilitado": a["habilitado"]
            })
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify([]), 200

# =========================================================
# API: ELIMINAR ASIGNACIÓN
# =========================================================
@route("/api/eliminar-asignacion/<int:id_asignacion>", methods=["DELETE"])
def eliminar_asignacion(id_asignacion):
    try:
        asig = ejecutar(
            "SELECT IdAsignacion FROM asignacion_instructor WHERE IdAsignacion = %s",
            (id_asignacion,), fetchone=True
        )
        if not asig:
            return jsonify({"success": False, "message": "Asignación no encontrada."}), 404

        ejecutar("DELETE FROM asignacion_instructor WHERE IdAsignacion = %s", (id_asignacion,))
        return jsonify({"success": True, "message": "Asignación eliminada correctamente."}), 200

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500

# =========================================================
# API: ASIGNAR COMPETENCIA A INSTRUCTOR
# =========================================================
@route("/api/asignar-competencia-instructor", methods=["POST"])
def asignar_competencia_instructor():
    # FUNCIONALIDAD ELIMINADA: las competencias ya no se gestionan
    # ni se evalúan en el sistema.
    return jsonify({
        "success": False,
        "message": "La gestión de competencias fue eliminada."
    }), 410

    # =========================================================
# API: ELIMINAR COMPETENCIA ASIGNADA A UN INSTRUCTOR
# =========================================================
@route("/api/competencia-instructor/<int:id_instructor>/<int:id_competencia>", methods=["DELETE"])
def eliminar_competencia_instructor(id_instructor, id_competencia):
    # FUNCIONALIDAD ELIMINADA: las competencias ya no se gestionan
    # ni se evalúan en el sistema.
    return jsonify({
        "success": False,
        "message": "La gestión de competencias fue eliminada."
    }), 410

# =========================================================
# API: ASIGNAR FICHA A INSTRUCTOR
# =========================================================
@route("/api/asignar-ficha-instructor", methods=["POST"])
def asignar_ficha_instructor():
    # FUNCIONALIDAD DEPRECADA: usar /api/asignar-instructor, que trabaja con
    # el número de ficha (cadena) y ya no depende de la tabla ficha ni de la
    # competencia. Se conserva la ruta solo para no romper llamadas antiguas.
    return jsonify({
        "success": False,
        "message": "Endpoint deprecado. Usa /api/asignar-instructor."
    }), 410

# =========================================================
# API: CARGAR ASIGNACIONES DE COMPETENCIAS A INSTRUCTORES CSV
# =========================================================
@route("/api/cargar-competencias-instructor-csv", methods=["POST"])
def cargar_competencias_instructor_csv():
    # FUNCIONALIDAD ELIMINADA: las competencias ya no se gestionan
    # ni se evalúan en el sistema.
    return jsonify({
        "success": False,
        "message": "La gestión de competencias fue eliminada."
    }), 410

# =========================================================
# API: CARGA MASIVA COMPETENCIAS A INSTRUCTOR CSV (por ID de competencia)
# =========================================================
@route("/api/cargar-competencias-instructor-id-csv", methods=["POST"])
def cargar_competencias_instructor_id_csv():
    # FUNCIONALIDAD ELIMINADA: las competencias ya no se gestionan
    # ni se evalúan en el sistema.
    return jsonify({
        "success": False,
        "message": "La gestión de competencias fue eliminada."
    }), 410

# =========================================================
# API: CARGAR ASIGNACIONES DE FICHAS A INSTRUCTORES CSV
# =========================================================
@route("/api/cargar-fichas-instructor-csv", methods=["POST"])
def cargar_fichas_instructor_csv():
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        if "archivo" not in request.files:
            return jsonify({"success": False, "message": "No se envió ningún archivo."}), 400

        archivo = request.files["archivo"]
        if archivo.filename == "":
            return jsonify({"success": False, "message": "Nombre de archivo vacío."}), 400
        if not archivo.filename.lower().endswith(".csv"):
            return jsonify({"success": False, "message": "Solo se permiten archivos CSV."}), 400

        stream = io.StringIO(archivo.stream.read().decode("utf-8-sig"))
        reader = csv.DictReader(stream)

        campos_req = ["numeroDocumentoInstructor", "numeroFicha"]

        creados = 0
        errores = 0
        detalle_errores = []
        omitidos = 0

        # Obtener trimestre activo una sola vez
        trim = obtener_trimestre_activo()
        if not trim:
            return jsonify({"success": False, "message": "No hay trimestre activo."}), 400
        id_trimestre = trim["idtrimestre"]

        for num_fila, fila in enumerate(reader, start=2):
            try:
                for c in campos_req:
                    if not fila.get(c):
                        raise ValueError(f"Falta el campo '{c}'")

                num_doc_inst = str(fila["numeroDocumentoInstructor"]).strip()
                numero_ficha = str(fila["numeroFicha"]).strip()

                # Buscar instructor por documento
                inst = ejecutar(
                    "SELECT IdInstructor FROM instructor WHERE NumDoc = %s",
                    (num_doc_inst,), fetchone=True
                )
                if not inst:
                    raise ValueError(f"Instructor con documento {num_doc_inst} no encontrado")
                id_instructor = inst["idinstructor"]

                # Validar ficha (ya no hay tabla ficha: debe existir al menos
                # un aprendiz con ese número de ficha). Se usa como cadena.
                existe_ficha = ejecutar(
                    "SELECT 1 FROM aprendiz WHERE NumeroFicha = %s LIMIT 1",
                    (numero_ficha,), fetchone=True
                )
                if not existe_ficha:
                    raise ValueError(f"Ficha {numero_ficha} no encontrada")

                # Verificar que no exista ya la asignación
                existe = ejecutar(
                    """SELECT IdAsignacion FROM asignacion_instructor 
                       WHERE IdInstructor = %s AND NumeroFicha = %s AND idtrimestre = %s""",
                    (id_instructor, numero_ficha, id_trimestre),
                    fetchone=True
                )
                if existe:
                    omitidos += 1
                    continue

                # Crear asignación
                ejecutar("""
                    INSERT INTO asignacion_instructor (IdInstructor, NumeroFicha, idtrimestre, Habilitado)
                    VALUES (%s, %s, %s, TRUE)
                """, (id_instructor, numero_ficha, id_trimestre))
                creados += 1

            except Exception as e:
                errores += 1
                detalle_errores.append(f"Fila {num_fila}: {str(e)}")

        mensaje = f"Carga completada. {creados} asignaciones creadas."
        if omitidos > 0:
            mensaje += f" {omitidos} omitidas (ya existían)."
        if errores > 0:
            mensaje += f" {errores} filas con error."

        return jsonify({
            "success": True,
            "message": mensaje,
            "creados": creados,
            "omitidos": omitidos,
            "errores": errores,
            "detalle_errores": detalle_errores
        })

    except UnicodeDecodeError:
        return jsonify({"success": False, "message": "Error de codificación. Guarda el archivo como CSV UTF-8."}), 400
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: CARGAR ASIGNACIONES DE INSTRUCTORES A FICHAS CSV
# =========================================================
@route("/api/cargar-asignaciones-instructor-csv", methods=["POST"])
def cargar_asignaciones_instructor_csv():
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        if "archivo" not in request.files:
            return jsonify({"success": False, "message": "No se envió ningún archivo."}), 400

        archivo = request.files["archivo"]
        if archivo.filename == "":
            return jsonify({"success": False, "message": "Nombre de archivo vacío."}), 400
        if not archivo.filename.lower().endswith(".csv"):
            return jsonify({"success": False, "message": "Solo se permiten archivos CSV."}), 400

        stream = io.StringIO(archivo.stream.read().decode("utf-8-sig"))
        reader = csv.DictReader(stream)

        campos_req = ["numeroDocumentoInstructor", "numeroFicha", "nombreTrimestre"]

        creados = 0
        errores = 0
        detalle_errores = []
        omitidos = 0

        for num_fila, fila in enumerate(reader, start=2):
            try:
                for c in campos_req:
                    if not fila.get(c):
                        raise ValueError(f"Falta el campo '{c}'")

                num_doc_inst = str(fila["numeroDocumentoInstructor"]).strip()
                numero_ficha = str(fila["numeroFicha"]).strip()
                nombre_trim = str(fila["nombreTrimestre"]).strip()

                # Buscar instructor por documento
                inst = ejecutar(
                    "SELECT IdInstructor FROM instructor WHERE NumDoc = %s",
                    (num_doc_inst,), fetchone=True
                )
                if not inst:
                    raise ValueError(f"Instructor con documento {num_doc_inst} no encontrado")
                id_instructor = inst["idinstructor"]

                # Validar ficha (ya no hay tabla ficha): debe existir al menos
                # un aprendiz con ese número de ficha. Se usa como cadena.
                existe_ficha = ejecutar(
                    "SELECT 1 FROM aprendiz WHERE NumeroFicha = %s LIMIT 1",
                    (numero_ficha,), fetchone=True
                )
                if not existe_ficha:
                    raise ValueError(f"Ficha {numero_ficha} no encontrada")

                # Buscar trimestre por nombre
                trim = ejecutar(
                    "SELECT idtrimestre, Estado FROM trimestre WHERE NombreTrimestre = %s",
                    (nombre_trim,), fetchone=True
                )
                if not trim:
                    raise ValueError(f"Trimestre '{nombre_trim}' no encontrado")
                id_trimestre = trim["idtrimestre"]

                # Verificar que no exista ya la asignación
                existe = ejecutar(
                    """SELECT IdAsignacion, Habilitado FROM asignacion_instructor 
                       WHERE IdInstructor = %s AND NumeroFicha = %s AND idtrimestre = %s""",
                    (id_instructor, numero_ficha, id_trimestre),
                    fetchone=True
                )
                if existe:
                    omitidos += 1
                    continue

                # Crear asignación
                ejecutar(
                    """INSERT INTO asignacion_instructor (IdInstructor, NumeroFicha, idtrimestre, Habilitado)
                       VALUES (%s, %s, %s, TRUE)""",
                    (id_instructor, numero_ficha, id_trimestre)
                )
                creados += 1

            except Exception as e:
                errores += 1
                detalle_errores.append(f"Fila {num_fila}: {str(e)}")

        mensaje = f"Carga completada. {creados} asignaciones creadas."
        if omitidos > 0:
            mensaje += f" {omitidos} omitidas (ya existían)."
        if errores > 0:
            mensaje += f" {errores} filas con error."

        return jsonify({
            "success": True,
            "message": mensaje,
            "creados": creados,
            "omitidos": omitidos,
            "errores": errores,
            "detalle_errores": detalle_errores
        })

    except UnicodeDecodeError:
        return jsonify({"success": False, "message": "Error de codificación. Guarda el archivo como CSV UTF-8."}), 400
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500

# =========================================================
# API: CARGAR COMPETENCIAS CSV
# =========================================================
@route("/api/cargar-competencias-csv", methods=["POST"])
def cargar_competencias_csv():
    # FUNCIONALIDAD ELIMINADA: las competencias ya no se gestionan
    # ni se evalúan en el sistema.
    return jsonify({
        "success": False,
        "message": "La gestión de competencias fue eliminada."
    }), 410

@route("/api/actualizar-foto-perfil", methods=["POST"])
def actualizar_foto_perfil():
    try:
        if session.get("rol") != "instructor":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        if "foto" not in request.files:
            return jsonify({"success": False, "message": "No se envió ningún archivo."}), 400

        archivo = request.files["foto"]
        foto_url, error_foto = guardar_foto_instructor(archivo)
        if error_foto:
            return jsonify({"success": False, "message": error_foto}), 400

        if not foto_url:
            return jsonify({"success": False, "message": "No se recibió ninguna imagen."}), 400

        id_instructor = session.get("id_instructor")
        if not id_instructor:
            return jsonify({"success": False, "message": "Sesión inválida."}), 400

        # Recuperar la foto anterior para borrarla del disco
        anterior = ejecutar(
            "SELECT foto_url FROM instructor WHERE IdInstructor = %s",
            (id_instructor,), fetchone=True
        )
        if anterior:
            borrar_foto_instructor_si_existe(anterior.get("foto_url"))

        # Actualizar en la base de datos
        ejecutar(
            "UPDATE instructor SET foto_url = %s WHERE IdInstructor = %s",
            (foto_url, id_instructor)
        )

        # Actualizar la sesión
        session["foto_url"] = foto_url

        return jsonify({"success": True, "message": "Foto actualizada correctamente.", "foto_url": foto_url})

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: ELIMINAR FOTO DE PERFIL DEL INSTRUCTOR (volver al avatar por defecto)
# =========================================================
@route("/api/eliminar-foto-perfil", methods=["POST"])
def eliminar_foto_perfil():
    try:
        if session.get("rol") != "instructor":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        id_instructor = session.get("id_instructor")
        if not id_instructor:
            return jsonify({"success": False, "message": "Sesión inválida."}), 400

        # Recuperar y borrar el archivo fisico
        instructor = ejecutar(
            "SELECT foto_url FROM instructor WHERE IdInstructor = %s",
            (id_instructor,), fetchone=True
        )
        if instructor:
            borrar_foto_instructor_si_existe(instructor.get("foto_url"))

        # Dejar la columna en NULL: la plantilla mostrara default-avatar.png
        ejecutar(
            "UPDATE instructor SET foto_url = NULL WHERE IdInstructor = %s",
            (id_instructor,)
        )

        session.pop("foto_url", None)

        return jsonify({
            "success": True,
            "message": "Foto eliminada. Se muestra el avatar por defecto.",
            "foto_url": None
        })

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500

# =========================================================
# API: OBTENER FOTO DE PERFIL DEL INSTRUCTOR
# =========================================================
@route("/api/mi-foto-perfil", methods=["GET"])
def mi_foto_perfil():
    try:
        if session.get("rol") != "instructor":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        id_instructor = session.get("id_instructor")
        if not id_instructor:
            return jsonify({"success": False, "message": "Sesión inválida."}), 400

        instructor = ejecutar(
            "SELECT foto_url FROM instructor WHERE IdInstructor = %s",
            (id_instructor,), fetchone=True
        )

        if not instructor:
            return jsonify({"success": False, "message": "Instructor no encontrado."}), 404

        return jsonify({"success": True, "foto_url": instructor.get("foto_url", "")})

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500

# =========================================================
# PARSER DE EXCEL: EXTRAER PREGUNTAS DEL FORMATO DE EVALUACIÓN
# =========================================================
# Reconoce preguntas con numeración decimal (p. ej. 1.1, 2.8, 4.5),
# omite las categorías (números enteros como 1, 2, "4.", "2 METODOLOGIA")
# e ignora celdas de encabezado tipo SI/NO. Tolera el número en la misma
# celda del texto ("2.8 El instructor...") o en celdas separadas.
_RE_DECIMAL_PREGUNTA = re.compile(r"^\s*(\d{1,2})\.(\d{1,2})(?!\d)\s*(.*)$", re.S)
_RE_ENTERO_CATEGORIA = re.compile(r"^\s*(\d{1,2})\.?\s*(?:\D.*)?$", re.S)


def _limpiar_texto_celda(valor):
    if valor is None:
        return ""
    texto = str(valor).replace("\n", " ").replace("\r", " ")
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def _primer_texto_valido(celdas):
    for celda in celdas:
        texto = _limpiar_texto_celda(celda)
        if not texto:
            continue
        if texto.upper() in ("SI", "NO", "SI.", "NO."):
            continue
        return texto
    return ""


def _pregunta_desde_fila(valores):
    # Localizar la primera celda con contenido (la que lleva el número)
    idx = None
    for i, celda in enumerate(valores):
        if _limpiar_texto_celda(celda) != "":
            idx = i
            break
    if idx is None:
        return None

    primera = valores[idx]
    resto = list(valores[idx + 1:])

    # Caso numérico puro (openpyxl entrega int/float)
    if isinstance(primera, (int, float)) and not isinstance(primera, bool):
        try:
            es_entero = float(primera).is_integer()
        except Exception:
            es_entero = False
        if es_entero:
            return None  # categoría -> se omite
        numero = ("%s" % primera).rstrip("0").rstrip(".")
        texto = _primer_texto_valido(resto)
        if len(texto) < 4:
            return None
        return {"numero": numero, "texto": texto}

    cadena = _limpiar_texto_celda(primera)
    if not cadena:
        return None

    coincidencia = _RE_DECIMAL_PREGUNTA.match(cadena)
    if coincidencia:
        numero = "%s.%s" % (coincidencia.group(1), coincidencia.group(2))
        inline = _limpiar_texto_celda(coincidencia.group(3))
        texto = inline if inline else _primer_texto_valido(resto)
        if len(texto) < 4:
            return None
        return {"numero": numero, "texto": texto}

    # Entero / categoría como "1", "4.", "2 METODOLOGIA" -> se omite
    return None


def extraer_preguntas_evaluacion(contenido_bytes):
    """Devuelve una lista de {numero, texto} a partir del Excel de evaluación."""
    import openpyxl
    libro = openpyxl.load_workbook(io.BytesIO(contenido_bytes), data_only=True)
    hoja = libro.active
    preguntas = []
    vistos = set()
    for fila in hoja.iter_rows(values_only=True):
        pregunta = _pregunta_desde_fila(list(fila))
        if not pregunta:
            continue
        clave = pregunta["texto"].lower()
        if clave in vistos:
            continue
        vistos.add(clave)
        preguntas.append(pregunta)
    return preguntas


# =========================================================
# API: PREVISUALIZAR PREGUNTAS DESDE EXCEL (sin guardar en BD)
# =========================================================
@route("/api/previsualizar-formulario-excel", methods=["POST"])
def previsualizar_formulario_excel():
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        archivo = request.files.get("archivo")
        if not archivo or archivo.filename == "":
            return jsonify({"success": False, "message": "Debes adjuntar un archivo Excel."}), 400

        nombre = (archivo.filename or "").lower()
        if not (nombre.endswith(".xlsx") or nombre.endswith(".xlsm")):
            return jsonify({"success": False, "message": "El archivo debe tener formato Excel (.xlsx)."}), 400

        contenido = archivo.read()
        if not contenido:
            return jsonify({"success": False, "message": "El archivo está vacío."}), 400

        try:
            preguntas = extraer_preguntas_evaluacion(contenido)
        except Exception as e:
            return jsonify({"success": False, "message": f"No se pudo leer el Excel: {str(e)}"}), 400

        if not preguntas:
            return jsonify({
                "success": False,
                "message": "No se detectaron preguntas en el archivo. Verifica que tenga la numeración (1.1, 1.2, ...)."
            }), 400

        return jsonify({"success": True, "preguntas": preguntas}), 200

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500

        # =========================================================
# API: CREAR FORMULARIO DE EVALUACIÓN
# =========================================================
@route("/api/crear-formulario", methods=["POST"])
def crear_formulario():
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No se recibieron datos."}), 400

        fecha_inicio = str(data.get("fechaInicio", "")).strip()
        fecha_fin = str(data.get("fechaFin", "")).strip()
        id_trimestre = data.get("idTrimestre")
        preguntas = data.get("preguntas", [])

        if not fecha_inicio or not fecha_fin:
            return jsonify({"success": False, "message": "Las fechas de inicio y fin son obligatorias."}), 400

        if fecha_fin < fecha_inicio:
            return jsonify({"success": False, "message": "La fecha de fin no puede ser anterior a la de inicio."}), 400

        if not id_trimestre:
            return jsonify({"success": False, "message": "Debes seleccionar un trimestre."}), 400

        # Verificar que el trimestre existe
        trim = ejecutar(
            "SELECT idtrimestre FROM trimestre WHERE idtrimestre = %s",
            (int(id_trimestre),), fetchone=True
        )
        if not trim:
            return jsonify({"success": False, "message": "El trimestre seleccionado no existe."}), 400

        # Normalizar y validar las preguntas recibidas (texto puro)
        textos = []
        for p in preguntas:
            if isinstance(p, dict):
                texto = str(p.get("texto", "")).strip()
            else:
                texto = str(p).strip()
            if texto:
                textos.append(texto)

        if not textos:
            return jsonify({"success": False, "message": "Debes agregar al menos una pregunta."}), 400

        id_admin = session.get("id_admin", 1)

        # Desactivar formularios anteriores del mismo trimestre (solo uno activo por trimestre)
        ejecutar(
            "UPDATE formulario_evaluacion SET estado = FALSE WHERE idtrimestre = %s AND estado = TRUE",
            (int(id_trimestre),)
        )

        # Crear formulario con idtrimestre
        result = ejecutar(
            """INSERT INTO formulario_evaluacion (fecha_inicio, fecha_fin, estado, idadmin, idtrimestre)
               VALUES (%s, %s, TRUE, %s, %s) RETURNING idformulario""",
            (fecha_inicio, fecha_fin, id_admin, int(id_trimestre)), fetchone=True
        )
        id_formulario = result["idformulario"]

        # Crear las preguntas (criterios) propias de este formulario y enlazarlas
        for texto in textos:
            nuevo = ejecutar(
                "INSERT INTO criterio (TextoCriterio) VALUES (%s) RETURNING idcriterio",
                (texto,), fetchone=True
            )
            ejecutar(
                "INSERT INTO formulario_criterio (idformulario, idcriterio) VALUES (%s, %s)",
                (id_formulario, nuevo["idcriterio"])
            )

        return jsonify({
            "success": True,
            "message": "Formulario de evaluación creado correctamente.",
            "id": id_formulario
        }), 201

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: OBTENER FORMULARIO ACTIVO CON CRITERIOS
# =========================================================
@route("/api/formulario-activo", methods=["GET"])
def formulario_activo():
    try:
        # Obtener trimestre activo
        trimestre = obtener_trimestre_activo()
        id_trimestre = trimestre["idtrimestre"] if trimestre else None

        if not id_trimestre:
            return jsonify({"success": False, "message": "No hay un trimestre activo."}), 404

        form = ejecutar(
            """SELECT idformulario, fecha_inicio, fecha_fin, fecha_creacion
               FROM formulario_evaluacion
               WHERE estado = TRUE
                 AND idtrimestre = %s
                 AND CURRENT_DATE BETWEEN fecha_inicio AND fecha_fin
               ORDER BY fecha_creacion DESC
               LIMIT 1""",
            (id_trimestre,), fetchone=True
        )

        if not form:
            return jsonify({"success": False, "message": "No hay un formulario de evaluación activo."}), 404

        # Obtener criterios del formulario
        criterios = ejecutar(
            """SELECT c.idcriterio, c.textocriterio
               FROM formulario_criterio fc
               JOIN criterio c ON fc.idcriterio = c.idcriterio
               WHERE fc.idformulario = %s
               ORDER BY c.idcriterio""",
            (form["idformulario"],), fetchall=True
        )

        return jsonify({
            "success": True,
            "formulario": {
                "id": form["idformulario"],
                "fechaInicio": str(form["fecha_inicio"]),
                "fechaFin": str(form["fecha_fin"]),
                "fechaCreacion": str(form["fecha_creacion"])
            },
            "criterios": [{"id": c["idcriterio"], "texto": c["textocriterio"]} for c in criterios]
        }), 200

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# CERRAR SESIÓN
# =========================================================

    # =========================================================
# API: LISTAR APRENDICES (para gestión del admin)
# =========================================================
@route("/api/aprendices", methods=["GET"])
def listar_aprendices_admin():
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403
        
        aprendices = ejecutar("""
            SELECT a.IdAprendiz, a.Nombres, a.Apellidos, a.NumDoc, a.Correo,
                   a.TipoDoc, a.Celular, a.estado,
                   a.NumeroFicha, a.Programa
            FROM aprendiz a
            ORDER BY a.Nombres, a.Apellidos
        """, fetchall=True)
        
        resultado = []
        for a in aprendices:
            resultado.append({
                "id": a["idaprendiz"],
                "nombre": f"{a['nombres']} {a['apellidos']}",
                "nombres": a["nombres"],
                "apellidos": a["apellidos"],
                "numDoc": a["numdoc"],
                "correo": a["correo"],
                "tipoDoc": a["tipodoc"],
                "celular": a["celular"],
                "estado": a["estado"],
                "ficha": str(a["numeroficha"]) if a["numeroficha"] else "",
                "programa": a["programa"] or ""
            })
        return jsonify({"success": True, "aprendices": resultado}), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# =========================================================
# API: OBTENER APRENDIZ POR ID
# =========================================================
@route("/api/aprendiz/<int:id_aprendiz>", methods=["GET"])
def obtener_aprendiz(id_aprendiz):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403
        
        a = ejecutar("""
            SELECT a.IdAprendiz, a.Nombres, a.Apellidos, a.NumDoc, a.Correo,
                   a.TipoDoc, a.Celular, a.estado,
                   a.NumeroFicha, a.Programa
            FROM aprendiz a
            WHERE a.IdAprendiz = %s
        """, (id_aprendiz,), fetchone=True)
        
        if not a:
            return jsonify({"success": False, "message": "Aprendiz no encontrado."}), 404
        
        return jsonify({
            "success": True,
            "aprendiz": {
                "id": a["idaprendiz"],
                "nombres": a["nombres"],
                "apellidos": a["apellidos"],
                "numDoc": a["numdoc"],
                "correo": a["correo"],
                "tipoDoc": a["tipodoc"],
                "celular": a["celular"],
                "estado": a["estado"],
                "ficha": str(a["numeroficha"]) if a["numeroficha"] else "",
                "programa": a["programa"] or ""
            }
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# =========================================================
# API: ACTUALIZAR APRENDIZ (sin contraseña)
# =========================================================
@route("/api/aprendiz/<int:id_aprendiz>", methods=["PUT"])
def actualizar_aprendiz(id_aprendiz):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403
        
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No se recibieron datos."}), 400
        
        existe = ejecutar(
            "SELECT IdAprendiz FROM aprendiz WHERE IdAprendiz = %s",
            (id_aprendiz,), fetchone=True
        )
        if not existe:
            return jsonify({"success": False, "message": "Aprendiz no encontrado."}), 404
        
        campos_req = ["nombre", "apellido", "correo",
                      "tipoDocumento", "numeroDocumento", "ficha"]
        for c in campos_req:
            if not data.get(c):
                return jsonify({"success": False, "message": f"El campo '{c}' es obligatorio."}), 400
        
        num_doc = str(data["numeroDocumento"]).strip()
        duplicado = ejecutar(
            "SELECT IdAprendiz FROM aprendiz WHERE NumDoc = %s AND IdAprendiz != %s",
            (num_doc, id_aprendiz), fetchone=True
        )
        if duplicado:
            return jsonify({"success": False, "message": "Ya existe otro usuario con ese número de documento."}), 409

        ficha_valor = str(data["ficha"]).strip()
        programa_valor = (data.get("programa") or "").strip()
        celular_valor = (data.get("celular") or "").strip()
        
        ejecutar("""
            UPDATE aprendiz 
            SET Nombres = %s, Apellidos = %s, Celular = %s,
                Correo = %s, TipoDoc = %s::TipoIdent, NumDoc = %s, 
                NumeroFicha = %s, Programa = %s, estado = %s::TipoEstadoAprendiz
            WHERE IdAprendiz = %s
        """, (
            data["nombre"], data["apellido"], celular_valor,
            data["correo"], data["tipoDocumento"], num_doc,
            ficha_valor, programa_valor, data.get("estado", "En formación"), id_aprendiz
        ))

        return jsonify({
            "success": True,
            "message": "Aprendiz actualizado correctamente."
        }), 200
        
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: ELIMINAR APRENDIZ
# =========================================================
@route("/api/aprendiz/<int:id_aprendiz>", methods=["DELETE"])
def eliminar_aprendiz(id_aprendiz):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        existe = ejecutar(
            "SELECT IdAprendiz FROM aprendiz WHERE IdAprendiz = %s",
            (id_aprendiz,), fetchone=True
        )
        if not existe:
            return jsonify({"success": False, "message": "Aprendiz no encontrado."}), 404

        # ===== Borrado definitivo: eliminar primero todo lo dependiente =====
        # 1) Detalles de evaluación de las evaluaciones del aprendiz
        ejecutar(
            """DELETE FROM detalle_evaluacion
               WHERE idevaluacion IN (
                   SELECT idevaluacion FROM evaluacion WHERE idaprendiz = %s
               )""",
            (id_aprendiz,)
        )
        # 2) Evaluaciones del aprendiz
        ejecutar("DELETE FROM evaluacion WHERE idaprendiz = %s", (id_aprendiz,))
        ejecutar("DELETE FROM aprendiz WHERE IdAprendiz = %s", (id_aprendiz,))

        return jsonify({"success": True, "message": "Aprendiz eliminado definitivamente."}), 200

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: CAMBIAR CONTRASEÑA (valida contraseña anterior)
# =========================================================
@route("/api/cambiar-password", methods=["POST"])
def cambiar_password():
    try:
        rol = session.get("rol")
        if not rol:
            return jsonify({"success": False, "message": "No autorizado."}), 403

        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No se recibieron datos."}), 400

        password_actual = data.get("passwordActual", "")
        password_nueva = data.get("passwordNueva", "")

        if not password_actual or not password_nueva:
            return jsonify({"success": False, "message": "Ambos campos son obligatorios."}), 400

        if len(password_nueva) < 6:
            return jsonify({"success": False, "message": "La nueva contraseña debe tener al menos 6 caracteres."}), 400

        # Tabla, columna de contraseña e id según el rol
        if rol == "admin":
            tabla, col_pass, col_id = "administracion", "contraseña", "idadmin"
            id_usuario = session.get("id_admin")
        elif rol == "instructor":
            tabla, col_pass, col_id = "instructor", "Contrasena", "idinstructor"
            id_usuario = session.get("id_instructor")
        else:  # aprendiz
            tabla, col_pass, col_id = "aprendiz", "Contrasena", "idaprendiz"
            id_usuario = session.get("id_aprendiz")

        # Validar que la contraseña actual sea correcta
        usuario = ejecutar(
            f"SELECT {col_pass} FROM {tabla} WHERE {col_id} = %s",
            (id_usuario,), fetchone=True
        )

        password_guardada = list(usuario.values())[0] if usuario else None

        if not usuario or password_guardada != password_actual:
            return jsonify({"success": False, "message": "La contraseña actual no es correcta."}), 400

        # Actualizar contraseña
        ejecutar(
            f"UPDATE {tabla} SET {col_pass} = %s WHERE {col_id} = %s",
            (password_nueva, id_usuario)
        )


        # Cerrar sesión automáticamente
        session.clear()

        return jsonify({
            "success": True,
            "message": "Contraseña actualizada correctamente.",
            "redirect": "/login"
        })

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: CAMBIAR ESTADO DE APRENDIZ
# =========================================================
@route("/api/aprendiz/<int:id_aprendiz>/estado", methods=["PUT"])
def cambiar_estado_aprendiz(id_aprendiz):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403
        
        data = request.get_json()
        if not data or "estado" not in data:
            return jsonify({"success": False, "message": "El campo 'estado' es obligatorio."}), 400
        
        nuevo_estado = data["estado"]
        if nuevo_estado not in ["En formación", "Deserción"]:
            return jsonify({"success": False, "message": "Estado inválido."}), 400
        
        existe = ejecutar(
            "SELECT IdAprendiz FROM aprendiz WHERE IdAprendiz = %s",
            (id_aprendiz,), fetchone=True
        )
        if not existe:
            return jsonify({"success": False, "message": "Aprendiz no encontrado."}), 404
        
        ejecutar(
            "UPDATE aprendiz SET estado = %s::TipoEstadoAprendiz WHERE IdAprendiz = %s",
            (nuevo_estado, id_aprendiz)
        )
        
        return jsonify({
            "success": True,
            "message": f"Estado actualizado a '{nuevo_estado}'."
        }), 200
        
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: OBTENER INSTRUCTOR POR ID
# =========================================================
@route("/api/instructor/<int:id_instructor>", methods=["GET"])
def obtener_instructor(id_instructor):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403
        
        i = ejecutar("""
            SELECT IdInstructor, Nombres, Apellidos, NumDoc,
                   Planta_Contrato, Correo_Personal, Correo_Sena,
                   foto_url
            FROM instructor
            WHERE IdInstructor = %s
        """, (id_instructor,), fetchone=True)
        
        if not i:
            return jsonify({"success": False, "message": "Instructor no encontrado."}), 404
        
        return jsonify({
            "success": True,
            "instructor": {
                "id": i["idinstructor"],
                "nombres": i["nombres"],
                "apellidos": i["apellidos"],
                "numDoc": i["numdoc"],
                "plantaContrato": i["planta_contrato"] or "",
                "correoPersonal": i["correo_personal"] or "",
                "correoSena": i["correo_sena"] or "",
                "fotoUrl": i["foto_url"]
            }
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# =========================================================
# API: ACTUALIZAR INSTRUCTOR (sin contraseña)
# =========================================================
@route("/api/instructor/<int:id_instructor>", methods=["PUT"])
def actualizar_instructor(id_instructor):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403
        
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No se recibieron datos."}), 400
        
        existe = ejecutar(
            "SELECT IdInstructor FROM instructor WHERE IdInstructor = %s",
            (id_instructor,), fetchone=True
        )
        if not existe:
            return jsonify({"success": False, "message": "Instructor no encontrado."}), 404
        
        # Campos obligatorios de la edición. El instructor ya no maneja tipo de
        # documento (la tabla no tiene esa columna), así que no se exige ni se
        # guarda; tampoco se pide la fecha de nacimiento ni un único correo:
        # ahora se editan planta/contrato y los dos correos.
        campos_req = ["nombre", "apellido", "numeroDocumento"]
        for c in campos_req:
            if not data.get(c):
                return jsonify({"success": False, "message": f"El campo '{c}' es obligatorio."}), 400
        
        num_doc = str(data["numeroDocumento"]).strip()
        duplicado = ejecutar(
            "SELECT IdInstructor FROM instructor WHERE NumDoc = %s AND IdInstructor != %s",
            (num_doc, id_instructor), fetchone=True
        )
        if duplicado:
            return jsonify({"success": False, "message": "Ya existe otro instructor con ese número de documento."}), 409

        # Planta/contrato y correos son opcionales: se guardan como NULL si vienen vacíos.
        planta = (data.get("plantaContrato") or "").strip() or None
        correo_personal = (data.get("correoPersonal") or "").strip() or None
        correo_sena = (data.get("correoSena") or "").strip() or None

        ejecutar("""
            UPDATE instructor 
            SET Nombres = %s, Apellidos = %s, Planta_Contrato = %s,
                Correo_Personal = %s, Correo_Sena = %s,
                NumDoc = %s
            WHERE IdInstructor = %s
        """, (
            data["nombre"], data["apellido"], planta,
            correo_personal, correo_sena,
            num_doc, id_instructor
        ))
        
        return jsonify({
            "success": True,
            "message": "Instructor actualizado correctamente."
        }), 200
        
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: ELIMINAR INSTRUCTOR
# =========================================================
@route("/api/instructor/<int:id_instructor>", methods=["DELETE"])
def eliminar_instructor(id_instructor):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        existe = ejecutar(
            "SELECT IdInstructor FROM instructor WHERE IdInstructor = %s",
            (id_instructor,), fetchone=True
        )
        if not existe:
            return jsonify({"success": False, "message": "Instructor no encontrado."}), 404

        # ===== Borrado definitivo: eliminar primero todo lo dependiente =====
        # 1) Detalles de las evaluaciones recibidas por el instructor
        ejecutar(
            """DELETE FROM detalle_evaluacion
               WHERE idevaluacion IN (
                   SELECT idevaluacion FROM evaluacion WHERE idinstructor = %s
               )""",
            (id_instructor,)
        )
        # 2) Evaluaciones recibidas
        ejecutar("DELETE FROM evaluacion WHERE idinstructor = %s", (id_instructor,))
        # 3) Asignaciones a fichas/trimestres
        ejecutar("DELETE FROM asignacion_instructor WHERE idinstructor = %s", (id_instructor,))
        # 4) El instructor
        ejecutar("DELETE FROM instructor WHERE IdInstructor = %s", (id_instructor,))

        return jsonify({"success": True, "message": "Instructor eliminado definitivamente."}), 200

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500



# =========================================================
# API: LISTAR EVALUACIONES (para admin)
# =========================================================
@route("/api/evaluaciones", methods=["GET"])
def listar_evaluaciones():
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        evaluaciones = ejecutar("""
            SELECT 
                e.idevaluacion,
                e.fecha,
                e.comentario,
                a.idaprendiz,
                a.nombres || ' ' || a.apellidos AS aprendiz,
                a.numdoc AS numdoc_aprendiz,
                i.idinstructor,
                i.nombres || ' ' || i.apellidos AS instructor,
                i.numdoc AS numdoc_instructor,
                a.numeroficha AS ficha,
                t.idtrimestre,
                t.nombretrimestre AS trimestre,
                COALESCE(AVG(de.calificacion), 0) AS promedio
            FROM evaluacion e
            JOIN aprendiz a ON e.idaprendiz = a.idaprendiz
            JOIN instructor i ON e.idinstructor = i.idinstructor
            JOIN trimestre t ON e.idtrimestre = t.idtrimestre
            LEFT JOIN detalle_evaluacion de ON e.idevaluacion = de.idevaluacion
            GROUP BY e.idevaluacion, e.fecha, e.comentario, a.idaprendiz, a.nombres, a.apellidos, a.numdoc,
                     i.idinstructor, i.nombres, i.apellidos, i.numdoc, a.numeroficha,
                     t.idtrimestre, t.nombretrimestre
            ORDER BY e.fecha DESC
        """, fetchall=True)

        resultado = []
        for ev in evaluaciones:
            resultado.append({
                "id": ev["idevaluacion"],
                "fecha": str(ev["fecha"]) if ev["fecha"] else None,
                "comentario": ev["comentario"] or "",
                "idAprendiz": ev["idaprendiz"],
                "aprendiz": ev["aprendiz"],
                "numDocAprendiz": ev["numdoc_aprendiz"],
                "idInstructor": ev["idinstructor"],
                "instructor": ev["instructor"],
                "numDocInstructor": ev["numdoc_instructor"],
                "ficha": str(ev["ficha"]) if ev["ficha"] else "",
                "idTrimestre": ev["idtrimestre"],
                "trimestre": ev["trimestre"],
                "promedio": round(float(ev["promedio"]), 1) if ev["promedio"] else 0.0
            })

        return jsonify({"success": True, "evaluaciones": resultado}), 200
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: OBTENER EVALUACIÓN POR ID (para admin)
# =========================================================
@route("/api/evaluacion/<int:id_evaluacion>", methods=["GET"])
def obtener_evaluacion(id_evaluacion):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        ev = ejecutar("""
            SELECT 
                e.idevaluacion,
                e.fecha,
                e.comentario,
                a.nombres || ' ' || a.apellidos AS aprendiz,
                i.nombres || ' ' || i.apellidos AS instructor,
                t.nombretrimestre AS trimestre
            FROM evaluacion e
            JOIN aprendiz a ON e.idaprendiz = a.idaprendiz
            JOIN instructor i ON e.idinstructor = i.idinstructor
            JOIN trimestre t ON e.idtrimestre = t.idtrimestre
            WHERE e.idevaluacion = %s
        """, (id_evaluacion,), fetchone=True)

        if not ev:
            return jsonify({"success": False, "message": "Evaluación no encontrada."}), 404

        criterios = ejecutar("""
            SELECT de.idcriterio, c.textocriterio, de.calificacion
            FROM detalle_evaluacion de
            JOIN criterio c ON de.idcriterio = c.idcriterio
            WHERE de.idevaluacion = %s
            ORDER BY c.idcriterio
        """, (id_evaluacion,), fetchall=True)

        criterios_lista = []
        for c in criterios:
            criterios_lista.append({
                "id": c["idcriterio"],
                "texto": c["textocriterio"],
                "calificacion": c["calificacion"]
            })

        return jsonify({
            "success": True,
            "evaluacion": {
                "id": ev["idevaluacion"],
                "fecha": str(ev["fecha"]) if ev["fecha"] else None,
                "comentario": ev["comentario"] or "",
                "aprendiz": ev["aprendiz"],
                "instructor": ev["instructor"],
                "trimestre": ev["trimestre"],
                "criterios": criterios_lista
            }
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: ACTUALIZAR EVALUACIÓN (admin)
# =========================================================
@route("/api/evaluacion/<int:id_evaluacion>", methods=["PUT"])
def actualizar_evaluacion(id_evaluacion):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No se recibieron datos."}), 400

        existe = ejecutar(
            "SELECT idevaluacion FROM evaluacion WHERE idevaluacion = %s",
            (id_evaluacion,), fetchone=True
        )
        if not existe:
            return jsonify({"success": False, "message": "Evaluación no encontrada."}), 404

        comentario = data.get("comentario", "")
        ratings = data.get("ratings", {})

        # Actualizar comentario y fecha
        ejecutar(
            "UPDATE evaluacion SET comentario = %s, fecha = CURRENT_TIMESTAMP WHERE idevaluacion = %s",
            (comentario, id_evaluacion)
        )

        # Actualizar detalles: eliminar antiguos e insertar nuevos
        ejecutar("DELETE FROM detalle_evaluacion WHERE idevaluacion = %s", (id_evaluacion,))

        for id_criterio_str, calificacion in ratings.items():
            id_criterio = int(id_criterio_str)
            ejecutar(
                "INSERT INTO detalle_evaluacion (idevaluacion, idcriterio, calificacion) VALUES (%s, %s, %s)",
                (id_evaluacion, id_criterio, int(calificacion))
            )

        return jsonify({"success": True, "message": "Evaluación actualizada correctamente."}), 200
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: ELIMINAR EVALUACIÓN (admin)
# =========================================================
@route("/api/evaluacion/<int:id_evaluacion>", methods=["DELETE"])
def eliminar_evaluacion(id_evaluacion):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        existe = ejecutar(
            "SELECT idevaluacion FROM evaluacion WHERE idevaluacion = %s",
            (id_evaluacion,), fetchone=True
        )
        if not existe:
            return jsonify({"success": False, "message": "Evaluación no encontrada."}), 404

        ejecutar("DELETE FROM evaluacion WHERE idevaluacion = %s", (id_evaluacion,))

        return jsonify({"success": True, "message": "Evaluación eliminada correctamente."}), 200
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500




# =========================================================
# API: LISTAR FORMULARIOS DE EVALUACIÓN
# =========================================================
@route("/api/formularios", methods=["GET"])
def listar_formularios():
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        formularios = ejecutar("""
            SELECT 
                f.idformulario,
                f.fecha_inicio,
                f.fecha_fin,
                f.estado,
                f.fecha_creacion,
                f.idtrimestre,
                t.nombretrimestre AS trimestre,
                COUNT(fc.idcriterio) AS total_criterios
            FROM formulario_evaluacion f
            JOIN trimestre t ON f.idtrimestre = t.idtrimestre
            LEFT JOIN formulario_criterio fc ON f.idformulario = fc.idformulario
            GROUP BY f.idformulario, f.fecha_inicio, f.fecha_fin, f.estado, f.fecha_creacion, f.idtrimestre, t.nombretrimestre
            ORDER BY f.fecha_creacion DESC
        """, fetchall=True)

        resultado = []
        for fo in formularios:
            resultado.append({
                "id": fo["idformulario"],
                "fechaInicio": str(fo["fecha_inicio"]) if fo["fecha_inicio"] else None,
                "fechaFin": str(fo["fecha_fin"]) if fo["fecha_fin"] else None,
                "estado": fo["estado"],
                "fechaCreacion": str(fo["fecha_creacion"]) if fo["fecha_creacion"] else None,
                "idTrimestre": fo["idtrimestre"],
                "trimestre": fo["trimestre"],
                "totalCriterios": fo["total_criterios"] or 0
            })

        return jsonify({"success": True, "formularios": resultado}), 200
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: OBTENER FORMULARIO POR ID
# =========================================================
@route("/api/formulario/<int:id_formulario>", methods=["GET"])
def obtener_formulario(id_formulario):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        fo = ejecutar("""
            SELECT 
                f.idformulario,
                f.fecha_inicio,
                f.fecha_fin,
                f.estado,
                f.fecha_creacion,
                f.idtrimestre,
                t.nombretrimestre AS trimestre
            FROM formulario_evaluacion f
            JOIN trimestre t ON f.idtrimestre = t.idtrimestre
            WHERE f.idformulario = %s
        """, (id_formulario,), fetchone=True)

        if not fo:
            return jsonify({"success": False, "message": "Formulario no encontrado."}), 404

        criterios = ejecutar("""
            SELECT c.idcriterio, c.textocriterio
            FROM formulario_criterio fc
            JOIN criterio c ON fc.idcriterio = c.idcriterio
            WHERE fc.idformulario = %s
            ORDER BY c.idcriterio
        """, (id_formulario,), fetchall=True)

        criterios_lista = []
        for c in criterios:
            criterios_lista.append({
                "id": c["idcriterio"],
                "texto": c["textocriterio"]
            })

        return jsonify({
            "success": True,
            "formulario": {
                "id": fo["idformulario"],
                "fechaInicio": str(fo["fecha_inicio"]) if fo["fecha_inicio"] else None,
                "fechaFin": str(fo["fecha_fin"]) if fo["fecha_fin"] else None,
                "estado": fo["estado"],
                "fechaCreacion": str(fo["fecha_creacion"]) if fo["fecha_creacion"] else None,
                "idTrimestre": fo["idtrimestre"],
                "trimestre": fo["trimestre"],
                "criterios": criterios_lista
            }
        }), 200
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: ACTUALIZAR FORMULARIO DE EVALUACIÓN
# =========================================================
@route("/api/formulario/<int:id_formulario>", methods=["PUT"])
def actualizar_formulario(id_formulario):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No se recibieron datos."}), 400

        existe = ejecutar(
            "SELECT idformulario FROM formulario_evaluacion WHERE idformulario = %s",
            (id_formulario,), fetchone=True
        )
        if not existe:
            return jsonify({"success": False, "message": "Formulario no encontrado."}), 404

        fecha_inicio = str(data.get("fechaInicio", "")).strip()
        fecha_fin = str(data.get("fechaFin", "")).strip()
        id_trimestre = data.get("idTrimestre")
        estado = data.get("estado")
        preguntas = data.get("preguntas", [])

        if not fecha_inicio or not fecha_fin:
            return jsonify({"success": False, "message": "Las fechas de inicio y fin son obligatorias."}), 400
        if fecha_fin < fecha_inicio:
            return jsonify({"success": False, "message": "La fecha de fin no puede ser anterior a la de inicio."}), 400
        if not id_trimestre:
            return jsonify({"success": False, "message": "Debes seleccionar un trimestre."}), 400
        # Normalizar preguntas recibidas: {id|None, texto}
        preguntas_norm = []
        for p in preguntas:
            if isinstance(p, dict):
                texto = str(p.get("texto", "")).strip()
                pid = p.get("id")
            else:
                texto = str(p).strip()
                pid = None
            if not texto:
                continue
            try:
                pid = int(pid) if pid not in (None, "", "null") else None
            except (TypeError, ValueError):
                pid = None
            preguntas_norm.append({"id": pid, "texto": texto})
        if not preguntas_norm:
            return jsonify({"success": False, "message": "Debes agregar al menos una pregunta."}), 400
        # Verificar que el trimestre existe
        trim = ejecutar(
            "SELECT idtrimestre FROM trimestre WHERE idtrimestre = %s",
            (int(id_trimestre),), fetchone=True
        )
        if not trim:
            return jsonify({"success": False, "message": "El trimestre seleccionado no existe."}), 400

        # Si se activa este formulario, desactivar otros del mismo trimestre
        if estado:
            ejecutar(
                "UPDATE formulario_evaluacion SET estado = FALSE WHERE idtrimestre = %s AND estado = TRUE AND idformulario != %s",
                (int(id_trimestre), id_formulario)
            )

        # Actualizar formulario
        ejecutar("""
            UPDATE formulario_evaluacion 
            SET fecha_inicio = %s, fecha_fin = %s, estado = %s, idtrimestre = %s
            WHERE idformulario = %s
        """, (fecha_inicio, fecha_fin, bool(estado), int(id_trimestre), id_formulario))

        # Reconciliar preguntas (criterios) propias del formulario
        enlazados = ejecutar(
            "SELECT idcriterio FROM formulario_criterio WHERE idformulario = %s",
            (id_formulario,), fetchall=True
        )
        ids_actuales = set(r["idcriterio"] for r in enlazados)
        ids_conservados = set()

        for p in preguntas_norm:
            if p["id"] and p["id"] in ids_actuales:
                # Pregunta existente: actualizar su texto
                ejecutar(
                    "UPDATE criterio SET TextoCriterio = %s WHERE idcriterio = %s",
                    (p["texto"], p["id"])
                )
                ids_conservados.add(p["id"])
            else:
                # Pregunta nueva: crear criterio y enlazar
                nuevo = ejecutar(
                    "INSERT INTO criterio (TextoCriterio) VALUES (%s) RETURNING idcriterio",
                    (p["texto"],), fetchone=True
                )
                ejecutar(
                    "INSERT INTO formulario_criterio (idformulario, idcriterio) VALUES (%s, %s)",
                    (id_formulario, nuevo["idcriterio"])
                )

        # Eliminar las preguntas que el admin quitó
        for idc in (ids_actuales - ids_conservados):
            ejecutar(
                "DELETE FROM formulario_criterio WHERE idformulario = %s AND idcriterio = %s",
                (id_formulario, idc)
            )
            # Borrar el criterio solo si ya no lo usa ninguna evaluación ni otro formulario
            uso_eval = ejecutar(
                "SELECT 1 FROM detalle_evaluacion WHERE idcriterio = %s LIMIT 1",
                (idc,), fetchone=True
            )
            uso_form = ejecutar(
                "SELECT 1 FROM formulario_criterio WHERE idcriterio = %s LIMIT 1",
                (idc,), fetchone=True
            )
            if not uso_eval and not uso_form:
                ejecutar("DELETE FROM criterio WHERE idcriterio = %s", (idc,))

        return jsonify({"success": True, "message": "Formulario actualizado correctamente."}), 200
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: ELIMINAR FORMULARIO DE EVALUACIÓN
# =========================================================
@route("/api/formulario/<int:id_formulario>", methods=["DELETE"])
def eliminar_formulario(id_formulario):
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        existe = ejecutar(
            "SELECT idformulario FROM formulario_evaluacion WHERE idformulario = %s",
            (id_formulario,), fetchone=True
        )
        if not existe:
            return jsonify({"success": False, "message": "Formulario no encontrado."}), 404

        ejecutar("DELETE FROM formulario_evaluacion WHERE idformulario = %s", (id_formulario,))

        return jsonify({"success": True, "message": "Formulario eliminado correctamente."}), 200
    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500




# =========================================================
# API: EVALUACIONES - LISTADO JERARQUICO (Ficha > Instructor > Aprendices)
# =========================================================
# =========================================================
# API: EVALUACIONES - PANEL JERARQUICO POR TRIMESTRE
# =========================================================
@route("/api/evaluaciones-panel", methods=["GET"])
def evaluaciones_panel():
    """
    Devuelve la estructura jerarquica para el panel de gestion:
    trimestre -> fichas (con aprendices totales y su estado de evaluacion por instructor)
              -> instructores (con fichas a cargo y estadisticas)
    """
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        id_trimestre = request.args.get("idtrimestre", type=int)
        if not id_trimestre:
            return jsonify({"success": False, "message": "Debes seleccionar un trimestre."}), 400

        # Verificar trimestre
        trim = ejecutar(
            "SELECT idtrimestre, nombretrimestre FROM trimestre WHERE idtrimestre = %s",
            (id_trimestre,), fetchone=True
        )
        if not trim:
            return jsonify({"success": False, "message": "Trimestre no encontrado."}), 404

        # ===== FICHAS CON APRENDICES =====
        # La ficha ya no es una tabla: se deriva de los números de ficha
        # distintos presentes en aprendiz. El programa se toma de cualquier
        # aprendiz de esa ficha.
        fichas = ejecutar("""
            SELECT a.numeroficha, MAX(a.programa) AS nombreprograma
            FROM aprendiz a
            WHERE a.numeroficha IS NOT NULL AND a.numeroficha != ''
            GROUP BY a.numeroficha
            ORDER BY a.numeroficha
        """, fetchall=True)

        resultado_fichas = []

        for ficha in fichas:
            numero_ficha = str(ficha["numeroficha"])

            # Aprendices de la ficha con sus evaluaciones en este trimestre
            aprendices = ejecutar("""
                SELECT a.idaprendiz,
                       a.nombres || ' ' || a.apellidos AS nombre,
                       a.numdoc,
                       a.estado
                FROM aprendiz a
                WHERE a.numeroficha = %s
                ORDER BY a.nombres, a.apellidos
            """, (numero_ficha,), fetchall=True)

            resultado_aprendices = []
            for ap in aprendices:
                # Instructores asignados a esta ficha en este trimestre
                instructores_asig = ejecutar("""
                    SELECT i.idinstructor,
                           i.nombres || ' ' || i.apellidos AS nombre,
                           (SELECT foto_url FROM instructor WHERE idinstructor = i.idinstructor) AS foto_url,
                           (SELECT e.idevaluacion FROM evaluacion e
                            WHERE e.idaprendiz = %s AND e.idinstructor = i.idinstructor
                              AND e.idtrimestre = %s LIMIT 1) AS idevaluacion
                    FROM asignacion_instructor ai
                    JOIN instructor i ON ai.idinstructor = i.idinstructor
                    WHERE ai.numeroficha = %s AND ai.idtrimestre = %s AND ai.habilitado = TRUE
                    ORDER BY i.nombres
                """, (ap["idaprendiz"], id_trimestre, numero_ficha, id_trimestre), fetchall=True)

                inst_lista = []
                for inst in instructores_asig:
                    inst_lista.append({
                        "idinstructor": inst["idinstructor"],
                        "nombre": inst["nombre"],
                        "foto_url": inst["foto_url"],
                        "idevaluacion": inst["idevaluacion"],
                        "evaluado": inst["idevaluacion"] is not None
                    })

                resultado_aprendices.append({
                    "idaprendiz": ap["idaprendiz"],
                    "nombre": ap["nombre"],
                    "numdoc": ap["numdoc"],
                    "estado": ap["estado"],
                    "instructores": inst_lista
                })

            resultado_fichas.append({
                # 'idficha' es ahora el número de ficha (cadena): es la clave
                # que el front usa para pedir estadisticas del instructor.
                "idficha": numero_ficha,
                "numeroficha": numero_ficha,
                "programa": ficha["nombreprograma"] or "",
                "aprendices": resultado_aprendices
            })

        # ===== INSTRUCTORES CON FICHAS =====
        instructores = ejecutar("""
            SELECT DISTINCT i.idinstructor, i.nombres, i.apellidos,
                   i.nombres || ' ' || i.apellidos AS nombre,
                   i.foto_url
            FROM instructor i
            JOIN asignacion_instructor ai ON i.idinstructor = ai.idinstructor
            WHERE ai.idtrimestre = %s AND ai.habilitado = TRUE
            ORDER BY i.nombres
        """, (id_trimestre,), fetchall=True)

        resultado_instructores = []

        for inst in instructores:
            id_inst = inst["idinstructor"]

            # Fichas que tiene a cargo este instructor en este trimestre
            fichas_inst = ejecutar("""
                SELECT DISTINCT ai.numeroficha
                FROM asignacion_instructor ai
                WHERE ai.idinstructor = %s AND ai.idtrimestre = %s AND ai.habilitado = TRUE
                ORDER BY ai.numeroficha
            """, (id_inst, id_trimestre), fetchall=True)

            fichas_lista = []
            for fi in fichas_inst:
                numero_ficha = str(fi["numeroficha"])
                # Programa: de cualquier aprendiz de esa ficha
                prog_row = ejecutar(
                    "SELECT programa FROM aprendiz WHERE numeroficha = %s AND programa IS NOT NULL LIMIT 1",
                    (numero_ficha,), fetchone=True
                )
                # Aprendices de esta ficha con estado de evaluacion
                aps = ejecutar("""
                    SELECT a.idaprendiz,
                           a.nombres || ' ' || a.apellidos AS nombre,
                           a.numdoc,
                           a.estado,
                           (SELECT e.idevaluacion FROM evaluacion e
                            WHERE e.idaprendiz = a.idaprendiz AND e.idinstructor = %s
                              AND e.idtrimestre = %s LIMIT 1) AS idevaluacion
                    FROM aprendiz a
                    WHERE a.numeroficha = %s
                    ORDER BY a.nombres, a.apellidos
                """, (id_inst, id_trimestre, numero_ficha), fetchall=True)

                aps_lista = []
                for a in aps:
                    aps_lista.append({
                        "idaprendiz": a["idaprendiz"],
                        "nombre": a["nombre"],
                        "numdoc": a["numdoc"],
                        "estado": a["estado"],
                        "idevaluacion": a["idevaluacion"],
                        "evaluado": a["idevaluacion"] is not None
                    })

                fichas_lista.append({
                    "idficha": numero_ficha,
                    "numeroficha": numero_ficha,
                    "programa": (prog_row["programa"] if prog_row else "") or "",
                    "aprendices": aps_lista
                })

            resultado_instructores.append({
                "idinstructor": id_inst,
                "nombre": inst["nombre"],
                "foto_url": inst["foto_url"],
                "fichas": fichas_lista
            })

        return jsonify({
            "success": True,
            "trimestre": {
                "id": trim["idtrimestre"],
                "nombre": trim["nombretrimestre"]
            },
            "fichas": resultado_fichas,
            "instructores": resultado_instructores
        }), 200

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: ESTADISTICAS DE INSTRUCTOR POR CRITERIO (para modal admin)
# =========================================================
@route("/api/instructor-estadisticas/<int:id_instructor>/<id_ficha>/<int:id_trimestre>", methods=["GET"])
def instructor_estadisticas(id_instructor, id_ficha, id_trimestre):
    """
    Devuelve estadisticas de un instructor en una ficha/trimestre:
    promedio general, por criterio, distribucion de calificaciones y comentarios.
    Similar a lo que ve el instructor en su panel.
    'id_ficha' ahora es el número de ficha (cadena), no un id de tabla.
    """
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        id_ficha = str(id_ficha)

        # Datos del instructor
        inst = ejecutar("""
            SELECT i.nombres || ' ' || i.apellidos AS nombre, i.foto_url
            FROM instructor i WHERE i.idinstructor = %s
        """, (id_instructor,), fetchone=True)

        if not inst:
            return jsonify({"success": False, "message": "Instructor no encontrado."}), 404

        # Promedio general (solo aprendices en formacion)
        stats = ejecutar("""
            SELECT COALESCE(AVG(de.calificacion), 0) AS promedio,
                   COUNT(DISTINCT e.idevaluacion) AS total_evaluaciones
            FROM evaluacion e
            JOIN detalle_evaluacion de ON e.idevaluacion = de.idevaluacion
            JOIN aprendiz ap ON e.idaprendiz = ap.idaprendiz
            WHERE e.idinstructor = %s AND e.idtrimestre = %s
              AND ap.numeroficha = %s
              AND ap.estado = 'En formación'::TipoEstadoAprendiz
        """, (id_instructor, id_trimestre, id_ficha), fetchone=True)

        promedio = round(float(stats["promedio"]), 1) if stats and stats["promedio"] else 0.0
        total_evals = stats["total_evaluaciones"] if stats else 0

        # Estadisticas por criterio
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
        """, (id_instructor, id_trimestre, id_ficha), fetchall=True)

        # Distribucion de calificaciones (1-5)
        distribucion = ejecutar("""
            SELECT de.calificacion, COUNT(*) AS cantidad
            FROM evaluacion e
            JOIN detalle_evaluacion de ON e.idevaluacion = de.idevaluacion
            JOIN aprendiz ap ON e.idaprendiz = ap.idaprendiz
            WHERE e.idinstructor = %s AND e.idtrimestre = %s
              AND ap.numeroficha = %s
              AND ap.estado = 'En formación'::TipoEstadoAprendiz
            GROUP BY de.calificacion
            ORDER BY de.calificacion
        """, (id_instructor, id_trimestre, id_ficha), fetchall=True)

        dist = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        for d in distribucion:
            dist[d["calificacion"]] = d["cantidad"]

        # Comentarios recientes (CON NOMBRE DEL APRENDIZ - solo admin)
        comentarios = ejecutar("""
            SELECT e.comentario, COALESCE(AVG(de.calificacion), 0) AS promedio_cal,
                   ap.nombres || ' ' || ap.apellidos AS aprendiz
            FROM evaluacion e
            LEFT JOIN detalle_evaluacion de ON e.idevaluacion = de.idevaluacion
            JOIN aprendiz ap ON e.idaprendiz = ap.idaprendiz
            WHERE e.idinstructor = %s AND e.idtrimestre = %s
              AND ap.numeroficha = %s
              AND e.comentario IS NOT NULL AND e.comentario != ''
              AND ap.estado = 'En formación'::TipoEstadoAprendiz
            GROUP BY e.idevaluacion, e.comentario, e.fecha, ap.nombres, ap.apellidos
            ORDER BY e.fecha DESC LIMIT 10
        """, (id_instructor, id_trimestre, id_ficha), fetchall=True)

        comentarios_lista = []
        for c in comentarios:
            prom_c = float(c["promedio_cal"]) if c["promedio_cal"] else 0.0
            tipo = "positivo" if prom_c >= 4 else "neutro" if prom_c >= 3 else "negativo"
            comentarios_lista.append({
                "texto": c["comentario"],
                "promedio": round(prom_c, 1),
                "tipo": tipo,
                "aprendiz": c["aprendiz"]
            })

        return jsonify({
            "success": True,
            "instructor": {
                "id": id_instructor,
                "nombre": inst["nombre"],
                "foto_url": inst["foto_url"]
            },
            "promedio_general": promedio,
            "total_evaluaciones": total_evals,
            "por_criterio": [{
                "id": c["idcriterio"],
                "texto": c["textocriterio"],
                "promedio": round(float(c["promedio"]), 1),
                "total": c["total"]
            } for c in por_criterio],
            "distribucion": dist,
            "comentarios": comentarios_lista
        }), 200

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: DETALLE EVALUACION DE UN APRENDIZ (para modal admin)
# =========================================================
@route("/api/evaluacion-detalle/<int:idevaluacion>", methods=["GET"])
def evaluacion_detalle_admin(idevaluacion):
    """Devuelve el detalle completo de una evaluacion especifica."""
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        ev = ejecutar("""
            SELECT e.idevaluacion, e.fecha, e.comentario,
                   a.idaprendiz, a.nombres || ' ' || a.apellidos AS aprendiz, a.numdoc,
                   i.idinstructor, i.nombres || ' ' || i.apellidos AS instructor,
                   t.nombretrimestre AS trimestre,
                   a.numeroficha
            FROM evaluacion e
            JOIN aprendiz a ON e.idaprendiz = a.idaprendiz
            JOIN instructor i ON e.idinstructor = i.idinstructor
            JOIN trimestre t ON e.idtrimestre = t.idtrimestre
            WHERE e.idevaluacion = %s
        """, (idevaluacion,), fetchone=True)

        if not ev:
            return jsonify({"success": False, "message": "Evaluación no encontrada."}), 404

        detalles = ejecutar("""
            SELECT de.idcriterio, c.textocriterio, de.calificacion
            FROM detalle_evaluacion de
            JOIN criterio c ON de.idcriterio = c.idcriterio
            WHERE de.idevaluacion = %s
            ORDER BY c.idcriterio
        """, (idevaluacion,), fetchall=True)

        suma = sum(d["calificacion"] for d in detalles)
        promedio = round(suma / len(detalles), 1) if detalles else 0

        return jsonify({
            "success": True,
            "evaluacion": {
                "id": ev["idevaluacion"],
                "fecha": str(ev["fecha"]) if ev["fecha"] else None,
                "comentario": ev["comentario"] or "",
                "aprendiz": ev["aprendiz"],
                "numdoc": ev["numdoc"],
                "instructor": ev["instructor"],
                "trimestre": ev["trimestre"],
                "ficha": str(ev["numeroficha"]) if ev["numeroficha"] else "",
                "criterios": [{
                    "id": d["idcriterio"],
                    "texto": d["textocriterio"],
                    "calificacion": d["calificacion"]
                } for d in detalles],
                "suma": suma,
                "promedio": promedio
            }
        }), 200

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500


# =========================================================
# API: DATOS DE APRENDIZ CON SUS INSTRUCTORES (para panel admin)
# =========================================================
@route("/api/aprendiz-instructores/<int:id_aprendiz>/<int:id_trimestre>", methods=["GET"])
def aprendiz_instructores_panel(id_aprendiz, id_trimestre):
    """
    Devuelve los instructores asignados a un aprendiz en un trimestre,
    con el estado de evaluacion de cada uno.
    """
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        # Datos del aprendiz
        aprendiz = ejecutar("""
            SELECT a.idaprendiz, a.nombres || ' ' || a.apellidos AS nombre,
                   a.numdoc, a.estado, a.numeroficha, a.programa AS nombreprograma
            FROM aprendiz a
            WHERE a.idaprendiz = %s
        """, (id_aprendiz,), fetchone=True)

        if not aprendiz:
            return jsonify({"success": False, "message": "Aprendiz no encontrado."}), 404

        # Instructores asignados a la ficha del aprendiz en este trimestre
        instructores = ejecutar("""
            SELECT i.idinstructor,
                   i.nombres || ' ' || i.apellidos AS nombre,
                   i.foto_url,
                   (SELECT e.idevaluacion FROM evaluacion e
                    WHERE e.idaprendiz = %s AND e.idinstructor = i.idinstructor
                      AND e.idtrimestre = %s LIMIT 1) AS idevaluacion
            FROM asignacion_instructor ai
            JOIN instructor i ON ai.idinstructor = i.idinstructor
            WHERE ai.numeroficha = (SELECT numeroficha FROM aprendiz WHERE idaprendiz = %s)
              AND ai.idtrimestre = %s AND ai.habilitado = TRUE
            ORDER BY i.nombres
        """, (id_aprendiz, id_trimestre, id_aprendiz, id_trimestre), fetchall=True)

        inst_lista = []
        for inst in instructores:
            inst_lista.append({
                "idinstructor": inst["idinstructor"],
                "nombre": inst["nombre"],
                "foto_url": inst["foto_url"],
                "idevaluacion": inst["idevaluacion"],
                "evaluado": inst["idevaluacion"] is not None
            })

        return jsonify({
            "success": True,
            "aprendiz": {
                "id": aprendiz["idaprendiz"],
                "nombre": aprendiz["nombre"],
                "numdoc": aprendiz["numdoc"],
                "estado": aprendiz["estado"],
                "ficha": str(aprendiz["numeroficha"]),
                "programa": aprendiz["nombreprograma"]
            },
            "instructores": inst_lista
        }), 200

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500

# =========================================================
# REPORTES FINALES DE TRIMESTRE (PDF)
# =========================================================
VERDE_PDF = rl_colors.HexColor("#00843D")
VERDE_OSC_PDF = rl_colors.HexColor("#005a28")
GRIS_PDF = rl_colors.HexColor("#f4f6f8")


def _esc_pdf(texto):
    return xml_escape(str(texto if texto is not None else ""))


ESTILOS_PDF = {
    "titulo": ParagraphStyle("titulo", fontName="Helvetica-Bold", fontSize=18,
        textColor=VERDE_PDF, alignment=1, spaceAfter=10),
    "subtitulo": ParagraphStyle("subtitulo", fontName="Helvetica", fontSize=12,
        textColor=rl_colors.HexColor("#555555"), alignment=1, spaceAfter=8),
    "inst_titulo": ParagraphStyle("inst_titulo", fontName="Helvetica-Bold", fontSize=14,
        textColor=VERDE_OSC_PDF, spaceBefore=10, spaceAfter=6),
    "seccion": ParagraphStyle("seccion", fontName="Helvetica-Bold", fontSize=12,
        textColor=VERDE_PDF, spaceBefore=14, spaceAfter=6),
    "normal": ParagraphStyle("normal", fontName="Helvetica", fontSize=10,
        textColor=rl_colors.HexColor("#333333"), spaceAfter=4),
    "celda": ParagraphStyle("celda", fontName="Helvetica", fontSize=9,
        textColor=rl_colors.HexColor("#333333")),
    "celda_head": ParagraphStyle("celda_head", fontName="Helvetica-Bold", fontSize=9,
        textColor=rl_colors.white),
    "comentario": ParagraphStyle("comentario", fontName="Helvetica", fontSize=9,
        textColor=rl_colors.HexColor("#444444"), leftIndent=10, spaceAfter=6),
    "punto_escala": ParagraphStyle("punto_escala", fontName="Helvetica-Bold", fontSize=11,
    textColor=VERDE_OSC_PDF, spaceBefore=8, spaceAfter=4),
"celda_head_mini": ParagraphStyle("celda_head_mini", fontName="Helvetica-Bold", fontSize=7,
    textColor=rl_colors.white),
"celda_mini": ParagraphStyle("celda_mini", fontName="Helvetica", fontSize=8,
    textColor=rl_colors.HexColor("#333333")),
}

# =====================================================================
#  REPORTE FINAL DE TRIMESTRE
# =====================================================================

# Escala de 5 puntos utilizada por el aprendiz al evaluar al instructor.
# Clave = valor guardado en detalle_evaluacion.calificacion
# El orden de definición es Siempre -> Nunca (es el orden en que se muestra).
ESCALA_LIKERT = {
    5: "Siempre",
    4: "Frecuentemente",
    3: "Algunas Veces",
    2: "Casi Nunca",
    1: "Nunca",
}
MAX_ESCALA = max(ESCALA_LIKERT)  # valor máximo de la escala (para el %)


def _punto_escala_promedio(promedio):
    """Devuelve la etiqueta del punto de la escala más cercana al promedio."""
    try:
        valor = float(promedio)
    except (TypeError, ValueError):
        return "-"
    if valor <= 0:
        return "-"
    punto = min(MAX_ESCALA, max(1, int(round(valor))))
    return ESCALA_LIKERT[punto]


def _datos_instructor_trimestre(id_instructor, id_trimestre):
    """Agrega las estadísticas de un instructor en TODAS sus fichas de un trimestre."""
    fichas = ejecutar("""
        SELECT ai.numeroficha,
               (SELECT MAX(ap.programa) FROM aprendiz ap
                 WHERE ap.numeroficha = ai.numeroficha) AS nombreprograma
        FROM asignacion_instructor ai
        WHERE ai.idinstructor = %s AND ai.idtrimestre = %s AND ai.habilitado = TRUE
        GROUP BY ai.numeroficha
        ORDER BY ai.numeroficha
    """, (id_instructor, id_trimestre), fetchall=True)

    total_aprendices = 0
    total_evaluadores = 0
    total_respuestas = 0
    suma_notas = 0.0
    dist = {v: 0 for v in ESCALA_LIKERT}
    criterios_map = {}
    comentarios = []        # TODOS los aprendices que evaluaron (con o sin comentario)
    no_evaluaron = []       # aprendices que NO evaluaron al instructor

    # Cantidad de preguntas/criterios del formulario del trimestre
    preg = ejecutar("""
        SELECT COUNT(DISTINCT fc.idcriterio) AS c
        FROM formulario_criterio fc
        JOIN formulario_evaluacion fe ON fc.idformulario = fe.idformulario
        WHERE fe.idtrimestre = %s
    """, (id_trimestre,), fetchone=True)
    total_preguntas = preg["c"] if preg else 0

    for f in (fichas or []):
        # Aprendices asignados a la ficha
        ap_count = ejecutar(
            """SELECT COUNT(*) AS c FROM aprendiz
               WHERE numeroficha = %s AND estado = 'En formación'::TipoEstadoAprendiz""",
            (f["numeroficha"],), fetchone=True
        )
        total_aprendices += ap_count["c"] if ap_count else 0

        # Evaluaciones realizadas por aprendices de esta ficha
        evals = ejecutar("""
            SELECT e.idevaluacion, e.comentario,
                   ap.nombres || ' ' || ap.apellidos AS nombre_aprendiz
            FROM evaluacion e
            JOIN aprendiz ap ON e.idaprendiz = ap.idaprendiz
            WHERE e.idinstructor = %s AND e.idtrimestre = %s
              AND ap.numeroficha = %s
              AND ap.estado = 'En formación'::TipoEstadoAprendiz
            ORDER BY e.idevaluacion
        """, (id_instructor, id_trimestre, f["numeroficha"]), fetchall=True)

        for ev in (evals or []):
            total_evaluadores += 1
            detalles = ejecutar("""
                SELECT de.calificacion, de.idcriterio
                FROM detalle_evaluacion de
                WHERE de.idevaluacion = %s
            """, (ev["idevaluacion"],), fetchall=True)

            suma_ev = 0.0
            n_ev = 0
            for d in (detalles or []):
                cal = d["calificacion"]
                if cal in dist:
                    dist[cal] += 1
                suma_notas += cal
                total_respuestas += 1
                suma_ev += cal
                n_ev += 1
                if d["idcriterio"] not in criterios_map:
                    criterios_map[d["idcriterio"]] = {
                        "texto": None, "counts": {v: 0 for v in ESCALA_LIKERT}
                    }
                if cal in ESCALA_LIKERT:
                    criterios_map[d["idcriterio"]]["counts"][cal] += 1

            pct_aprendiz = round((suma_ev / (n_ev * MAX_ESCALA)) * 100) if n_ev else 0

            comentarios.append({
                "aprendiz": ev["nombre_aprendiz"],
                "ficha": f["numeroficha"],
                "texto": (ev["comentario"] or "").strip(),
                "porcentaje": pct_aprendiz,
            })

        # Aprendices de la ficha que NO han evaluado a este instructor en el trimestre
        pendientes = ejecutar("""
            SELECT ap.nombres || ' ' || ap.apellidos AS nombre_aprendiz
            FROM aprendiz ap
            WHERE ap.numeroficha = %s
              AND ap.estado = 'En formación'::TipoEstadoAprendiz
              AND NOT EXISTS (
                  SELECT 1 FROM evaluacion e
                  WHERE e.idaprendiz = ap.idaprendiz
                    AND e.idinstructor = %s AND e.idtrimestre = %s
              )
            ORDER BY ap.nombres, ap.apellidos
        """, (f["numeroficha"], id_instructor, id_trimestre), fetchall=True)

        for pend in (pendientes or []):
            no_evaluaron.append({
                "aprendiz": pend["nombre_aprendiz"],
                "ficha": f["numeroficha"],
            })

    # Textos de los criterios
    for k, c in criterios_map.items():
        row = ejecutar("SELECT textocriterio FROM criterio WHERE idcriterio = %s",
                       (k,), fetchone=True)
        c["texto"] = row["textocriterio"] if row else f"Criterio {k}"

    # Promedio del instructor SOLO con evaluaciones realizadas
    pct_instructor = round((suma_notas / (total_respuestas * MAX_ESCALA)) * 100) if total_respuestas else 0
    promedio_likert = round((suma_notas / total_respuestas), 1) if total_respuestas else 0.0

    return {
        "promedio_likert": promedio_likert,
        "punto_promedio": _punto_escala_promedio(promedio_likert),
        "porcentaje": pct_instructor,
        "total_aprendices": total_aprendices,
        "total_evaluadores": total_evaluadores,
        "total_no_evaluaron": max(0, total_aprendices - total_evaluadores),
        "total_preguntas": total_preguntas,
        "total_respuestas": total_respuestas,
        "distribucion_likert": dist,
        "por_criterio": [
            {"idcriterio": k, "texto": c["texto"], "counts": c["counts"]}
            for k, c in sorted(criterios_map.items())
        ],
        "comentarios": comentarios,
        "no_evaluaron": no_evaluaron,
    }


def _agregar_portada_pdf(story, trim, texto_instructores):
    story.append(Spacer(1, 4 * cm))
    story.append(Paragraph("FeedBack", ESTILOS_PDF["titulo"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("Reporte final de trimestre", ESTILOS_PDF["subtitulo"]))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(f"Trimestre: {_esc_pdf(trim['nombretrimestre'])}", ESTILOS_PDF["subtitulo"]))
    story.append(Paragraph(
        f"Período: {trim['fechainicio'].strftime('%d/%m/%Y')} - {trim['fechafin'].strftime('%d/%m/%Y')}",
        ESTILOS_PDF["subtitulo"]))
    story.append(Spacer(1, 1 * cm))
    story.append(Paragraph(
        f"Instructores incluidos: {_esc_pdf(texto_instructores)}", ESTILOS_PDF["normal"]))
    story.append(Paragraph(
        f"Fecha de generación: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        ESTILOS_PDF["normal"]))
    story.append(PageBreak())


def _agregar_reporte_instructor_pdf(story, inst, trim, datos):
    story.append(Paragraph(_esc_pdf(inst["nombre"]), ESTILOS_PDF["inst_titulo"]))
    story.append(Paragraph(f"Trimestre: {_esc_pdf(trim['nombretrimestre'])}", ESTILOS_PDF["normal"]))
    story.append(Spacer(1, 0.2 * cm))

    pct = datos["porcentaje"]

    # ---- Promedio general: rendimiento (punto de la escala) + porcentaje ----
    story.append(Paragraph("Promedio general", ESTILOS_PDF["seccion"]))
    resumen = [
        [Paragraph("Rendimiento", ESTILOS_PDF["celda_head"]),
         Paragraph("Porcentaje", ESTILOS_PDF["celda_head"]),
         Paragraph("Evaluaciones", ESTILOS_PDF["celda_head"])],
        [Paragraph(_esc_pdf(datos["punto_promedio"]), ESTILOS_PDF["celda"]),
         Paragraph(f"{pct}%", ESTILOS_PDF["celda"]),
         Paragraph(str(datos["total_evaluadores"]), ESTILOS_PDF["celda"])],
    ]
    tabla = Table(resumen, colWidths=[6 * cm, 4 * cm, 4 * cm])
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), VERDE_PDF),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, GRIS_PDF]),
        ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(tabla)

    # ---- Desglose por criterio: una fila por pregunta, con los 5 puntos de la
    #      escala lado a lado, el total de veces elegidos, el % que representa
    #      y el punto de la escala correspondiente ----
    if datos["por_criterio"]:
        story.append(Paragraph("Desglose por criterio", ESTILOS_PDF["seccion"]))
        encabezado_d = [Paragraph("Pregunta", ESTILOS_PDF["celda_head_mini"])]
        encabezado_d += [Paragraph(_esc_pdf(et), ESTILOS_PDF["celda_head_mini"])
                         for et in ESCALA_LIKERT.values()]
        encabezado_d += [Paragraph("Total", ESTILOS_PDF["celda_head_mini"]),
                         Paragraph("%", ESTILOS_PDF["celda_head_mini"]),
                         Paragraph("Punto de la escala", ESTILOS_PDF["celda_head_mini"])]
        filas_d = [encabezado_d]
        for c in datos["por_criterio"]:
            cuentas = [c["counts"].get(v, 0) for v in ESCALA_LIKERT]
            total_c = sum(cuentas)
            suma_c = sum(c["counts"].get(v, 0) * v for v in ESCALA_LIKERT)
            pct_c = round((suma_c / (total_c * MAX_ESCALA)) * 100) if total_c else 0
            punto_c = _punto_escala_promedio(suma_c / total_c) if total_c else "-"
            fila = [Paragraph(_esc_pdf(c["texto"]), ESTILOS_PDF["celda_mini"])]
            fila += [Paragraph(str(n), ESTILOS_PDF["celda_mini"]) for n in cuentas]
            fila += [Paragraph(str(total_c), ESTILOS_PDF["celda_mini"]),
                     Paragraph(f"{pct_c}%", ESTILOS_PDF["celda_mini"]),
                     Paragraph(_esc_pdf(punto_c), ESTILOS_PDF["celda_mini"])]
            filas_d.append(fila)
        anchos_d = [3.3 * cm, 1.5 * cm, 2.5 * cm, 1.6 * cm, 1.4 * cm, 1.3 * cm,
                    1.1 * cm, 1.0 * cm, 2.7 * cm]
        td = Table(filas_d, colWidths=anchos_d, repeatRows=1)
        td.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), VERDE_PDF),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, GRIS_PDF]),
            ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#cccccc")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 1), (-1, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(td)
        story.append(Spacer(1, 0.25 * cm))

    # ---- Consolidado evaluación (tabla horizontal, incluye el promedio) ----
    story.append(Paragraph("Consolidado evaluación", ESTILOS_PDF["seccion"]))
    dist = datos["distribucion_likert"]
    encabezado = ["Total de aprendices asignados", "Aprendices que evaluaron",
                  "Aprendices que NO evaluaron", "Total de preguntas",
                  "Total de respuestas", "Siempre", "Frecuentemente",
                  "Algunas Veces", "Casi Nunca", "Nunca",
                  "Punto de la escala referente al promedio",
                  "Promedio Instructor (%)"]
    valores = [str(datos["total_aprendices"]), str(datos["total_evaluadores"]),
               str(datos["total_no_evaluaron"]), str(datos["total_preguntas"]),
               str(datos["total_respuestas"]), str(dist.get(5, 0)),
               str(dist.get(4, 0)), str(dist.get(3, 0)), str(dist.get(2, 0)),
               str(dist.get(1, 0)), _esc_pdf(datos["punto_promedio"]),
               f"{pct}%"]
    consol = [[Paragraph(_esc_pdf(h), ESTILOS_PDF["celda_head_mini"]) for h in encabezado],
              [Paragraph(_esc_pdf(v), ESTILOS_PDF["celda_mini"]) for v in valores]]
    anchos = [1.55 * cm, 1.55 * cm, 1.65 * cm, 1.25 * cm, 1.35 * cm,
              1.05 * cm, 1.35 * cm, 1.35 * cm, 1.15 * cm, 0.85 * cm,
              1.85 * cm, 1.35 * cm]
    tc = Table(consol, colWidths=anchos)
    tc.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), VERDE_PDF),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, GRIS_PDF]),
        ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(tc)
    story.append(Spacer(1, 0.2 * cm))

    # ---- Aprendices que evaluaron (nombre + ficha + porcentaje + comentario) ----
    story.append(Paragraph(
        f"Aprendices que evaluaron: {len(datos['comentarios'])}", ESTILOS_PDF["seccion"]))
    if datos["comentarios"]:
        for c in datos["comentarios"]:
            comentario = (_esc_pdf(c["texto"]) if c["texto"]
                          else "<i>Sin comentario</i>")
            story.append(Paragraph(
                f"<b>{_esc_pdf(c['aprendiz'])}</b> — Ficha {_esc_pdf(str(c['ficha']))} — {c['porcentaje']}%<br/>{comentario}",
                ESTILOS_PDF["comentario"]
            ))
    else:
        story.append(Paragraph("Ningún aprendiz ha evaluado.", ESTILOS_PDF["comentario"]))

    # ---- Aprendices que NO evaluaron (nombre + ficha + NO EVALUÓ) ----
    story.append(Paragraph(
        f"Aprendices que no evaluaron: {len(datos['no_evaluaron'])}", ESTILOS_PDF["seccion"]))
    if datos["no_evaluaron"]:
        for n in datos["no_evaluaron"]:
            story.append(Paragraph(
                f"<b>{_esc_pdf(n['aprendiz'])}</b> — Ficha {_esc_pdf(str(n['ficha']))} — <b>NO EVALUÓ</b>",
                ESTILOS_PDF["comentario"]
            ))
    else:
        story.append(Paragraph("Todos los aprendices evaluaron.", ESTILOS_PDF["comentario"]))


@route("/api/reporte-trimestre", methods=["GET"])
def reporte_trimestre_pdf():
    try:
        if session.get("rol") != "admin":
            return jsonify({"success": False, "message": "No autorizado."}), 403

        id_trimestre = request.args.get("trimestre", type=int)
        instructor = request.args.get("instructor", "todos").strip()

        if not id_trimestre:
            return jsonify({"success": False, "message": "Debes seleccionar un trimestre."}), 400

        trim = ejecutar(
            "SELECT idtrimestre, nombretrimestre, fechainicio, fechafin FROM trimestre WHERE idtrimestre = %s",
            (id_trimestre,), fetchone=True
        )
        if not trim:
            return jsonify({"success": False, "message": "Trimestre no encontrado."}), 404

        if instructor == "todos":
            instructores = ejecutar("""
                SELECT DISTINCT i.idinstructor, i.nombres || ' ' || i.apellidos AS nombre
                FROM instructor i
                JOIN asignacion_instructor ai ON i.idinstructor = ai.idinstructor
                WHERE ai.idtrimestre = %s AND ai.habilitado = TRUE
                ORDER BY i.nombres || ' ' || i.apellidos
            """, (id_trimestre,), fetchall=True)
            sufijo = "todos_los_instructores"
            texto_instructores = "Todos"
        else:
            inst = ejecutar(
                "SELECT idinstructor, nombres || ' ' || apellidos AS nombre FROM instructor WHERE idinstructor = %s",
                (int(instructor),), fetchone=True
            )
            if not inst:
                return jsonify({"success": False, "message": "Instructor no encontrado."}), 404
            instructores = [inst]
            texto_instructores = inst["nombre"]
            sufijo = f"instructor_{instructor}"

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=letter,
            leftMargin=2 * cm, rightMargin=2 * cm,
            topMargin=2 * cm, bottomMargin=2 * cm,
            title=f"FeedBack - Reporte {trim['nombretrimestre']}"
        )

        story = []
        _agregar_portada_pdf(story, trim, texto_instructores)

        for idx, inst in enumerate(instructores):
            if idx > 0:
                story.append(PageBreak())
            datos = _datos_instructor_trimestre(inst["idinstructor"], id_trimestre)
            _agregar_reporte_instructor_pdf(story, inst, trim, datos)

        doc.build(story)
        buffer.seek(0)

        return send_file(
            buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"reporte_{trim['nombretrimestre'].replace(' ', '_')}_{sufijo}.pdf"
        )

    except Exception as e:
        return jsonify({"success": False, "message": f"Error del servidor: {str(e)}"}), 500
