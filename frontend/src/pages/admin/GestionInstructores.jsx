import { useCallback, useEffect, useState } from "react";
import Modal from "../../components/Modal.jsx";
import { api } from "../../api/client.js";
import { useToast } from "../../context/ToastContext.jsx";

const AVATAR = "/static/img/instructores/default-avatar.png";

export default function GestionInstructores({ abierto, onCerrar }) {
  const showToast = useToast();
  const [lista, setLista] = useState([]);
  const [texto, setTexto] = useState("");
  const [cargando, setCargando] = useState(false);
  const [edit, setEdit] = useState(null); // objeto en edición
  const [guardando, setGuardando] = useState(false);

  const cargar = useCallback(() => {
    setCargando(true);
    api.get("/api/instructores").then(setLista).catch((e) => showToast(e.message, "error")).finally(() => setCargando(false));
  }, [showToast]);
  useEffect(() => { if (abierto) cargar(); }, [abierto, cargar]);

  const abrirEditar = async (id) => {
    try { const d = await api.get(`/api/instructor/${id}`); setEdit(d.instructor); }
    catch (e) { showToast(e.message, "error"); }
  };
  const guardar = async () => {
    setGuardando(true);
    try {
      const r = await api.put(`/api/instructor/${edit.id}`, {
        nombre: edit.nombres, apellido: edit.apellidos, numeroDocumento: edit.numDoc,
        plantaContrato: edit.plantaContrato, correoPersonal: edit.correoPersonal, correoSena: edit.correoSena,
      });
      showToast(r.message, "success"); setEdit(null); cargar();
    } catch (e) { showToast(e.message, "error"); }
    finally { setGuardando(false); }
  };
  const eliminar = async (i) => {
    if (!window.confirm(`¿Eliminar al instructor ${i.nombre}? Esta acción no se puede deshacer.`)) return;
    try { const r = await api.del(`/api/instructor/${i.id}`); showToast(r.message, "success"); cargar(); }
    catch (e) { showToast(e.message, "error"); }
  };

  const filtrada = lista.filter((i) => !texto.trim() || `${i.nombre} ${i.numDoc}`.toLowerCase().includes(texto.trim().toLowerCase()));
  const set = (k) => (e) => setEdit((x) => ({ ...x, [k]: e.target.value }));

  return (
    <>
      <Modal abierto={abierto} onCerrar={onCerrar} tamano="xl" icono="bi-person-gear" titulo="Gestionar Cuentas de Instructores"
        pie={<button className="btn btn-secondary" onClick={onCerrar}>Cerrar</button>}>
        <div className="mb-3"><label className="campo-label"><i className="bi bi-search me-2"></i>Nombre o documento</label>
          <input className="campo-input" value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Buscar..." /></div>
        {cargando ? <p className="text-center text-muted">Cargando...</p> : (
          <div className="table-responsive"><table className="table feedback-tabla">
            <thead><tr><th></th><th>Nombre</th><th>Documento</th><th>Planta/Contrato</th><th>Correo personal</th><th>Correo SENA</th><th>Acciones</th></tr></thead>
            <tbody>
              {filtrada.length === 0 && <tr><td colSpan="7" className="text-center text-muted">Sin resultados.</td></tr>}
              {filtrada.map((i) => (
                <tr key={i.id}>
                  <td><img src={i.fotoUrl || AVATAR} alt="" className="rounded-circle" style={{ width: 34, height: 34, objectFit: "cover" }} /></td>
                  <td>{i.nombre}</td><td>{i.numDoc}</td><td>{i.plantaContrato}</td>
                  <td style={{ fontSize: "0.8rem" }}>{i.correoPersonal}</td><td style={{ fontSize: "0.8rem" }}>{i.correoSena}</td>
                  <td className="text-nowrap">
                    <button className="btn btn-sm btn-outline-success me-1" onClick={() => abrirEditar(i.id)}><i className="bi bi-pencil"></i></button>
                    <button className="btn btn-sm btn-outline-danger" onClick={() => eliminar(i)}><i className="bi bi-trash"></i></button></td></tr>))}
            </tbody></table></div>)}
      </Modal>

      <Modal abierto={!!edit} onCerrar={() => setEdit(null)} icono="bi-pencil-square" titulo="Editar instructor"
        pie={<><button className="btn btn-secondary" onClick={() => setEdit(null)}>Cancelar</button>
          <button className="btn-ingresar w-auto px-4" disabled={guardando} onClick={guardar}><i className="bi bi-check-lg me-2"></i>Guardar cambios</button></>}>
        {edit && (<div className="row g-3">
          <div className="col-md-6"><label className="campo-label">Nombres</label><input className="campo-input" value={edit.nombres} onChange={set("nombres")} /></div>
          <div className="col-md-6"><label className="campo-label">Apellidos</label><input className="campo-input" value={edit.apellidos} onChange={set("apellidos")} /></div>
          <div className="col-md-6"><label className="campo-label">Número de documento</label><input className="campo-input" value={edit.numDoc} onChange={set("numDoc")} /></div>
          <div className="col-md-6"><label className="campo-label">Planta / contrato</label><input className="campo-input" value={edit.plantaContrato} onChange={set("plantaContrato")} /></div>
          <div className="col-md-6"><label className="campo-label">Correo personal</label><input type="email" className="campo-input" value={edit.correoPersonal} onChange={set("correoPersonal")} /></div>
          <div className="col-md-6"><label className="campo-label">Correo SENA</label><input type="email" className="campo-input" value={edit.correoSena} onChange={set("correoSena")} /></div>
        </div>)}
      </Modal>
    </>
  );
}
