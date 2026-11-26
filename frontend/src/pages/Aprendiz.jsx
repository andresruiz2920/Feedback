import { useCallback, useEffect, useState } from "react";
import "../styles/aprendiz.css";
import Layout from "../components/Layout.jsx";
import Modal from "../components/Modal.jsx";
import Estrellas from "../components/Estrellas.jsx";
import { api } from "../api/client.js";
import { useToast } from "../context/ToastContext.jsx";

function FotoInstructor({ imagen, nombre, gris }) {
  return (
    <div className="instructor-foto">
      {imagen ? <img src={imagen} alt="" /> : <div className="sin-foto" style={gris ? { background: "#9ca3af" } : undefined}>{nombre?.[0]}</div>}
    </div>
  );
}

export default function Aprendiz() {
  const showToast = useToast();
  const [d, setD] = useState(null);
  const [error, setError] = useState("");
  const [anterioresAbierto, setAnterioresAbierto] = useState(false);

  // modal evaluar
  const [evaluando, setEvaluando] = useState(null); // instructor
  const [ratings, setRatings] = useState({});
  const [comentario, setComentario] = useState("");
  const [intento, setIntento] = useState(false);
  const [enviando, setEnviando] = useState(false);

  const cargar = useCallback(() => {
    api.get("/api/aprendiz/dashboard").then(setD).catch((e) => setError(e.message));
  }, []);
  useEffect(cargar, [cargar]);

  if (error) return <Layout><div className="container py-4"><div className="alert alert-danger">{error}</div></div></Layout>;
  if (!d) return <Layout><div className="container py-5 text-center">Cargando...</div></Layout>;

  const abrirEvaluar = (inst) => { setEvaluando(inst); setRatings({}); setComentario(""); setIntento(false); };

  const enviar = async () => {
    setIntento(true);
    const faltan = d.criterios_formulario.some((c) => !ratings[c.idcriterio]);
    if (faltan) return showToast("Debes calificar todos los criterios.", "error");
    if (!comentario.trim()) return showToast("El comentario es obligatorio.", "error");
    setEnviando(true);
    try {
      const instructorEvaluado = evaluando.id;
      const r = await api.post("/api/evaluar-instructor", { instructor_id: instructorEvaluado, ratings, comentario: comentario.trim() });
      showToast(r.message || "Evaluación guardada correctamente.", "success");
      setEvaluando(null);
      setD((actual) => actual && ({
        ...actual,
        instructores: actual.instructores.filter((inst) => inst.id !== instructorEvaluado),
      }));
    } catch (e) { showToast(e.message, "error"); }
    finally { setEnviando(false); }
  };

  const lista = d.instructores.filter((i) => !i.evaluado);
  const f = d.formulario;

  return (
    <Layout>
      <div className="container py-4">
        <div className="saludo-bar mb-4">
          <div>
            <h4 className="saludo-texto"><i className="bi bi-hand-wave me-2"></i>¡Hola, <span className="nombre-verde">{d.nombre}</span>!</h4>
            <p className="ficha-texto mb-1"><i className="bi bi-card-list me-2"></i><strong>Ficha:</strong> {d.ficha} — {d.programa}</p>
            <p className="ficha-texto mb-0">
              <i className="bi bi-person-vcard me-2"></i><strong>Documento:</strong> {d.identificacion}
              <span className="badge-trimestre ms-3"><i className="bi bi-calendar3 me-1"></i>Trimestre {d.trimestre}</span>
            </p>
          </div>
        </div>

        {d.estado_aprendiz === "Deserción" && (
          <div className="alert alert-secondary d-flex align-items-center mb-4" style={{ borderRadius: 12 }}>
            <i className="bi bi-pause-circle-fill me-3 fs-4 text-muted"></i>
            <div><strong>Tu cuenta está en estado de deserción</strong>
              <p className="mb-0" style={{ fontSize: "0.9rem" }}>No puedes realizar evaluaciones de instructores. Contacta al administrador para más información.</p></div>
          </div>
        )}

        {!d.puede_evaluar && (
          <div className="alert alert-info d-flex align-items-center mb-4" style={{ background: "#e0f2fe", border: "none", color: "#0c4a6e", borderRadius: 12 }}>
            <i className="bi bi-info-circle-fill me-3 fs-4"></i>
            <div><strong>No hay evaluaciones disponibles</strong>
              <p className="mb-0" style={{ fontSize: "0.9rem" }}>
                {f ? <>El período de evaluación es del <strong>{f.fecha_inicio}</strong> al <strong>{f.fecha_fin}</strong>.</>
                  : "El administrador aún no ha creado un formulario de evaluación activo."}
              </p></div>
          </div>
        )}

        <div className="mb-3" style={{ fontSize: "0.9rem", color: "#303031" }}>
          {lista.length} {lista.length === 1 ? "instructor por evaluar" : "instructores por evaluar"}
        </div>

        <div className="instructores-grid mb-5">
          {lista.map((inst) => (
            <div key={inst.id} className="instructor-card">
              <FotoInstructor imagen={inst.imagen} nombre={inst.nombre} />
              <div className="instructor-info">
                <div className="instructor-ficha"><i className="bi bi-bookmark-fill me-1"></i>Ficha: {inst.ficha}</div>
                <div className="instructor-nombre">{inst.nombre}</div>
                <span className="badge-estado badge-pendiente"><i className="bi bi-circle me-1"></i>Por evaluar</span>
                <button className="btn-evaluar-instructor" onClick={() => abrirEvaluar(inst)}><i className="bi bi-star-half me-2"></i>Evaluar</button>
              </div>
            </div>
          ))}
        </div>
        {lista.length === 0 && (
          <div className="text-center py-5"><i className="bi bi-inbox fs-1 text-muted"></i>
            <p className="mt-3 text-muted">No tienes instructores pendientes por evaluar.</p></div>
        )}

        <div className="accordion">
          <div className="accordion-item feedback-acordeon">
            <h2 className="accordion-header">
              <button className={`accordion-button feedback-acordeon-btn${anterioresAbierto ? "" : " collapsed"}`} type="button" onClick={() => setAnterioresAbierto((v) => !v)}>
                <i className="bi bi-clock-history me-2"></i>Instructores de trimestres anteriores (solo consulta)
              </button>
            </h2>
            <div className={`accordion-collapse collapse${anterioresAbierto ? " show" : ""}`}>
              <div className="accordion-body">
                {d.instructores_anteriores.length ? (
                  <div className="instructores-grid">
                    {d.instructores_anteriores.map((inst, i) => (
                      <div key={i} className="instructor-card anterior">
                        <FotoInstructor imagen={inst.imagen} nombre={inst.nombre} gris />
                        <div className="instructor-info">
                          <div className="instructor-ficha"><i className="bi bi-bookmark me-1"></i>Ficha: {inst.ficha}</div>
                          <div className="instructor-nombre text-muted">{inst.nombre}</div>
                          <span className="badge-anterior">{inst.trimestre}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-4"><i className="bi bi-inbox fs-1 text-muted"></i>
                    <p className="mt-3 text-muted">No hay instructores registrados de trimestres anteriores.</p></div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      <Modal abierto={!!evaluando} onCerrar={() => setEvaluando(null)} tamano="lg" icono="bi-star-fill" titulo="Evaluar Instructor"
        pie={<>
          <button className="btn btn-secondary" onClick={() => setEvaluando(null)}>Cancelar</button>
          <button className="btn-ingresar w-auto px-4" disabled={enviando} onClick={enviar}>
            {enviando ? <><span className="spinner-border spinner-border-sm me-2"></span>Enviando...</> : <><i className="bi bi-send-fill me-2"></i>Enviar evaluación</>}
          </button></>}>
        <div className="eval-instructor-info mb-4"><i className="bi bi-person-badge-fill eval-icon"></i>
          <div><div className="eval-nombre">{evaluando?.nombre}</div></div></div>
        <div className="criterios-evaluacion">
          {d.criterios_formulario.map((c) => (
            <div key={c.idcriterio} className="criterio-item">
              <div className="criterio-label"><i className="bi bi-check-circle me-2"></i>{c.textocriterio}</div>
              <Estrellas valor={ratings[c.idcriterio] || 0} resaltarError={intento && !ratings[c.idcriterio]}
                onCambiar={(v) => setRatings((r) => ({ ...r, [c.idcriterio]: v }))} />
            </div>
          ))}
        </div>
        <div className="campo-grupo mt-4">
          <label className="campo-label"><i className="bi bi-pencil-square me-2"></i>Comentario (obligatorio)</label>
          <textarea className="campo-input" rows="4" value={comentario} onChange={(e) => setComentario(e.target.value)}
            style={intento && !comentario.trim() ? { border: "2px solid #dc3545" } : undefined}
            placeholder="Escribe aquí tu opinión sobre el instructor (obligatorio)..." />
        </div>
      </Modal>

    </Layout>
  );
}
