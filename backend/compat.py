"""Pequeña capa de compatibilidad Flask -> FastAPI.

El proyecto original está escrito con Flask. Para conservar EXACTAMENTE la
misma lógica de negocio (consultas, validaciones, mensajes) las rutas se
mantienen casi idénticas y esta capa expone los mismos nombres que usaba
Flask: ``request``, ``session``, ``jsonify`` y ``send_file``.

Cada ruta se ejecuta en un hilo (las consultas a la BD son síncronas) y
``request``/``session`` apuntan a la petición actual mediante ``contextvars``.
"""
import contextvars
import shutil

from fastapi import APIRouter, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, Response
from starlette.concurrency import run_in_threadpool

router = APIRouter()
_ctx = contextvars.ContextVar("peticion_actual")


class _Contexto:
    def __init__(self, request, json_body, form, files):
        self.request = request
        self.json = json_body
        self.form = form
        self.files = files


class FileStorage:
    """Adaptador mínimo con la interfaz de werkzeug.FileStorage."""

    def __init__(self, upload):
        self.filename = upload.filename or ""
        self.stream = upload.file
        self.mimetype = upload.content_type

    def read(self, *args):
        return self.stream.read(*args)

    def save(self, destino):
        self.stream.seek(0)
        with open(destino, "wb") as f:
            shutil.copyfileobj(self.stream, f)


class _Args:
    def __init__(self, query_params):
        self._qp = query_params

    def get(self, key, default=None, type=None):
        valor = self._qp.get(key)
        if valor is None:
            return default
        if type is not None:
            try:
                return type(valor)
            except (TypeError, ValueError):
                return default
        return valor

    def __contains__(self, key):
        return key in self._qp


class _RequestProxy:
    @property
    def _c(self):
        return _ctx.get()

    @property
    def method(self):
        return self._c.request.method

    @property
    def args(self):
        return _Args(self._c.request.query_params)

    @property
    def form(self):
        return self._c.form

    @property
    def files(self):
        return self._c.files

    def get_json(self, silent=False, force=False):
        return self._c.json


class _SessionProxy:
    @property
    def _s(self):
        return _ctx.get().request.session

    def __getitem__(self, k):
        return self._s[k]

    def __setitem__(self, k, v):
        self._s[k] = v

    def __delitem__(self, k):
        del self._s[k]

    def __contains__(self, k):
        return k in self._s

    def get(self, k, default=None):
        return self._s.get(k, default)

    def pop(self, k, *default):
        return self._s.pop(k, *default)

    def clear(self):
        self._s.clear()


request = _RequestProxy()
session = _SessionProxy()


def jsonify(*args, **kwargs):
    if kwargs:
        cuerpo = kwargs
    elif len(args) == 1:
        cuerpo = args[0]
    else:
        cuerpo = list(args)
    return JSONResponse(jsonable_encoder(cuerpo))


def send_file(buffer, mimetype="application/octet-stream",
              as_attachment=False, download_name=None):
    cabeceras = {}
    if as_attachment and download_name:
        cabeceras["Content-Disposition"] = f'attachment; filename="{download_name}"'
    return Response(content=buffer.getvalue(), media_type=mimetype, headers=cabeceras)


def _a_respuesta(resultado):
    if isinstance(resultado, tuple):
        cuerpo, codigo = resultado[0], resultado[1]
        resp = _a_respuesta(cuerpo)
        resp.status_code = codigo
        return resp
    if isinstance(resultado, Response):
        return resultado
    return JSONResponse(jsonable_encoder(resultado))


async def _construir_contexto(req: Request):
    json_body, form, files = None, {}, {}
    tipo = (req.headers.get("content-type") or "").lower()
    if req.method in ("POST", "PUT", "PATCH", "DELETE"):
        if "application/json" in tipo:
            try:
                json_body = await req.json()
            except Exception:
                json_body = None
        elif "multipart/form-data" in tipo or "application/x-www-form-urlencoded" in tipo:
            datos = await req.form()
            for clave, valor in datos.multi_items():
                if hasattr(valor, "filename"):
                    files[clave] = FileStorage(valor)
                else:
                    form[clave] = valor
    return _Contexto(req, json_body, form, files)


def route(path, methods=("GET",)):
    """Equivalente de @app.route: registra la función como endpoint FastAPI.

    Acepta la sintaxis de Flask para parámetros: <int:id> y <nombre>.
    """
    import re
    ruta = re.sub(r"<int:(\w+)>", r"{\1:int}", path)
    ruta = re.sub(r"<(\w+)>", r"{\1}", ruta)

    def decorador(fn):
        async def endpoint(req: Request):
            ctx = await _construir_contexto(req)
            token = _ctx.set(ctx)
            try:
                resultado = await run_in_threadpool(fn, **req.path_params)
            finally:
                _ctx.reset(token)
            return _a_respuesta(resultado)

        router.add_api_route(ruta, endpoint, methods=list(methods),
                             name=fn.__name__, response_model=None)
        return fn

    return decorador
