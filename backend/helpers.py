"""Funciones de apoyo (portadas del proyecto original de Flask)."""
import io
import os
import unicodedata
import uuid

import pandas as pd
from PIL import Image

from database import ejecutar
from mailer import enviar_correo, render_plantilla

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# =========================================================
# CONFIGURACION DE MODO DE TRIMESTRE
# =========================================================
# True  = Modo produccion: el trimestre activo se define por la fecha actual.
# False = Modo demostracion: el trimestre activo es el que el admin marco con
#         Estado = TRUE (ignora la fecha del dispositivo).
USAR_FECHA_DISPOSITIVO = False

# =========================================================
# CONFIGURACION DE FOTOS DE INSTRUCTOR (cualquier formato/peso)
# =========================================================
CARPETA_FOTOS_INSTRUCTOR = os.path.join(BASE_DIR, "static", "img", "instructores")
RUTA_PUBLICA_FOTOS_INSTRUCTOR = "/static/img/instructores"

EXTENSIONES_IMAGEN_PERMITIDAS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp",
    ".bmp", ".avif", ".tiff", ".tif", ".svg", ".heic"
}




# =========================================================
# UTILIDADES PARA LA CARGA MASIVA (FORMATO SENA)
# =========================================================
def normalizar_texto(valor):
    """
    Normaliza un texto para poder compararlo sin importar
    mayúsculas/minúsculas ni tildes.
    Ejemplo: 'En Formación' -> 'EN FORMACION'.
    """
    if valor is None:
        return ""
    texto = str(valor).strip()
    # Descompone los caracteres acentuados y elimina los acentos
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.upper().strip()


def leer_archivo_aprendices_sena(archivo):
    """
    Lee el archivo subido (del reporte de SENA) y devuelve una tupla:
        (numero_ficha, nombre_programa, lista_de_aprendices)

    El archivo de SENA tiene esta estructura:
        Fila 0 : 'Reporte de Aprendices'
        Fila 1 : 'Ficha de Caracterización:'  |  '3407177 - ANALISIS Y DESARROLLO DE SOFTWARE.'
        Fila 2 : 'Estado:'                      (se ignora)
        Fila 3 : 'Fecha del Reporte:'           (se ignora)
        Fila 4 : encabezados de la tabla
        Fila 5+: los aprendices

    Acepta .xls, .xlsx y .csv. Devuelve TODOS los aprendices del reporte
    (cada uno con su estado), para que la carga masiva pueda decidir si se
    trata de una creación, una actualización o una baja.
    """
    nombre = (archivo.filename or "").lower()
    contenido = archivo.stream.read()

    # 1) Cargar todo el archivo como una tabla "cruda" (sin encabezados)
    if nombre.endswith(".csv"):
        texto = contenido.decode("utf-8-sig", errors="replace")
        df = pd.read_csv(io.StringIO(texto), header=None, dtype=str,
                         keep_default_na=False)
    elif nombre.endswith(".xlsx"):
        df = pd.read_excel(io.BytesIO(contenido), header=None, dtype=str,
                           engine="openpyxl")
    elif nombre.endswith(".xls"):
        df = pd.read_excel(io.BytesIO(contenido), header=None, dtype=str,
                           engine="xlrd")
    else:
        raise ValueError("Formato no soportado. Usa .xls, .xlsx o .csv.")

    # Normaliza celdas vacías a cadena vacía
    df = df.fillna("")

    numero_ficha = None
    nombre_programa = None
    fila_encabezados = None

    # 2) Recorrer las primeras filas buscando la ficha y los encabezados
    for i in range(len(df)):
        celdas = [str(x).strip() for x in df.iloc[i].tolist()]
        texto_fila = " ".join(normalizar_texto(c) for c in celdas)

        # Fila de la ficha de caracterización (ficha + programa juntos)
        if "FICHA DE CARACTERIZACION" in texto_fila:
            # El valor '3407177 - ANALISIS Y DESARROLLO DE SOFTWARE.'
            # está en alguna de las columnas siguientes.
            for c in celdas:
                if " - " in c:
                    partes = c.split(" - ", 1)
                    numero_ficha = partes[0].strip()
                    nombre_programa = partes[1].strip().rstrip(".").strip()
                    break

        # Fila de encabezados de la tabla de aprendices
        if "NUMERO DE DOCUMENTO" in texto_fila and "NOMBRE" in texto_fila:
            fila_encabezados = i
            break

    if numero_ficha is None:
        raise ValueError("No se encontró la 'Ficha de Caracterización' en el archivo.")
    if fila_encabezados is None:
        raise ValueError("No se encontró la fila de encabezados (Tipo/Número de Documento...).")

    # 3) Mapear los encabezados por su nombre normalizado -> índice de columna
    encabezados = [normalizar_texto(x) for x in df.iloc[fila_encabezados].tolist()]

    def columna(*nombres_posibles):
        for nom in nombres_posibles:
            if nom in encabezados:
                return encabezados.index(nom)
        return None

    col_tipo = columna("TIPO DE DOCUMENTO", "TIPO DOCUMENTO")
    col_doc = columna("NUMERO DE DOCUMENTO", "NUMERO DOCUMENTO")
    col_nombre = columna("NOMBRE", "NOMBRES")
    col_apellido = columna("APELLIDOS", "APELLIDO")
    columnas_correo = [
        idx for idx, encabezado in enumerate(encabezados)
        if "CORREO" in encabezado or "EMAIL" in encabezado or "E-MAIL" in encabezado
    ]
    columnas_correo_personal = [
        idx for idx in columnas_correo if "PERSONAL" in encabezados[idx]
    ]
    columnas_correo_sena = [
        idx for idx in columnas_correo if "SENA" in encabezados[idx]
    ]
    columnas_correo_generico = [
        idx for idx in columnas_correo
        if idx not in columnas_correo_personal and idx not in columnas_correo_sena
    ]
    columnas_correo_prioridad = (
        columnas_correo_personal + columnas_correo_sena + columnas_correo_generico
    )
    col_estado = columna("ESTADO")

    if col_doc is None or col_nombre is None:
        raise ValueError("El archivo no tiene las columnas mínimas (Número de Documento y Nombre).")

    # 4) Leer TODOS los aprendices del reporte (con su estado). El filtrado
    #    por estado se hace más adelante según el modo (creación/sincronización).
    aprendices = []
    for i in range(fila_encabezados + 1, len(df)):
        fila = [str(x).strip() for x in df.iloc[i].tolist()]

        num_doc = fila[col_doc].strip() if col_doc is not None else ""
        nombre_ap = fila[col_nombre].strip() if col_nombre is not None else ""
        if not num_doc or not nombre_ap:
            continue  # fila vacía o incompleta -> se omite

        estado = fila[col_estado].strip() if col_estado is not None else ""

        aprendices.append({
            "tipoDocumento": (fila[col_tipo].strip() if col_tipo is not None else "CC") or "CC",
            "numeroDocumento": num_doc,
            "nombre": nombre_ap,
            "apellido": fila[col_apellido].strip() if col_apellido is not None else "",
            "correo": next(
                (fila[idx].strip() for idx in columnas_correo_prioridad
                 if idx < len(fila) and fila[idx].strip()),
                ""
            ),
            "estado": estado,
            # 'EN FORMACION' u otro (CANCELADO, RETIRO, etc.) ya normalizado
            "estadoNorm": normalizar_texto(estado),
        })

    return numero_ficha, nombre_programa, aprendices


def borrar_foto_instructor_si_existe(foto_url):
    """
    Elimina del disco el archivo de foto asociado a una foto_url,
    siempre que sea un archivo propio de la carpeta de instructores.
    Nunca borra default-avatar.png ni archivos ajenos.
    """
    if not foto_url:
        return
    try:
        if not foto_url.startswith(RUTA_PUBLICA_FOTOS_INSTRUCTOR + "/"):
            return
        nombre = os.path.basename(foto_url)
        if nombre in ("", "default-avatar.png"):
            return
        ruta = os.path.join(CARPETA_FOTOS_INSTRUCTOR, nombre)
        if os.path.isfile(ruta):
            os.remove(ruta)
    except Exception as e:
        print("No se pudo borrar la foto anterior:", e)


def guardar_foto_instructor(archivo):
    """
    Valida y guarda la foto de un instructor.
    Acepta CUALQUIER formato de imagen y CUALQUIER peso.
    La imagen se valida de verdad con Pillow (no basta la extension).

    Devuelve (ruta_publica, None) si todo salio bien
    o (None, mensaje_de_error) si el archivo no es una imagen valida.
    Si no se envio archivo devuelve (None, None).
    """
    if archivo is None or not archivo.filename:
        return None, None

    # 1) Extension declarada
    nombre_original = archivo.filename
    extension = os.path.splitext(nombre_original)[1].lower()
    if extension not in EXTENSIONES_IMAGEN_PERMITIDAS:
        return None, "El archivo no tiene un formato de imagen permitido."

    # 2) Validar que realmente sea una imagen (evita scripts renombrados)
    try:
        archivo.stream.seek(0)
        imagen = Image.open(archivo.stream)
        imagen.verify()          # lanza excepcion si el contenido no es imagen
        archivo.stream.seek(0)
        imagen = Image.open(archivo.stream)
        formato = (imagen.format or "").upper()
        archivo.stream.seek(0)
    except Exception:
        archivo.stream.seek(0)
        return None, "El archivo no es una imagen valida."

    # 3) Nombre generado por el servidor con la extension real
    nombre_final = f"{uuid.uuid4().hex}{extension}"

    os.makedirs(CARPETA_FOTOS_INSTRUCTOR, exist_ok=True)
    archivo.save(os.path.join(CARPETA_FOTOS_INSTRUCTOR, nombre_final))

    print(f"Foto guardada: {nombre_final} (formato {formato})")
    return f"{RUTA_PUBLICA_FOTOS_INSTRUCTOR}/{nombre_final}", None


def obtener_trimestre_activo():
    """
    Retorna el trimestre activo segun la configuracion del sistema.
    Incluye FechaInicio y FechaFin para poder filtrar trimestres anteriores.
    """
    if USAR_FECHA_DISPOSITIVO:
        return ejecutar(
            """SELECT idtrimestre, NombreTrimestre, FechaInicio, FechaFin
               FROM trimestre 
               WHERE CURRENT_DATE BETWEEN FechaInicio AND FechaFin AND Estado = TRUE""",
            fetchone=True
        )
    else:
        return ejecutar(
            """SELECT idtrimestre, NombreTrimestre, FechaInicio, FechaFin
               FROM trimestre 
               WHERE Estado = TRUE""",
            fetchone=True
        )

def enviar_correo_registro(correo, datos, es_aprendiz, raise_on_error=False):
    """
    Envia al correo del usuario todos sus datos de acceso.
    Nunca lanza excepcion: devuelve True/False segun el resultado.
    """
    try:
        html = render_plantilla(
            "correo_registro.html",
            es_aprendiz=es_aprendiz,
            **datos,
        )
        texto = (
            f"Hola {datos['nombre']} {datos['apellido']},\n\n"
            "Tu cuenta en FeedBack ha sido creada.\n"
            f"Tipo de documento: {datos['tipoDocumento']}\n"
            f"Numero de documento: {datos['numeroDocumento']}\n"
            f"Contrasena: {datos['password']}\n"
        )
        if es_aprendiz:
            texto += f"Ficha: {datos['ficha']}\n"
        return enviar_correo(
            correo,
            "FeedBack - Tus datos de registro",
            html,
            raise_on_error=raise_on_error,
            texto=texto,
        )
    except Exception as e:
        print("Error al enviar correo de registro:", e)
        if raise_on_error:
            raise
        return False
