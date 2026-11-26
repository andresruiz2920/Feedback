import { useCallback, useEffect, useState } from "react";
import Modal from "../../components/Modal.jsx";
import { api } from "../../api/client.js";
import { useToast } from "../../context/ToastContext.jsx";

export default function Asignaciones({ abierto, onCerrar }) {
  const showToast = useToast();
  const [trimestres, setTrimestres] = useState([]);
  const [instructores, setInstructores] = useState([]);
  const [fichas, setFichas] = useState([]);
  const [asignaciones, setAsignaciones] = useState([]);
  const [idTrimestre, setIdTrimestre] = useState("");
  const [ficha, setFicha] = useState("");
  const [seleccion, setSeleccion] = useState([]);
  const [filtro, setFiltro] = useState("");
  const [guardando, setGuardando] = useState(false);

  const cargarAsignaciones = useCallback(() => {
    api.get("/api/asignaciones").then(setAsignaciones).catch((e) => showToast(e.message, "error"));
  }, [showToast]);

  useEffect(() => {
    if (!abierto) return;
    api.get("/api/trimestres").then((t) => { setTrimestres(t); const a = t.find((x) => x.estado); if (a) setIdTrimestre(String(a.id)); });
    api.get("/api/instructores").then(setInstructores);
    api.get("/api/fichas").then(setFichas);
    cargarAsignaciones();
  }, [abierto, cargarAsignaciones]);

  const alternar = (id) => setSeleccion((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));

  const asignar = async () => {
    if (!idTrimestre) return showToast("Selecciona un trimestre.", "error");
    if (!ficha) return showToast("Selecciona una ficha.", "error");
    if (!seleccion.length) return showToast("Selecciona al menos un instructor.", "error");
    setGuardando(true);
    try {
      const r = await api.post("/api/asignar-instructor", { idTrimestre: Number(idTrimestre), numeroFicha: ficha, idInstructores: seleccion });
      showToast(r.message, "success"); setSeleccion([]); cargarAsignaciones();
    } catch (e) { showToast(e.message, "error"); }
    finally { setGuardando(false); }
  };
  const eliminar = async (a) => {
    if (!window.confirm(`¿Eliminar la asignación de ${a.instructor} a la ficha ${a.ficha}?`)) return;
    try { const r = await api.del(`/api/eliminar-asignacion/${a.id}`); showToast(r.message, "success"); cargarAsignaciones(); }
    catch (e) { showToast(e.message, "error"); }
  };

  const visibles = instructores.filter((i) => !filtro.trim() || `${i.nombre} ${i.numDoc}`.toLowerCase().includes(filtro.trim().toLowerCase()));

  return (
    <Modal abierto={abierto} onCerrar={onCerrar} tamano="xl" icono="bi-people" titulo="Asignar instructores a fichas"
      pie={<button className="btn btn-secondary" onClick={onCerrar}>Cerrar</button>}>
      <div className="row g-3 mb-3">
        <div className="col-md-6"><label className="campo-label"><i className="bi bi-calendar3 me-2"></i>Trimestre</label>
          <select className="campo-input" value={idTrimestre} onChange={(e) => setIdTrimestre(e.target.value)}>
            <option value="">— Selecciona —</option>{trimestres.map((t) => <option key={t.id} value={t.id}>{t.nombre}{t.estado ? " (activo)" : ""}</option>)}</select></div>
        <div className="col-md-6"><label className="campo-label"><i className="bi bi-journals me-2"></i>Ficha</label>
          <select className="campo-input" value={ficha} onChange={(e) => setFicha(e.target.value)}>
            <option value="">— Selecciona —</option>{fichas.map((f) => <option key={f.numero} value={f.numero}>{f.numero}{f.programa ? ` — ${f.programa}` : ""}</option>)}</select></div>
      </div>
      <label className="campo-label"><i className="bi bi-person-badge me-2"></i>Instructores ({seleccion.length} seleccionados)</label>
      <input className="campo-input mb-2" value={filtro} onChange={(e) => setFiltro(e.target.value)} placeholder="Buscar instructor..." />
      <div className="border rounded p-2 mb-3" style={{ maxHeight: 180, overflow: "auto" }}>
        {visibles.map((i) => (
          <div className="form-check" key={i.id}>
            <input className="form-check-input" type="checkbox" id={`ins${i.id}`} checked={seleccion.includes(i.id)} onChange={() => alternar(i.id)} />
            <label className="form-check-label" htmlFor={`ins${i.id}`}>{i.nombre} <small className="text-muted">({i.numDoc})</small></label></div>))}
        {visibles.length === 0 && <span className="text-muted">Sin instructores.</span>}
      </div>
      <div className="text-end mb-4"><button className="btn-ingresar w-auto px-4" disabled={guardando} onClick={asignar}><i className="bi bi-check-lg me-2"></i>Asignar</button></div>

      <h6 style={{ fontWeight: 600, color: "#1e293b" }}><i className="bi bi-table me-2"></i>Asignaciones existentes</h6>
      <div className="table-responsive"><table className="table feedback-tabla">
        <thead><tr><th>Instructor</th><th>Ficha</th><th>Programa</th><th>Trimestre</th><th></th></tr></thead>
        <tbody>
          {asignaciones.length === 0 && <tr><td colSpan="5" className="text-center text-muted">No hay asignaciones.</td></tr>}
          {asignaciones.map((a) => (
            <tr key={a.id}><td>{a.instructor}<br /><small className="text-muted">{a.numDoc}</small></td><td><span className="badge-ficha">{a.ficha}</span></td>
              <td style={{ fontSize: "0.8rem" }}>{a.programa}</td>
              <td>{a.trimestre} {a.trimestreActivo && <span className="badge bg-success">activo</span>}</td>
              <td><button className="btn btn-sm btn-outline-danger" onClick={() => eliminar(a)}><i className="bi bi-trash"></i></button></td></tr>))}
        </tbody></table></div>
    </Modal>
  );
}
