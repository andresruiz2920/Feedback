import { useCallback, useEffect, useState } from "react";
import Modal from "../../components/Modal.jsx";
import { api } from "../../api/client.js";
import { useToast } from "../../context/ToastContext.jsx";

export default function Trimestres({ abierto, onCerrar }) {
  const showToast = useToast();
  const [lista, setLista] = useState([]);
  const [nombre, setNombre] = useState("");
  const [inicio, setInicio] = useState("");
  const [fin, setFin] = useState("");
  const [activo, setActivo] = useState(false);
  const [guardando, setGuardando] = useState(false);

  const cargar = useCallback(() => {
    api.get("/api/trimestres").then(setLista).catch((e) => showToast(e.message, "error"));
  }, [showToast]);
  useEffect(() => { if (abierto) cargar(); }, [abierto, cargar]);

  const crear = async () => {
    if (!nombre.trim() || !inicio || !fin) return showToast("Completa nombre y fechas del trimestre.", "error");
    if (fin < inicio) return showToast("La fecha de fin no puede ser anterior a la de inicio.", "error");
    setGuardando(true);
    try {
      const r = await api.post("/api/crear-trimestre", { nombre: nombre.trim(), fechaInicio: inicio, fechaFin: fin, estado: activo });
      showToast(r.message, "success"); setNombre(""); setInicio(""); setFin(""); setActivo(false); cargar();
    } catch (e) { showToast(e.message, "error"); }
    finally { setGuardando(false); }
  };
  const alternar = async (t) => {
    try { const r = await api.put("/api/trimestre-toggle", { id: t.id, estado: !t.estado }); showToast(r.message, "success"); cargar(); }
    catch (e) { showToast(e.message, "error"); }
  };

  return (
    <Modal abierto={abierto} onCerrar={onCerrar} tamano="lg" icono="bi-calendar3" titulo="Crear y gestionar trimestres"
      pie={<button className="btn btn-secondary" onClick={onCerrar}>Cerrar</button>}>
      <div className="row g-3 mb-4">
        <div className="col-md-4"><label className="campo-label">Nombre</label><input className="campo-input" value={nombre} onChange={(e) => setNombre(e.target.value)} placeholder="Ej: Trimestre 4" /></div>
        <div className="col-md-4"><label className="campo-label">Fecha inicio</label><input type="date" className="campo-input" value={inicio} onChange={(e) => setInicio(e.target.value)} /></div>
        <div className="col-md-4"><label className="campo-label">Fecha fin</label><input type="date" className="campo-input" value={fin} onChange={(e) => setFin(e.target.value)} /></div>
        <div className="col-12 d-flex justify-content-between align-items-center">
          <div className="form-check form-switch"><input className="form-check-input" type="checkbox" id="trimActivo" checked={activo} onChange={(e) => setActivo(e.target.checked)} />
            <label className="form-check-label" htmlFor="trimActivo">Crear como trimestre activo</label></div>
          <button className="btn-ingresar w-auto px-4" disabled={guardando} onClick={crear}><i className="bi bi-plus-lg me-2"></i>Crear trimestre</button></div>
      </div>
      <div className="table-responsive"><table className="table feedback-tabla">
        <thead><tr><th>Trimestre</th><th>Inicio</th><th>Fin</th><th>Estado</th><th></th></tr></thead>
        <tbody>
          {lista.length === 0 && <tr><td colSpan="5" className="text-center text-muted">No hay trimestres creados.</td></tr>}
          {lista.map((t) => (
            <tr key={t.id}><td>{t.nombre}</td><td>{t.fechaInicio}</td><td>{t.fechaFin}</td>
              <td><span className={`badge ${t.estado ? "bg-success" : "bg-secondary"}`}>{t.estado ? "Activo" : "Inactivo"}</span></td>
              <td><button className={`btn btn-sm ${t.estado ? "btn-outline-secondary" : "btn-outline-success"}`} onClick={() => alternar(t)}>{t.estado ? "Desactivar" : "Activar"}</button></td></tr>))}
        </tbody></table></div>
    </Modal>
  );
}
