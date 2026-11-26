"""Envío de correos (SMTP) y plantillas HTML.

Las credenciales ya NO van escritas en el código: se leen del archivo .env
(MAIL_USERNAME, MAIL_PASSWORD, MAIL_SERVER, MAIL_PORT, MAIL_DEFAULT_SENDER).
"""
import base64
import json
import os
import ssl
import smtplib
import urllib.request
from email.message import EmailMessage

from dotenv import load_dotenv
from jinja2 import Environment, FileSystemLoader, select_autoescape

_BASE = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(_BASE, ".env"))

_env = Environment(
    loader=FileSystemLoader(os.path.join(_BASE, "templates")),
    autoescape=select_autoescape(["html"]),
)


def render_plantilla(nombre_archivo, **contexto):
    return _env.get_template(nombre_archivo).render(**contexto)


def _enviar_brevo(destinatario, asunto, html, adjuntos, raise_on_error, texto):
    """Envio por API HTTPS de Brevo (el plan gratis de Render bloquea SMTP).

    Variables: BREVO_API_KEY y MAIL_DEFAULT_SENDER (remitente verificado en Brevo).
    """
    api_key = os.getenv("BREVO_API_KEY", "").strip()
    remitente = os.getenv("MAIL_DEFAULT_SENDER", "").strip()
    if not api_key or not remitente:
        error = "Faltan BREVO_API_KEY / MAIL_DEFAULT_SENDER."
        print(f"Correo no enviado: {error}")
        if raise_on_error:
            raise RuntimeError(error)
        return False
    cuerpo = {
        "sender": {"email": remitente, "name": "FeedBack SENA"},
        "to": [{"email": destinatario.strip()}],
        "subject": asunto,
        # Brevo no admite imagenes incrustadas por CID: se envian como adjunto.
        "htmlContent": html.replace("cid:datos_registro", "#"),
    }
    if texto:
        cuerpo["textContent"] = texto
    if adjuntos:
        cuerpo["attachment"] = [
            {"name": nombre, "content": base64.b64encode(contenido).decode()}
            for nombre, _mime, contenido, _cid in adjuntos
        ]
    req = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(cuerpo).encode(),
        headers={"api-key": api_key, "content-type": "application/json",
                 "accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return 200 <= r.status < 300
    except Exception as e:
        print("Error al enviar correo (Brevo):", e)
        if raise_on_error:
            raise RuntimeError(f"Error Brevo: {type(e).__name__}: {e}") from e
        return False


def enviar_correo(
    destinatario, asunto, html, adjuntos=None, raise_on_error=False, texto=None
):
    """Envía un correo HTML. Devuelve True si se envió, False si falló.

    adjuntos: lista de tuplas (nombre_archivo, mimetype, bytes, content_id).
    MAIL_PROVIDER=brevo usa la API HTTPS de Brevo; por defecto usa SMTP.
    """
    if os.getenv("MAIL_PROVIDER", "smtp").lower() == "brevo":
        return _enviar_brevo(destinatario, asunto, html, adjuntos, raise_on_error, texto)
    servidor = os.getenv("MAIL_SERVER", "smtp.gmail.com").strip()
    usuario = os.getenv("MAIL_USERNAME", "").strip()
    clave = os.getenv("MAIL_PASSWORD", "").strip()
    if servidor.lower() in ("smtp.gmail.com", "smtp.googlemail.com"):
        clave = "".join(clave.split())
    if not usuario or not clave:
        error = (
            "Faltan MAIL_USERNAME / MAIL_PASSWORD en backend/.env. "
            "Configura una cuenta remitente y su contraseña de aplicación SMTP."
        )
        print(f"Correo no enviado: {error}")
        if raise_on_error:
            raise RuntimeError(error)
        return False

    msg = EmailMessage()
    msg["Subject"] = asunto
    msg["From"] = os.getenv("MAIL_DEFAULT_SENDER", "").strip() or usuario
    msg["To"] = destinatario.strip()
    msg.set_content(texto or "Abre este mensaje en un cliente de correo compatible con HTML.")
    msg.add_alternative(html, subtype="html")

    for nombre, mimetype, contenido, cid in (adjuntos or []):
        maintype, subtype = mimetype.split("/", 1)
        msg.add_attachment(contenido, maintype=maintype, subtype=subtype,
                           filename=nombre, headers=[f"Content-ID: <{cid}>"])

    etapa = "conexión"
    try:
        servidor = servidor or "smtp.gmail.com"
        puerto = int(os.getenv("MAIL_PORT", "587"))
        if puerto == 465:
            etapa = "negociación TLS"
            smtp_cliente = smtplib.SMTP_SSL(
                servidor, puerto, timeout=20, context=ssl.create_default_context()
            )
        else:
            smtp_cliente = smtplib.SMTP(servidor, puerto, timeout=20)
        with smtp_cliente as smtp:
            if puerto != 465:
                smtp.ehlo()
                etapa = "negociación STARTTLS"
                smtp.starttls(context=ssl.create_default_context())
                smtp.ehlo()
            etapa = "autenticación"
            smtp.login(usuario, clave)
            etapa = "entrega"
            smtp.send_message(msg)
        return True
    except Exception as e:
        print(f"Error al enviar correo durante {etapa}:", e)
        if raise_on_error:
            raise RuntimeError(
                f"Error SMTP durante {etapa}: {type(e).__name__}: {e}"
            ) from e
        return False
