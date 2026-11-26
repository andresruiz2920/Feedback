import { useEffect, useMemo, useState } from "react";
import Modal from "../../components/Modal.jsx";
import { api } from "../../api/client.js";

export default function GestionAprendices({ abierto, onCerrar }) {
  const [lista, setLista] = useState([]);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState("");
  const [ficha, setFicha] = useState("");
  const [texto, setTexto] = useState("");
  const [estado, setEstado] = useState("");

  useEffect(() => {
    if (!abierto) return;
    setCargando(true); setError("");
    api.get("/api/aprendices").then((d) => setLista(d.aprendices || [])).catch((e) => setError(e.message)).finally(() => setCargando(false));
  }, [abierto]);

  const fichas = useMemo(() => [...new Set(lista.map((a) => a.ficha).filter(Boolean))].sort(), [lista]);
  const filtrada = lista.filter((a) =>
    (!ficha || a.ficha === ficha) && (!estado || a.estado === estado) &&
    (!texto.trim() || `${a.nombre} ${a.numDoc}`.toLowerCase().includes(texto.trim().toLowerCase())));

  return (
    <Modal abierto={abierto} onCerrar={onCerrar} tamano="xl" icono="bi-person-gear" titulo="Gestionar Cuentas de Aprendices"
      pie={<button className="btn btn-secondary" onClick={onCerrar}>Cerrar</button>}>
      <div className="row g-2 mb-4">
        <div className="col-md-3"><label className="campo-label"><i className="bi bi-journals me-2"></i>Ficha</label>
          <select className="campo-input" value={ficha} onChange={(e) => setFicha(e.target.value)}>
            <option value="">Todas</option>{fichas.map((f) => <option key={f} value={f}>{f}</option>)}</select></div>
        <div className="col-md-5"><label className="campo-label"><i className="bi bi-search me-2"></i>Nombre o documento</label>
          <input className="campo-input" value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Buscar..." /></div>
        <div className="col-md-4"><label className="campo-label"><i className="bi bi-toggle-on me-2"></i>Estado</label>
          <select className="campo-input" value={estado} onChange={(e) => setEstado(e.target.value)}>
            <option value="">Todos</option><option value="En formación">En formación</option><option value="Deserción">Deserción</option></select></div>
      </div>
      {error && <div className="alert-error">{error}</div>}
      {cargando ? <p className="text-center text-muted">Cargando...</p> : (
        <div className="table-responsive"><table className="table feedback-tabla">
          <thead><tr><th>Nombre</th><th>Documento</th><th>Ficha</th><th>Programa</th><th>Correo</th><th>Estado</th></tr></thead>
          <tbody>
            {filtrada.length === 0 && <tr><td colSpan="6" className="text-center text-muted">Sin resultados.</td></tr>}
            {filtrada.map((a) => (
              <tr key={a.id}><td>{a.nombre}</td><td>{a.tipoDoc} {a.numDoc}</td><td><span className="badge-ficha">{a.ficha || "—"}</span></td>
                <td style={{ fontSize: "0.8rem" }}>{a.programa}</td><td style={{ fontSize: "0.8rem" }}>{a.correo}</td>
                <td><span className={`badge ${a.estado === "En formación" ? "bg-success" : "bg-secondary"}`}>{a.estado}</span></td></tr>))}
          </tbody></table></div>)}
      <small className="text-muted">{filtrada.length} de {lista.length} aprendices</small>
    </Modal>
  );
}
