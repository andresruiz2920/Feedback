import { useEffect, useState } from "react";
import Modal from "../../components/Modal.jsx";
import { api } from "../../api/client.js";
import { useToast } from "../../context/ToastContext.jsx";

export default function Reporte({ abierto, onCerrar }) {
  const showToast = useToast();
  const [trimestres, setTrimestres] = useState([]);
  const [instructores, setInstructores] = useState([]);
  const [trimestre, setTrimestre] = useState("");
  const [instructor, setInstructor] = useState("todos");
  const [descargando, setDescargando] = useState(false);

  useEffect(() => {
    if (!abierto) return;
    api.get("/api/trimestres").then((t) => { setTrimestres(t); const a = t.find((x) => x.estado); if (a) setTrimestre(String(a.id)); });
    api.get("/api/instructores").then(setInstructores);
  }, [abierto]);

  const descargar = async () => {
    if (!trimestre) return showToast("Selecciona un trimestre.", "error");
    setDescargando(true);
    try {
      const { blob, nombre } = await api.descargar(`/api/reporte-trimestre?trimestre=${trimestre}&instructor=${instructor}`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a"); a.href = url; a.download = nombre; a.click();
      URL.revokeObjectURL(url);
      showToast("Reporte descargado.", "success");
    } catch (e) { showToast(e.message, "error"); }
    finally { setDescargando(false); }
  };

  return (
    <Modal abierto={abierto} onCerrar={onCerrar} centrado icono="bi-file-earmark-pdf" titulo="Reportes finales de trimestre"
      pie={<><button className="btn btn-secondary" onClick={onCerrar}>Cerrar</button>
        <button className="btn-ingresar w-auto px-4" disabled={descargando} onClick={descargar}>
          {descargando ? <><span className="spinner-border spinner-border-sm me-2"></span>Generando...</> : <><i className="bi bi-download me-2"></i>Descargar PDF</>}</button></>}>
      <div className="campo-grupo"><label className="campo-label"><i className="bi bi-calendar3 me-2"></i>Trimestre</label>
        <select className="campo-input" value={trimestre} onChange={(e) => setTrimestre(e.target.value)}>
          <option value="">— Selecciona —</option>{trimestres.map((t) => <option key={t.id} value={t.id}>{t.nombre}</option>)}</select></div>
      <div className="campo-grupo"><label className="campo-label"><i className="bi bi-person-badge me-2"></i>Instructor</label>
        <select className="campo-input" value={instructor} onChange={(e) => setInstructor(e.target.value)}>
          <option value="todos">Todos los instructores</option>{instructores.map((i) => <option key={i.id} value={i.id}>{i.nombre}</option>)}</select></div>
    </Modal>
  );
}
