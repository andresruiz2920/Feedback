import { useRef, useState } from "react";
import Modal from "../../components/Modal.jsx";
import { api } from "../../api/client.js";

/**
 * Carga masiva desde el reporte de SENA (aprendices) o desde un archivo (instructores).
 * tipo: "aprendices" | "instructores"
 */
export default function CargaMasiva({ abierto, onCerrar, tipo }) {
  const esAprendiz = tipo === "aprendices";
  const endpoint = esAprendiz ? "/api/cargar-aprendices-csv" : "/api/cargar-instructores-csv";
  const inputRef = useRef();
  const [archivo, setArchivo] = useState(null);
  const [cargando, setCargando] = useState(false);
  const [resultado, setResultado] = useState(null);
  const [error, setError] = useState("");

  const cerrar = () => { setArchivo(null); setResultado(null); setError(""); onCerrar(); };

  const procesar = async () => {
    if (!archivo) return setError("Selecciona un archivo primero.");
    setError(""); setResultado(null); setCargando(true);
    try {
      const fd = new FormData();
      fd.append("archivo", archivo);
      setResultado(await api.subir(endpoint, fd));
    } catch (e) { setError(e.message); }
    finally { setCargando(false); }
  };

  const r = resultado;
  const Dato = ({ n, t, color = "#333", fondo = "#f8f9fa" }) => (
    <div className="col-6 col-md-3"><div className="text-center p-2 rounded" style={{ background: fondo }}>
      <div style={{ fontSize: 24, fontWeight: 700, color }}>{n ?? 0}</div><div style={{ fontSize: 12, color: "#666" }}>{t}</div></div></div>
  );

  return (
    <Modal abierto={abierto} onCerrar={cerrar} tamano="lg" icono="bi-file-earmark-arrow-up"
      titulo={esAprendiz ? "Cargar aprendices (reporte SENA)" : "Cargar instructores"}
      pie={<>
        <button className="btn btn-secondary" onClick={cerrar}>Cerrar</button>
        <button className="btn-ingresar w-auto px-4" disabled={cargando || !archivo} onClick={procesar}>
          {cargando ? <><span className="spinner-border spinner-border-sm me-2"></span>Procesando...</> : <><i className="bi bi-upload me-2"></i>Procesar archivo</>}
        </button></>}>
      <div className="recuperacion-info mb-3">
        <i className="bi bi-info-circle-fill"></i>
        <span>
          {esAprendiz
            ? "Sube el reporte de aprendices de SENA (.xls, .xlsx o .csv). Si la ficha no existe se crean los aprendices “En formación”; si ya existe se sincroniza (actualiza datos y da de baja a los cancelados/retirados). Se envía un correo con las credenciales a cada aprendiz nuevo."
            : "Sube el archivo de instructores (.xls, .xlsx o .csv). Se crean o actualizan los instructores y se envían las credenciales por correo."}
        </span>
      </div>
      <input ref={inputRef} type="file" accept=".xls,.xlsx,.csv" className="campo-input"
        onChange={(e) => { setArchivo(e.target.files?.[0] || null); setResultado(null); setError(""); }} />
      {archivo && <small className="text-muted d-block mt-1"><i className="bi bi-paperclip me-1"></i>{archivo.name}</small>}

      {error && <div className="alert-error mt-3"><i className="bi bi-exclamation-triangle-fill me-2"></i>{error}</div>}

      {r && (
        <div className="mt-4">
          <div className={`alert ${r.success ? "alert-success" : "alert-danger"}`}>{r.message}</div>
          {esAprendiz && r.modo && <p className="mb-2"><span className="badge bg-secondary">Modo: {r.modo === "creacion" ? "creación" : "sincronización"}</span> {r.ficha && <span className="badge-ficha ms-2">Ficha {r.ficha}</span>}</p>}
          <div className="row g-2 mb-3">
            <Dato n={r.creados} t="Creados" color="#155724" fondo="#d4edda" />
            <Dato n={r.actualizados} t="Actualizados" color="#0c4a6e" fondo="#e0f2fe" />
            {esAprendiz && <Dato n={r.dados_de_baja} t="Dados de baja" color="#856404" fondo="#fff3cd" />}
            {!esAprendiz && <Dato n={r.eliminados} t="Eliminados" color="#856404" fondo="#fff3cd" />}
            <Dato n={r.sin_cambios} t="Sin cambios" />
            <Dato n={r.correos_enviados} t="Correos enviados" color="#155724" fondo="#d4edda" />
            <Dato n={r.correos_fallidos} t="Correos no enviados" color="#721c24" fondo="#f8d7da" />
            <Dato n={r.errores} t="Errores" color="#721c24" fondo="#f8d7da" />
          </div>
          {r.detalle_errores?.length > 0 && (
            <div className="border rounded p-2" style={{ maxHeight: 180, overflow: "auto", fontSize: "0.85rem" }}>
              {r.detalle_errores.map((e, i) => <div key={i} className="text-danger">• {typeof e === "string" ? e : JSON.stringify(e)}</div>)}
            </div>
          )}
        </div>
      )}
    </Modal>
  );
}
