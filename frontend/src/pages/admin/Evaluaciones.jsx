import { useEffect, useState } from "react";
import Modal from "../../components/Modal.jsx";
import DashboardRendimiento from "../../components/DashboardRendimiento.jsx";
import Estrellas from "../../components/Estrellas.jsx";
import { api } from "../../api/client.js";
import { useToast } from "../../context/ToastContext.jsx";

const AVATAR = "/static/img/instructores/default-avatar.png";

/** Panel "Gestionar evaluaciones": por ficha (quién evaluó a quién) o por instructor (dashboard). */
export default function Evaluaciones({ abierto, onCerrar }) {
  const showToast = useToast();
  const [trimestres, setTrimestres] = useState([]);
  const [idTrimestre, setIdTrimestre] = useState("");
  const [panel, setPanel] = useState(null);
  const [cargando, setCargando] = useState(false);
  const [vista, setVista] = useState(null); // 'ficha' | 'instructor'
  const [fichaSel, setFichaSel] = useState(null);
  const [instSel, setInstSel] = useState(null);
  const [fichaInstSel, setFichaInstSel] = useState(null);
  const [dash, setDash] = useState(null);
  const [detalle, setDetalle] = useState(null);
  const [textoFicha, setTextoFicha] = useState("");

  useEffect(() => {
    if (!abierto) return;
    api.get("/api/trimestres").then((t) => { setTrimestres(t); const a = t.find((x) => x.estado); if (a) setIdTrimestre(String(a.id)); });
  }, [abierto]);

  const reiniciar = () => { setVista(null); setFichaSel(null); setInstSel(null); setFichaInstSel(null); setDash(null); };

  useEffect(() => {
    reiniciar(); setPanel(null);
    if (!idTrimestre) return;
    setCargando(true);
    api.get(`/api/evaluaciones-panel?idtrimestre=${idTrimestre}`).then(setPanel).catch((e) => showToast(e.message, "error")).finally(() => setCargando(false));
  }, [idTrimestre, showToast]);

  const cerrar = () => { reiniciar(); setPanel(null); setDetalle(null); onCerrar(); };

  const verEvaluacion = async (id) => {
    try { setDetalle((await api.get(`/api/evaluacion-detalle/${id}`)).evaluacion); }
    catch (e) { showToast(e.message, "error"); }
  };

  const construirDash = (r, general) => ({
    esGeneral: general, mostrarAprendiz: true,
    promedio_general: r.promedio_general, total_evaluaciones: r.total_evaluaciones, aprendices: r.aprendices ?? 0,
    por_criterio: r.por_criterio, distribucion: r.distribucion,
    comentarios: (r.comentarios || []).map((c) => ({ ...c, estrellas: Math.round(c.promedio) })),
  });

  const abrirDashFicha = async (inst, f) => {
    setFichaInstSel(f); setDash(null);
    try {
      const r = await api.get(`/api/instructor-estadisticas/${inst.idinstructor}/${f.idficha}/${idTrimestre}`);
      setDash({ ...construirDash(r, false), aprendices: f.aprendices.filter((a) => a.estado === "En formación").length });
    } catch (e) { showToast(e.message, "error"); }
  };

  // Rendimiento general del instructor: consolida todas sus fichas.
  const abrirDashGeneral = async (inst) => {
    setFichaInstSel({ idficha: "general" }); setDash(null);
    try {
      const res = await Promise.all(inst.fichas.map((f) => api.get(`/api/instructor-estadisticas/${inst.idinstructor}/${f.idficha}/${idTrimestre}`)));
      let suma = 0, total = 0;
      const dist = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 }, crit = {}, coments = [];
      res.forEach((r, k) => {
        total += r.total_evaluaciones; suma += r.promedio_general * r.total_evaluaciones;
        Object.keys(r.distribucion || {}).forEach((n) => { dist[n] = (dist[n] || 0) + r.distribucion[n]; });
        r.por_criterio.forEach((c) => { crit[c.id] = crit[c.id] || { id: c.id, texto: c.texto, suma: 0, total: 0 }; crit[c.id].suma += c.promedio * c.total; crit[c.id].total += c.total; });
        r.comentarios.forEach((c) => coments.push({ ...c, estrellas: Math.round(c.promedio), ficha: inst.fichas[k].numeroficha }));
      });
      setDash({
        esGeneral: true, mostrarAprendiz: true, promedio_general: total ? parseFloat((suma / total).toFixed(1)) : 0, total_evaluaciones: total,
        aprendices: inst.fichas.reduce((n, f) => n + f.aprendices.filter((a) => a.estado === "En formación").length, 0),
        por_criterio: Object.values(crit).map((c) => ({ id: c.id, texto: c.texto, promedio: c.total ? parseFloat((c.suma / c.total).toFixed(1)) : 0, total: c.total })),
        distribucion: dist, comentarios: coments,
      });
    } catch (e) { showToast(e.message, "error"); }
  };

  const Atras = ({ onClick, texto }) => <button className="btn btn-sm btn-outline-secondary mb-3" onClick={onClick}><i className="bi bi-arrow-left me-1"></i>{texto}</button>;
  const fichasPanel = (panel?.fichas || []).filter((f) => !textoFicha.trim() || f.numeroficha.includes(textoFicha.trim()) || (f.programa || "").toLowerCase().includes(textoFicha.trim().toLowerCase()));

  return (
    <>
      <Modal abierto={abierto} onCerrar={cerrar} tamano="xl" icono="bi-clipboard-data" titulo="Gestionar evaluaciones"
        pie={<button className="btn btn-secondary" onClick={cerrar}>Cerrar</button>}>
        <div className="mb-4"><label className="campo-label"><i className="bi bi-calendar3 me-2"></i>Trimestre</label>
          <select className="campo-input" value={idTrimestre} onChange={(e) => setIdTrimestre(e.target.value)}>
            <option value="">— Selecciona un trimestre —</option>{trimestres.map((t) => <option key={t.id} value={t.id}>{t.nombre}</option>)}</select></div>
        {cargando && <p className="text-center text-muted">Cargando...</p>}

        {panel && !vista && (
          <div className="row g-3">
            {[["ficha", "bi-journals", "Por Ficha", "Ver aprendices por ficha con estado de evaluación por instructor"],
              ["instructor", "bi-person-badge", "Por Instructor", "Ver fichas a cargo de cada instructor con dashboard y estadísticas"]].map(([v, ic, t, d]) => (
              <div key={v} className="col-md-6"><div className="admin-card" style={{ cursor: "pointer", border: "2px solid #e0e0e0" }} onClick={() => setVista(v)}>
                <div className="admin-card-icono"><i className={`bi ${ic}`}></i></div>
                <div className="admin-card-info"><div className="admin-card-titulo">{t}</div><div className="admin-card-desc">{d}</div></div></div></div>))}
          </div>)}

        {panel && vista === "ficha" && !fichaSel && (<>
          <Atras onClick={reiniciar} texto="Volver" />
          <input className="campo-input mb-3" placeholder="Buscar ficha o programa..." value={textoFicha} onChange={(e) => setTextoFicha(e.target.value)} />
          {fichasPanel.length === 0 && <p className="text-muted">No hay fichas con asignaciones en este trimestre.</p>}
          <div className="row g-2">{fichasPanel.map((f) => (
            <div key={f.idficha} className="col-md-4"><div className="p-3 rounded" style={{ border: "1px solid #e0e0e0", cursor: "pointer" }} onClick={() => setFichaSel(f)}>
              <span className="badge-ficha">Ficha {f.numeroficha}</span><div style={{ fontSize: "0.8rem" }} className="mt-2">{f.programa}</div>
              <small className="text-muted">{f.aprendices.length} aprendices</small></div></div>))}</div></>)}

        {panel && vista === "ficha" && fichaSel && (<>
          <Atras onClick={() => setFichaSel(null)} texto="Volver a fichas" />
          <h6><span className="badge-ficha me-2">Ficha {fichaSel.numeroficha}</span>{fichaSel.programa}</h6>
          <div className="table-responsive"><table className="table feedback-tabla">
            <thead><tr><th>Aprendiz</th><th>Documento</th><th>Estado</th><th>Instructores</th></tr></thead>
            <tbody>{fichaSel.aprendices.map((a) => (
              <tr key={a.idaprendiz}><td>{a.nombre}</td><td>{a.numdoc}</td>
                <td><span className={`badge ${a.estado === "En formación" ? "bg-success" : "bg-secondary"}`}>{a.estado}</span></td>
                <td>{a.instructores.length === 0 && <span className="text-muted">Sin instructores</span>}
                  {a.instructores.map((i) => (
                    <div key={i.idinstructor} className="d-flex align-items-center gap-2 mb-1">
                      <img src={i.foto_url || AVATAR} alt="" className="rounded-circle" style={{ width: 24, height: 24, objectFit: "cover" }} />
                      <span style={{ fontSize: "0.85rem" }}>{i.nombre}</span>
                      {i.evaluado ? <button className="btn btn-sm btn-outline-primary py-0" onClick={() => verEvaluacion(i.idevaluacion)}><i className="bi bi-eye me-1"></i>Ver</button>
                        : <span className="badge bg-warning text-dark">Pendiente</span>}</div>))}</td></tr>))}</tbody></table></div></>)}

        {panel && vista === "instructor" && !instSel && (<>
          <Atras onClick={reiniciar} texto="Volver" />
          {panel.instructores.length === 0 && <p className="text-muted">No hay instructores asignados en este trimestre.</p>}
          <div className="row g-2">{panel.instructores.map((i) => (
            <div key={i.idinstructor} className="col-md-4"><div className="p-3 rounded d-flex align-items-center gap-3" style={{ border: "1px solid #e0e0e0", cursor: "pointer" }} onClick={() => setInstSel(i)}>
              <img src={i.foto_url || AVATAR} alt="" className="rounded-circle" style={{ width: 48, height: 48, objectFit: "cover" }} />
              <div><strong style={{ fontSize: "0.9rem" }}>{i.nombre}</strong><div className="text-muted" style={{ fontSize: "0.8rem" }}>{i.fichas.length} fichas</div></div></div></div>))}</div></>)}

        {panel && vista === "instructor" && instSel && !fichaInstSel && (<>
          <Atras onClick={() => setInstSel(null)} texto="Volver a instructores" />
          <h6>{instSel.nombre}</h6>
          <button className="btn btn-sm btn-success mb-3" disabled={!instSel.fichas.length} onClick={() => abrirDashGeneral(instSel)}><i className="bi bi-graph-up me-1"></i>Rendimiento general</button>
          <div className="row g-2">{instSel.fichas.map((f) => (
            <div key={f.idficha} className="col-md-4"><div className="p-3 rounded" style={{ border: "1px solid #e0e0e0", cursor: "pointer" }} onClick={() => abrirDashFicha(instSel, f)}>
              <span className="badge-ficha">Ficha {f.numeroficha}</span><div style={{ fontSize: "0.8rem" }} className="mt-2">{f.programa}</div></div></div>))}</div></>)}

        {panel && vista === "instructor" && instSel && fichaInstSel && (<>
          <Atras onClick={() => { setFichaInstSel(null); setDash(null); }} texto="Volver a fichas del instructor" />
          <h6>{instSel.nombre} — {fichaInstSel.idficha === "general" ? "Rendimiento general" : `Ficha ${fichaInstSel.numeroficha}`}</h6>
          {dash ? <DashboardRendimiento data={dash} /> : <p className="text-muted">Cargando estadísticas...</p>}</>)}
      </Modal>

      <Modal abierto={!!detalle} onCerrar={() => setDetalle(null)} tamano="lg" icono="bi-eye" titulo="Evaluación del aprendiz"
        pie={<button className="btn btn-secondary" onClick={() => setDetalle(null)}>Cerrar</button>}>
        {detalle && (<>
          <p className="mb-1"><strong>Aprendiz:</strong> {detalle.aprendiz} ({detalle.numdoc})</p>
          <p className="mb-1"><strong>Instructor:</strong> {detalle.instructor}</p>
          <p className="mb-3"><strong>Trimestre:</strong> {detalle.trimestre} · <strong>Ficha:</strong> {detalle.ficha} · <small className="text-muted">{String(detalle.fecha || "").slice(0, 19)}</small></p>
          <div className="criterios-evaluacion">{detalle.criterios.map((c) => (
            <div key={c.id} className="criterio-item"><div className="criterio-label"><i className="bi bi-check-circle me-2"></i>{c.texto}</div><Estrellas valor={c.calificacion} soloLectura /></div>))}</div>
          <p className="mt-3"><strong>Promedio:</strong> {detalle.promedio} (suma {detalle.suma})</p>
          <div className="campo-input" style={{ background: "#f8f9fa", whiteSpace: "pre-wrap", minHeight: 70 }}>{detalle.comentario || "Sin comentario"}</div></>)}
      </Modal>
    </>
  );
}
