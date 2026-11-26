import { useEffect, useState } from "react";
import { LIKERT_LABELS, pctDePromedio, etiquetaLikert, colorPromedio } from "../utils/likert.js";

const COLORES_DIST = { 1: "#dc3545", 2: "#fd7e14", 3: "#ffc107", 4: "#90ee90", 5: "#198754" };
const COLOR_TIPO = { positivo: "#198754", neutro: "#ffc107", negativo: "#dc3545" };
const LIKERT_PLANO = { ...LIKERT_LABELS, 2: "Casi Nunca", 3: "Algunas Veces" };

/**
 * Dashboard de rendimiento (medidor, distribución, desglose, comentarios).
 * data: { esGeneral, promedio_general, total_evaluaciones, aprendices,
 *         por_criterio:[{id,texto,promedio,total}], distribucion:{1..5},
 *         comentarios:[{texto, estrellas?, promedio?, tipo, aprendiz?, ficha?}] }
 */
export default function DashboardRendimiento({ data }) {
  const [criterio, setCriterio] = useState(null);
  useEffect(() => setCriterio(null), [data]);
  if (!data) return null;

  const criterios = data.por_criterio || [];
  let promedio = data.promedio_general || 0;
  let total = data.total_evaluaciones || 0;
  let tituloGauge = data.esGeneral ? "Rendimiento general" : "Rendimiento en la ficha";
  if (criterio !== null) {
    const c = criterios.find((x) => x.id === criterio);
    promedio = c ? c.promedio : 0;
    total = c ? c.total : 0;
    tituloGauge = c ? c.texto : "Criterio";
  }
  const pct = pctDePromedio(promedio);
  const dist = data.distribucion || { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 };
  const totalDist = Object.values(dist).reduce((a, b) => a + b, 0) || 1;
  const comentarios = data.comentarios || [];

  const caja = (valor, etiqueta, fondo = "#f8f9fa", borde = "#e0e0e0", color = "#333") => (
    <div className="col-md-3">
      <div className="text-center p-3 rounded h-100" style={{ background: fondo, border: `1px solid ${borde}` }}>
        <div style={{ fontSize: 28, fontWeight: 700, color }}>{valor}</div>
        <div style={{ fontSize: 12, color: "#666" }}>{etiqueta}</div>
      </div>
    </div>
  );

  return (
    <div>
      <div className="row g-3 mb-4">
        {caja(`${pct}%`, "Promedio general (%)", "#f0fae8", "#c8e6c9", "#2e7d32")}
        {caja(total, "Evaluaciones")}
        {caja(etiquetaLikert(promedio), "Rendimiento (escala Likert)", "#f8f9fa", "#e0e0e0", colorPromedio(promedio))}
        {caja(data.aprendices ?? 0, "Aprendices")}
      </div>

      <div className="mb-4">
        <label className="campo-label mb-2"><i className="bi bi-funnel me-2"></i>Filtrar por criterio de evaluación</label>
        <div className="filtros-criterio">
          {criterios.length === 0 ? (
            <span className="text-muted" style={{ fontSize: "0.85rem" }}>Sin criterios disponibles.</span>
          ) : (
            <>
              <button className={`btn-criterio${criterio === null ? " activo" : ""}`} onClick={() => setCriterio(null)}>
                <i className="bi bi-grid me-1"></i>Todos los criterios
              </button>
              {criterios.map((c) => (
                <button key={c.id} className={`btn-criterio${criterio === c.id ? " activo" : ""}`} onClick={() => setCriterio(c.id)}>
                  <i className="bi bi-check-circle me-1"></i>
                  {c.texto.length > 30 ? c.texto.substring(0, 30) + "..." : c.texto}
                </button>
              ))}
            </>
          )}
        </div>
      </div>

      <div className="row g-4 mb-4">
        <div className="col-md-5">
          <div className="col-grafica h-100">
            <div className="grafica-titulo mb-3"><i className="bi bi-speedometer2 me-2"></i>{tituloGauge}</div>
            <div className="gauge-wrapper">
              <svg viewBox="0 0 200 120" className="gauge-svg">
                <path d="M 30 100 A 70 70 0 0 1 170 100" fill="none" stroke="#e9ecef" strokeWidth="18" strokeLinecap="round" />
                <path d="M 30 100 A 70 70 0 0 1 170 100" fill="none" stroke={colorPromedio(promedio)} strokeWidth="18"
                  strokeLinecap="round" strokeDasharray={`${Math.round((pct / 100) * 220)} 220`}
                  style={{ transition: "stroke-dasharray 0.6s ease-out" }} />
                <text x="100" y="95" textAnchor="middle" style={{ fontSize: 28, fontWeight: 500, fill: "#343a40" }}>{pct}%</text>
              </svg>
            </div>
            <div className="grafica-stats mt-3">
              <div className="stat-fila"><span className="stat-etiqueta">Promedio criterio (%)</span><span className="stat-valor">{pct}%</span></div>
              <div className="stat-fila"><span className="stat-etiqueta">Total respuestas</span><span className="stat-valor">{total}</span></div>
            </div>
          </div>
        </div>
        <div className="col-md-7">
          <div className="col-grafica h-100">
            <div className="grafica-titulo mb-3">
              <i className="bi bi-bar-chart me-2"></i>Distribución de calificaciones
              <small className="text-muted ms-1" style={{ fontWeight: 400 }}>(escala Likert)</small>
            </div>
            {[1, 2, 3, 4, 5].map((i) => {
              const cant = dist[i] || 0;
              const p = Math.round((cant / totalDist) * 100);
              return (
                <div key={i} style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
                  <span style={{ minWidth: 150, fontSize: "0.85rem", color: "#555", fontWeight: 600 }}>{i} · {LIKERT_PLANO[i]}</span>
                  <div style={{ flex: 1, background: "#f0f0f0", borderRadius: 8, height: 22, overflow: "hidden" }}>
                    <div style={{ width: `${p}%`, background: COLORES_DIST[i], height: "100%", borderRadius: 8, transition: "width 0.5s" }} />
                  </div>
                  <span style={{ minWidth: 70, textAlign: "right", fontSize: "0.85rem", fontWeight: 600, color: "#333" }}>
                    {cant} <small style={{ color: "#888" }}>({p}%)</small>
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      <div className="mt-4">
        <h6 className="mb-3" style={{ fontWeight: 600, color: "#1e293b" }}><i className="bi bi-table me-2"></i>Desglose por criterio</h6>
        <div className="table-responsive">
          <table className="table feedback-tabla">
            <thead><tr><th>Criterio</th><th>Promedio (%)</th><th style={{ width: "40%" }}>Barra</th><th>Respuestas</th></tr></thead>
            <tbody>
              {criterios.length === 0 && <tr><td colSpan="4" className="text-center text-muted">Sin datos por criterio.</td></tr>}
              {criterios.map((c) => {
                const p = pctDePromedio(c.promedio);
                const col = colorPromedio(c.promedio);
                return (
                  <tr key={c.id} style={criterio === c.id ? { background: "#f0fae8" } : undefined}>
                    <td>{c.texto}</td>
                    <td><strong>{p}%</strong><br /><small style={{ color: col, fontWeight: 600 }}>{etiquetaLikert(c.promedio)}</small></td>
                    <td>
                      <div style={{ background: "#f0f0f0", borderRadius: 6, height: 14, overflow: "hidden" }}>
                        <div style={{ width: `${p}%`, background: col, height: "100%", transition: "width 0.3s" }} />
                      </div>
                    </td>
                    <td>{c.total}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      <div className="mt-4">
        <h6 className="mb-3" style={{ fontWeight: 600, color: "#1e293b" }}>
          <i className="bi bi-chat-square-text me-2"></i>Comentarios de aprendices
          {!data.mostrarAprendiz && <small className="text-muted ms-2" style={{ fontWeight: 400 }}>(anónimos)</small>}
        </h6>
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          {comentarios.length === 0 && (
            <div className="text-center text-muted p-3"><i className="bi bi-chat-square" style={{ fontSize: 24 }}></i>
              <p className="mt-2 mb-0" style={{ fontSize: "0.9rem" }}>Aún no hay comentarios registrados.</p></div>
          )}
          {comentarios.map((c, idx) => {
            const est = Math.max(0, Math.min(5, parseInt(c.estrellas ?? Math.round(c.promedio), 10) || 0));
            return (
              <div key={idx} style={{ borderLeft: `4px solid ${COLOR_TIPO[c.tipo] || "#6c757d"}`, background: "#f8f9fa", borderRadius: 8, padding: "12px 14px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 6 }}>
                  <div>
                    {[1, 2, 3, 4, 5].map((i) => (
                      <i key={i} className={`bi ${i <= est ? "bi-star-fill" : "bi-star"}`} style={{ color: i <= est ? "#f59e0b" : "#d1d5db", fontSize: "0.85rem" }}></i>
                    ))}
                    {c.aprendiz && <strong className="ms-2" style={{ fontSize: "0.85rem" }}>{c.aprendiz}</strong>}
                  </div>
                  {c.ficha && <span className="badge" style={{ background: "#eef", color: "#334", fontWeight: 500 }}>Ficha {c.ficha}</span>}
                </div>
                <div style={{ fontSize: "0.9rem", color: "#333", whiteSpace: "pre-wrap" }}>{c.texto}</div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
