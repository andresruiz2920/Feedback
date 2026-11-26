import { useCallback, useEffect, useRef, useState } from "react";
import Modal from "../../components/Modal.jsx";
import { api } from "../../api/client.js";
import { useToast } from "../../context/ToastContext.jsx";

/** Editor de preguntas reutilizado al crear y al editar. preguntas: [{id|null, texto}] */
function EditorPreguntas({ preguntas, setPreguntas }) {
  const cambiar = (i, texto) => setPreguntas((p) => p.map((x, k) => (k === i ? { ...x, texto } : x)));
  return (
    <div>
      {preguntas.map((p, i) => (
        <div key={i} className="d-flex gap-2 mb-2 align-items-start">
          <span className="badge bg-success mt-2">{i + 1}</span>
          <textarea className="campo-input" rows="2" value={p.texto} onChange={(e) => cambiar(i, e.target.value)} />
          <button type="button" className="btn btn-sm btn-outline-danger mt-1" onClick={() => setPreguntas((x) => x.filter((_, k) => k !== i))}><i className="bi bi-trash"></i></button>
        </div>))}
      <button type="button" className="btn btn-sm btn-outline-success" onClick={() => setPreguntas((x) => [...x, { id: null, texto: "" }])}>
        <i className="bi bi-plus-lg me-1"></i>Agregar pregunta</button>
    </div>
  );
}

/** Crear formulario: sube un Excel para extraer las preguntas o las escribe a mano. */
export function CrearFormulario({ abierto, onCerrar }) {
  const showToast = useToast();
  const [trimestres, setTrimestres] = useState([]);
  const [idTrimestre, setIdTrimestre] = useState("");
  const [inicio, setInicio] = useState("");
  const [fin, setFin] = useState("");
  const [preguntas, setPreguntas] = useState([]);
  const [leyendo, setLeyendo] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const inputRef = useRef();

  useEffect(() => {
    if (!abierto) return;
    api.get("/api/trimestres").then((t) => { setTrimestres(t); const a = t.find((x) => x.estado); if (a) setIdTrimestre(String(a.id)); });
  }, [abierto]);

  const cerrar = () => { setPreguntas([]); setInicio(""); setFin(""); onCerrar(); };

  const previsualizar = async (e) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setLeyendo(true);
    try {
      const fd = new FormData(); fd.append("archivo", f);
      const r = await api.subir("/api/previsualizar-formulario-excel", fd);
      setPreguntas(r.preguntas.map((t) => ({ id: null, texto: typeof t === "string" ? t : t.texto })));
      showToast(`Se detectaron ${r.preguntas.length} preguntas.`, "success");
    } catch (err) { showToast(err.message, "error"); }
    finally { setLeyendo(false); if (inputRef.current) inputRef.current.value = ""; }
  };

  const guardar = async () => {
    if (!idTrimestre) return showToast("Selecciona un trimestre.", "error");
    if (!inicio || !fin) return showToast("Indica las fechas de inicio y fin del período de evaluación.", "error");
    if (fin < inicio) return showToast("La fecha de fin no puede ser anterior a la de inicio.", "error");
    const limpias = preguntas.map((p) => p.texto.trim()).filter(Boolean);
    if (!limpias.length) return showToast("Agrega al menos una pregunta.", "error");
    setGuardando(true);
    try {
      const r = await api.post("/api/crear-formulario", { fechaInicio: inicio, fechaFin: fin, idTrimestre: Number(idTrimestre), preguntas: limpias });
      showToast(r.message, "success"); cerrar();
    } catch (err) { showToast(err.message, "error"); }
    finally { setGuardando(false); }
  };

  return (
    <Modal abierto={abierto} onCerrar={cerrar} tamano="lg" icono="bi-file-earmark-text" titulo="Crear formulario de evaluación"
      pie={<><button className="btn btn-secondary" onClick={cerrar}>Cancelar</button>
        <button className="btn-ingresar w-auto px-4" disabled={guardando} onClick={guardar}><i className="bi bi-check-lg me-2"></i>Guardar formulario</button></>}>
      <div className="row g-3 mb-3">
        <div className="col-md-4"><label className="campo-label">Trimestre</label>
          <select className="campo-input" value={idTrimestre} onChange={(e) => setIdTrimestre(e.target.value)}>
            <option value="">— Selecciona —</option>{trimestres.map((t) => <option key={t.id} value={t.id}>{t.nombre}</option>)}</select></div>
        <div className="col-md-4"><label className="campo-label">Inicio de evaluación</label><input type="date" className="campo-input" value={inicio} onChange={(e) => setInicio(e.target.value)} /></div>
        <div className="col-md-4"><label className="campo-label">Fin de evaluación</label><input type="date" className="campo-input" value={fin} onChange={(e) => setFin(e.target.value)} /></div>
      </div>
      <div className="recuperacion-info mb-3"><i className="bi bi-info-circle-fill"></i>
        <span>Sube el formulario en Excel (con preguntas numeradas 1.1, 1.2, …) para extraerlas automáticamente, o agrégalas manualmente.</span></div>
      <input ref={inputRef} type="file" accept=".xls,.xlsx" className="campo-input mb-3" onChange={previsualizar} />
      {leyendo && <p className="text-muted"><span className="spinner-border spinner-border-sm me-2"></span>Leyendo archivo...</p>}
      <EditorPreguntas preguntas={preguntas} setPreguntas={setPreguntas} />
    </Modal>
  );
}

/** Listado, vista, edición y eliminación de formularios. */
export function GestionFormularios({ abierto, onCerrar }) {
  const showToast = useToast();
  const [lista, setLista] = useState([]);
  const [trimestres, setTrimestres] = useState([]);
  const [filtro, setFiltro] = useState("");
  const [ver, setVer] = useState(null);
  const [edit, setEdit] = useState(null);
  const [preguntas, setPreguntas] = useState([]);
  const [guardando, setGuardando] = useState(false);

  const cargar = useCallback(() => {
    api.get("/api/formularios").then((d) => setLista(d.formularios || [])).catch((e) => showToast(e.message, "error"));
  }, [showToast]);
  useEffect(() => { if (abierto) { cargar(); api.get("/api/trimestres").then(setTrimestres); } }, [abierto, cargar]);

  const abrir = async (id, modo) => {
    try {
      const d = await api.get(`/api/formulario/${id}`);
      if (modo === "ver") setVer(d.formulario);
      else { setEdit(d.formulario); setPreguntas(d.formulario.criterios.map((c) => ({ id: c.id, texto: c.texto }))); }
    } catch (e) { showToast(e.message, "error"); }
  };
  const guardar = async () => {
    const limpias = preguntas.map((p) => ({ id: p.id, texto: p.texto.trim() })).filter((p) => p.texto);
    if (!limpias.length) return showToast("Debes agregar al menos una pregunta.", "error");
    setGuardando(true);
    try {
      const r = await api.put(`/api/formulario/${edit.id}`, {
        fechaInicio: edit.fechaInicio, fechaFin: edit.fechaFin, idTrimestre: edit.idTrimestre, estado: edit.estado, preguntas: limpias,
      });
      showToast(r.message, "success"); setEdit(null); cargar();
    } catch (e) { showToast(e.message, "error"); }
    finally { setGuardando(false); }
  };
  const eliminar = async (f) => {
    if (!window.confirm(`¿Eliminar el formulario del ${f.trimestre || "trimestre"}? Se eliminarán sus preguntas.`)) return;
    try { const r = await api.del(`/api/formulario/${f.id}`); showToast(r.message, "success"); cargar(); }
    catch (e) { showToast(e.message, "error"); }
  };

  const visibles = lista.filter((f) => !filtro || String(f.idTrimestre) === filtro);
  const setE = (k) => (e) => setEdit((x) => ({ ...x, [k]: e.target.value }));

  return (
    <>
      <Modal abierto={abierto} onCerrar={onCerrar} tamano="xl" icono="bi-clipboard-check" titulo="Gestionar formularios de evaluación"
        pie={<button className="btn btn-secondary" onClick={onCerrar}>Cerrar</button>}>
        <div className="mb-3"><label className="campo-label">Filtrar por trimestre</label>
          <select className="campo-input" value={filtro} onChange={(e) => setFiltro(e.target.value)}>
            <option value="">Todos</option>{trimestres.map((t) => <option key={t.id} value={t.id}>{t.nombre}</option>)}</select></div>
        <div className="table-responsive"><table className="table feedback-tabla">
          <thead><tr><th>Trimestre</th><th>Período de evaluación</th><th>Preguntas</th><th>Estado</th><th>Creado</th><th></th></tr></thead>
          <tbody>
            {visibles.length === 0 && <tr><td colSpan="6" className="text-center text-muted">No hay formularios.</td></tr>}
            {visibles.map((f) => (
              <tr key={f.id}><td>{f.trimestre}</td><td>{f.fechaInicio} → {f.fechaFin}</td><td>{f.totalCriterios}</td>
                <td><span className={`badge ${f.estado ? "bg-success" : "bg-secondary"}`}>{f.estado ? "Activo" : "Inactivo"}</span></td>
                <td style={{ fontSize: "0.8rem" }}>{String(f.fechaCreacion || "").slice(0, 10)}</td>
                <td className="text-nowrap">
                  <button className="btn btn-sm btn-outline-primary me-1" onClick={() => abrir(f.id, "ver")}><i className="bi bi-eye"></i></button>
                  <button className="btn btn-sm btn-outline-success me-1" onClick={() => abrir(f.id, "editar")}><i className="bi bi-pencil"></i></button>
                  <button className="btn btn-sm btn-outline-danger" onClick={() => eliminar(f)}><i className="bi bi-trash"></i></button></td></tr>))}
          </tbody></table></div>
      </Modal>

      <Modal abierto={!!ver} onCerrar={() => setVer(null)} tamano="lg" icono="bi-eye" titulo={`Formulario — ${ver?.trimestre || ""}`}
        pie={<button className="btn btn-secondary" onClick={() => setVer(null)}>Cerrar</button>}>
        {ver && (<>
          <p><strong>Período:</strong> {ver.fechaInicio} → {ver.fechaFin} · <span className={`badge ${ver.estado ? "bg-success" : "bg-secondary"}`}>{ver.estado ? "Activo" : "Inactivo"}</span></p>
          <ol>{ver.criterios.map((c) => <li key={c.id} className="mb-2">{c.texto}</li>)}</ol></>)}
      </Modal>

      <Modal abierto={!!edit} onCerrar={() => setEdit(null)} tamano="lg" icono="bi-pencil-square" titulo="Editar formulario"
        pie={<><button className="btn btn-secondary" onClick={() => setEdit(null)}>Cancelar</button>
          <button className="btn-ingresar w-auto px-4" disabled={guardando} onClick={guardar}><i className="bi bi-check-lg me-2"></i>Guardar cambios</button></>}>
        {edit && (<>
          <div className="row g-3 mb-3">
            <div className="col-md-3"><label className="campo-label">Trimestre</label>
              <select className="campo-input" value={edit.idTrimestre || ""} onChange={(e) => setEdit((x) => ({ ...x, idTrimestre: Number(e.target.value) }))}>
                {trimestres.map((t) => <option key={t.id} value={t.id}>{t.nombre}</option>)}</select></div>
            <div className="col-md-3"><label className="campo-label">Inicio</label><input type="date" className="campo-input" value={edit.fechaInicio || ""} onChange={setE("fechaInicio")} /></div>
            <div className="col-md-3"><label className="campo-label">Fin</label><input type="date" className="campo-input" value={edit.fechaFin || ""} onChange={setE("fechaFin")} /></div>
            <div className="col-md-3"><label className="campo-label">Estado</label>
              <select className="campo-input" value={edit.estado ? "1" : "0"} onChange={(e) => setEdit((x) => ({ ...x, estado: e.target.value === "1" }))}>
                <option value="1">Activo</option><option value="0">Inactivo</option></select></div>
          </div>
          <EditorPreguntas preguntas={preguntas} setPreguntas={setPreguntas} /></>)}
      </Modal>
    </>
  );
}
