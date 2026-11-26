// Cliente HTTP: todas las llamadas usan cookies de sesión (credentials: include).
async function parsear(resp) {
  const tipo = resp.headers.get("content-type") || "";
  let data = null;
  if (tipo.includes("application/json")) {
    try {
      data = await resp.json();
    } catch {
      data = null;
    }
  }
  return { ok: resp.ok, status: resp.status, data };
}

async function pedir(url, opciones = {}) {
  const resp = await fetch(url, { credentials: "include", ...opciones });
  const { ok, status, data } = await parsear(resp);
  if (status === 401 || (status === 403 && !url.includes("/api/login"))) {
    // sesión caducada o rol no autorizado
    window.dispatchEvent(new CustomEvent("feedback:no-autorizado"));
  }
  if (!ok) {
    const mensaje = (data && (data.message || data.detail)) || "Error de conexión con el servidor.";
    const error = new Error(mensaje);
    error.status = status;
    error.data = data;
    throw error;
  }
  return data;
}

const JSON_HEADERS = { "Content-Type": "application/json" };

export const api = {
  get: (url) => pedir(url),
  post: (url, cuerpo) =>
    pedir(url, { method: "POST", headers: JSON_HEADERS, body: JSON.stringify(cuerpo ?? {}) }),
  put: (url, cuerpo) =>
    pedir(url, { method: "PUT", headers: JSON_HEADERS, body: JSON.stringify(cuerpo ?? {}) }),
  del: (url) => pedir(url, { method: "DELETE" }),
  // Envío de archivos (multipart/form-data): el navegador pone el boundary.
  subir: (url, formData) => pedir(url, { method: "POST", body: formData }),
  // Descarga de archivos binarios (PDF)
  async descargar(url) {
    const resp = await fetch(url, { credentials: "include" });
    if (!resp.ok) {
      let mensaje = "No se pudo descargar el archivo.";
      try {
        const d = await resp.json();
        mensaje = d.message || mensaje;
      } catch {
        /* sin cuerpo JSON */
      }
      throw new Error(mensaje);
    }
    const cd = resp.headers.get("content-disposition") || "";
    const m = cd.match(/filename="?([^";]+)"?/i);
    return { blob: await resp.blob(), nombre: m ? m[1] : "reporte.pdf" };
  },
};
