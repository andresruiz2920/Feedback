import { useEffect, useRef, useState } from "react";
import Layout from "../components/Layout.jsx";
import Modal from "../components/Modal.jsx";
import DashboardRendimiento from "../components/DashboardRendimiento.jsx";
import { api } from "../api/client.js";
import { pctDePromedio, etiquetaLikert, colorPromedio } from "../utils/likert.js";

const AVATAR = "/static/img/instructores/default-avatar.png";
const claseBadge = (p) => (p >= 4.5 ? "bg-success" : p >= 3.5 ? "bg-primary" : p >= 2.5 ? "bg-warning text-dark" : p >= 1.5 ? "bg-orange" : "bg-danger");

function datosPorFicha(num, info) {
  return {
    esGeneral: false, programa: info.programa, promedio_general: info.promedio, total_evaluaciones: info.total,
    aprendices: info.aprendices, por_criterio: info.por_criterio || [],
    distribucion: info.distribucion || { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 },
    comentarios: (info.comentarios || []).map((c) => ({ ...c, promedio: c.estrellas })),
  };
}

function datosGenerales(fichas) {
  let suma = 0, total = 0, aprendices = 0;
  const dist = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 };
  const crit = {};
  const comentarios = [];
  Object.entries(fichas).forEach(([num, info]) => {
    total += info.total; suma += info.promedio * info.total; aprendices += info.aprendices || 0;
    Object.keys(info.distribucion || {}).forEach((k) => { dist[k] = (dist[k] || 0) + info.distribucion[k]; });
    (info.por_criterio || []).forEach((c) => {
      crit[c.id] = crit[c.id] || { id: c.id, texto: c.texto, suma: 0, total: 0 };
      crit[c.id].suma += c.promedio * c.total; crit[c.id].total += c.total;
    });
    (info.comentarios || []).forEach((c) => comentarios.push({ ...c, promedio: c.estrellas, ficha: num }));
  });
  return {
    esGeneral: true, promedio_general: total > 0 ? parseFloat((suma / total).toFixed(1)) : 0,
    total_evaluaciones: total, aprendices,
    por_criterio: Object.values(crit).map((c) => ({ id: c.id, texto: c.texto, promedio: c.total ? parseFloat((c.suma / c.total).toFixed(1)) : 0, total: c.total })),
    distribucion: dist, comentarios,
  };
}

export default function Instructor() {
  const [d, setD] = useState(null);
  const [error, setError] = useState("");
  const [ficha, setFicha] = useState("");
  const [modal, setModal] = useState(null); // 'eval' | 'fichas' | 'aprendices' | 'foto'
  const [fichaAprendices, setFichaAprendices] = useState(null);
  const [foto, setFoto] = useState("");
  // foto
  const [archivo, setArchivo] = useState(null);
  const [preview, setPreview] = useState("");
  const [msgFoto, setMsgFoto] = useState(null);
  const [guardando, setGuardando] = useState(false);
  const inputRef = useRef();

  useEffect(() => {
    api.get("/api/instructor/dashboard").then((x) => { setD(x); setFoto(x.foto_url || ""); }).catch((e) => setError(e.message));
  }, []);

  if (error) return <Layout><div className="container py-4"><div className="alert alert-danger">{error}</div></div></Layout>;
  if (!d) return <Layout><div className="container py-5 text-center">Cargando...</div></Layout>;

  const fichas = d.fichas_data || {};
  const dash = ficha ? (ficha === "general" ? datosGenerales(fichas) : datosPorFicha(ficha, fichas[ficha])) : null;

  // resumen de "Mis evaluaciones"
  let totalOp = 0, suma = 0;
  const distCom = { positivo: 0, neutro: 0, negativo: 0 };
  Object.values(fichas).forEach((i) => {
    totalOp += i.total; suma += i.promedio * i.total;
    (i.comentarios || []).forEach((c) => { if (distCom[c.tipo] !== undefined) distCom[c.tipo]++; });
  });
  const promGlobal = totalOp ? parseFloat((suma / totalOp).toFixed(1)) : 0;
  const totDist = distCom.positivo + distCom.neutro + distCom.negativo;
  const pc = (n) => (totDist ? Math.round((n / totDist) * 100) : 0);

  const abrirFoto = () => { setArchivo(null); setPreview(foto || AVATAR); setMsgFoto(null); setModal("foto"); };
  const elegirArchivo = (e) => {
    const f = e.target.files?.[0];
    if (!f) return;
    if (!f.type.startsWith("image/")) { setMsgFoto({ tipo: "danger", texto: "El archivo seleccionado no es una imagen." }); setArchivo(null); return; }
    setArchivo(f); setMsgFoto(null);
    const r = new FileReader(); r.onload = (ev) => setPreview(ev.target.result); r.readAsDataURL(f);
  };
  const guardarFoto = async () => {
    if (!archivo) return;
    setGuardando(true);
    try {
      const fd = new FormData(); fd.append("foto", archivo);
      const r = await api.subir("/api/actualizar-foto-perfil", fd);
      setFoto(r.foto_url); setPreview(r.foto_url);
      setMsgFoto({ tipo: "success", texto: r.message });
      setTimeout(() => setModal(null), 1200);
    } catch (e) { setMsgFoto({ tipo: "danger", texto: e.message }); }
    finally { setGuardando(false); }
  };
  const quitarFoto = async () => {
    if (!window.confirm("¿Seguro que deseas quitar tu foto de perfil? Se mostrará el avatar por defecto.")) return;
    try {
      const r = await api.post("/api/eliminar-foto-perfil");
      setFoto(""); setPreview(AVATAR); setArchivo(null);
      setMsgFoto({ tipo: "success", texto: r.message });
      setTimeout(() => setModal(null), 1200);
    } catch (e) { setMsgFoto({ tipo: "danger", texto: e.message }); }
  };

  const Resumen = ({ valor, etiqueta, color = "#333" }) => (
    <div className="col-md-4"><div className="text-center p-3 rounded" style={{ background: "#f8f9fa" }}>
      <div style={{ fontSize: 32, fontWeight: 700, color }}>{valor}</div><div style={{ fontSize: 12, color: "#666" }}>{etiqueta}</div></div></div>
  );

  return (
    <Layout>
      <div className="container py-4">
        <div className="saludo-bar mb-4">
          <div className="d-flex align-items-center gap-3">
            <div className="position-relative" style={{ cursor: "pointer" }} onClick={abrirFoto}>
              <img src={foto || AVATAR} alt="Foto de perfil" className="rounded-circle" style={{ width: 64, height: 64, objectFit: "cover", border: "3px solid #fff" }} />
              <div className="position-absolute bottom-0 end-0 rounded-circle d-flex align-items-center justify-content-center" style={{ width: 22, height: 22, background: "#f5a623", border: "2px solid white" }}>
                <i className="bi bi-camera-fill" style={{ fontSize: 10, color: "white" }}></i></div>
            </div>
            <div>
              <h4 className="saludo-texto mb-1"><i className="bi bi-hand-wave me-2"></i>¡Hola, <span className="nombre-verde">{d.nombre}</span>!</h4>
              <p className="ficha-texto mb-1"><i className="bi bi-person-vcard me-2"></i><strong>Documento:</strong> {d.identificacion}</p>
              <p className="ficha-texto mb-0"><i className="bi bi-calendar3 me-2"></i><strong>Trimestre:</strong>
                <span className="badge-trimestre ms-1"><i className="bi bi-calendar3 me-1"></i>{d.trimestre}</span></p>
              <small style={{ color: "rgba(255,255,255,0.7)" }}><i className="bi bi-info-circle me-1"></i>Haz clic en tu foto para cambiarla</small>
            </div>
          </div>
        </div>

        {!d.tiene_trimestre_activo && (
          <div className="alert alert-info d-flex align-items-center mb-4" style={{ background: "#e0f2fe", border: "none", color: "#0c4a6e", borderRadius: 12 }}>
            <i className="bi bi-info-circle-fill me-3 fs-4"></i>
            <div><strong>No hay un trimestre activo</strong>
              <p className="mb-0" style={{ fontSize: "0.9rem" }}>Las evaluaciones solo se muestran durante el trimestre activo. Contacta al administrador.</p></div>
          </div>
        )}

        <div className="row g-3 mb-4">
          <div className="col-md-6"><div className="instructor-card p-4 h-100">
            <h5 className="mb-3"><i className="bi bi-bar-chart-line me-2 text-success"></i>Mis evaluaciones</h5>
            <p className="text-muted">Resumen de evaluaciones del trimestre actual: <strong>{d.trimestre}</strong></p>
            <button className="btn-ingresar w-auto px-4" onClick={() => setModal("eval")}><i className="bi bi-eye me-2"></i>Ver resultados</button></div></div>
          <div className="col-md-6"><div className="instructor-card p-4 h-100">
            <h5 className="mb-3"><i className="bi bi-people me-2 text-success"></i>Fichas a cargo</h5>
            <p className="text-muted">Gestiona las fichas de formación asignadas en el trimestre actual.</p>
            <button className="btn-ingresar w-auto px-4" onClick={() => setModal("fichas")}><i className="bi bi-folder me-2"></i>Ver fichas</button></div></div>
        </div>

        <div className="mb-4">
          <label className="campo-label mb-2"><i className="bi bi-journals me-2"></i>Selecciona una ficha</label>
          <select className="campo-input" value={ficha} onChange={(e) => setFicha(e.target.value)}>
            <option value="" disabled>— Selecciona una ficha —</option>
            {Object.keys(fichas).map((n) => <option key={n} value={n}>Ficha {n}</option>)}
            <option value="general">📊 Reporte general (todas las fichas)</option>
          </select>
        </div>

        {dash && (
          <div>
            <div className="d-flex align-items-center mb-3 flex-wrap gap-2">
              <h5 className="mb-0" style={{ fontWeight: 700, color: "#1e293b" }}><i className="bi bi-bar-chart-line me-2 text-success"></i>
                {ficha === "general" ? "Reporte general — todas las fichas" : `Rendimiento — Ficha ${ficha}`}</h5>
              <span className="badge-ficha ms-1">{ficha === "general" ? "General" : `Ficha ${ficha}`}</span>
              <span className="text-muted" style={{ fontSize: "0.85rem" }}>{ficha === "general" ? `Consolidado del trimestre ${d.trimestre}` : dash.programa}</span>
            </div>
            <DashboardRendimiento data={dash} />
          </div>
        )}
      </div>

      <Modal abierto={modal === "foto"} onCerrar={() => setModal(null)} centrado icono="bi-camera" titulo="Foto de perfil"
        pie={<><button className="btn btn-secondary" onClick={() => setModal(null)}>Cancelar</button>
          <button className="btn btn-success" disabled={!archivo || guardando} onClick={guardarFoto}>
            {guardando ? <><span className="spinner-border spinner-border-sm me-2"></span>Guardando...</> : <><i className="bi bi-check-lg me-2"></i>Guardar foto</>}</button></>}>
        <div className="text-center">
          <div className="mb-4"><img src={preview || AVATAR} alt="Vista previa" className="rounded-circle" style={{ width: 120, height: 120, objectFit: "cover", border: "4px solid #00843D" }} /></div>
          <input ref={inputRef} type="file" accept="image/*" style={{ display: "none" }} onChange={elegirArchivo} />
          <div className="d-flex flex-column gap-2 align-items-center">
            <button className="btn btn-success" onClick={() => inputRef.current.click()}><i className="bi bi-upload me-2"></i>Seleccionar foto</button>
            <button className="btn btn-outline-danger" onClick={quitarFoto}><i className="bi bi-trash me-2"></i>Quitar foto</button>
            <small style={{ color: "#6c757d" }}><i className="bi bi-info-circle me-1"></i>Sube tu foto de perfil para fácil reconocimiento del aprendiz</small>
          </div>
          {msgFoto && <div className={`alert alert-${msgFoto.tipo} mt-3`}>{msgFoto.texto}</div>}
        </div>
      </Modal>

      <Modal abierto={modal === "eval"} onCerrar={() => setModal(null)} tamano="lg" icono="bi-bar-chart-line" titulo={`Mis evaluaciones — ${d.trimestre}`}
        pie={<button className="btn btn-secondary" onClick={() => setModal(null)}>Cerrar</button>}>
        <div className="row g-3 mb-4">
          <Resumen valor={`${pctDePromedio(promGlobal)}%`} etiqueta="Promedio global (%)" />
          <Resumen valor={totalOp} etiqueta="Total opiniones" />
          <Resumen valor={etiquetaLikert(promGlobal)} etiqueta="Rendimiento (escala Likert)" color={colorPromedio(promGlobal)} />
        </div>
        <h6 className="mb-3" style={{ fontWeight: 600, color: "#1e293b" }}><i className="bi bi-table me-2"></i>Desglose por ficha — Trimestre {d.trimestre}</h6>
        <div className="table-responsive"><table className="table feedback-tabla">
          <thead><tr><th>Ficha</th><th>Aprendices</th><th>Promedio (%)</th><th>Opiniones</th><th>Estado (Likert)</th></tr></thead>
          <tbody>{Object.entries(fichas).map(([n, i]) => (
            <tr key={n}><td><span className="badge-ficha">{n}</span></td><td>{i.aprendices || 0}</td><td><strong>{pctDePromedio(i.promedio)}%</strong></td>
              <td>{i.total}</td><td><span className={`badge ${claseBadge(i.promedio)}`}>{etiquetaLikert(i.promedio)}</span></td></tr>))}</tbody>
        </table></div>
        <h6 className="mb-3 mt-4" style={{ fontWeight: 600, color: "#1e293b" }}><i className="bi bi-pie-chart me-2"></i>Distribución de comentarios</h6>
        <div className="row g-2">
          {[["positivo", "#d4edda", "#c3e6cb", "#155724", "Positivos"], ["neutro", "#fff3cd", "#ffeaa7", "#856404", "Neutros"], ["negativo", "#f8d7da", "#f5c6cb", "#721c24", "Negativos"]].map(([k, bg, bd, col, tx]) => (
            <div key={k} className="col-md-4"><div className="p-3 rounded text-center" style={{ background: bg, border: `1px solid ${bd}` }}>
              <div style={{ fontSize: 24, fontWeight: 700, color: col }}>{distCom[k]}</div>
              <div style={{ fontSize: 12, color: col }}>{tx} ({pc(distCom[k])}%)</div></div></div>))}
        </div>
      </Modal>

      <Modal abierto={modal === "fichas"} onCerrar={() => setModal(null)} tamano="lg" icono="bi-people" titulo={`Fichas a cargo — ${d.trimestre}`}
        pie={<button className="btn btn-secondary" onClick={() => setModal(null)}>Cerrar</button>}>
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {Object.keys(fichas).length === 0 && <p className="text-muted text-center">No tienes fichas asignadas en el trimestre activo.</p>}
          {Object.entries(fichas).map(([n, i]) => (
            <div key={n} className="p-3 rounded" style={{ border: "1px solid #e0e0e0", background: "#fff" }}>
              <div className="d-flex justify-content-between align-items-start mb-2">
                <div style={{ fontSize: 14, fontWeight: 600, color: "#1e293b" }}><i className="bi bi-journal-bookmark me-2 text-success"></i>Ficha {n}
                  {i.programa && <div style={{ fontSize: 12, fontWeight: 400, color: "#666" }}>{i.programa}</div>}</div>
                <span className="badge-ficha">Ficha {n}</span></div>
              <div className="d-flex gap-3 flex-wrap" style={{ fontSize: 12, color: "#666" }}>
                <span><i className="bi bi-percent me-1 text-success"></i>Promedio: <strong>{pctDePromedio(i.promedio)}%</strong></span>
                <span><i className="bi bi-chat me-1"></i>{i.total} opiniones</span>
                <span><i className="bi bi-people me-1"></i>{i.aprendices || 0} aprendices</span>
                <span><i className="bi bi-graph-up me-1" style={{ color: colorPromedio(i.promedio) }}></i>Estadística: <strong style={{ color: colorPromedio(i.promedio) }}>{etiquetaLikert(i.promedio)}</strong></span>
              </div>
              <div className="mt-2"><button className="btn btn-sm btn-outline-success" onClick={() => { setFichaAprendices(n); setModal("aprendices"); }}><i className="bi bi-people-fill me-1"></i>Ver aprendices</button></div>
            </div>))}
        </div>
      </Modal>

      <Modal abierto={modal === "aprendices"} onCerrar={() => setModal("fichas")} icono="bi-people-fill" titulo="Aprendices de la ficha"
        pie={<button className="btn btn-secondary" onClick={() => setModal("fichas")}>Cerrar</button>}>
        {fichaAprendices && (<>
          <div className="mb-3"><span className="badge-ficha me-2">Ficha {fichaAprendices}</span></div>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {(fichas[fichaAprendices]?.aprendices_lista || []).length === 0 && <div className="text-center p-4" style={{ color: "#6c757d" }}><i className="bi bi-inbox" style={{ fontSize: 32 }}></i><p className="mt-2">No hay aprendices registrados en esta ficha.</p></div>}
            {(fichas[fichaAprendices]?.aprendices_lista || []).map((nombre, idx) => (
              <div key={idx} className="d-flex align-items-center p-3 rounded" style={{ background: "#f8f9fa", border: "1px solid #e0e0e0" }}>
                <div className="me-3" style={{ width: 32, height: 32, borderRadius: "50%", background: "#00843D", color: "white", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 14, fontWeight: 600 }}>{idx + 1}</div>
                <div style={{ fontSize: 14, color: "#1e293b" }}>{nombre}</div></div>))}
          </div></>)}
      </Modal>
    </Layout>
  );
}
