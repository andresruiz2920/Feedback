// Escala Likert del aprendiz (1-5)
export const LIKERT_LABELS = {
  1: "Nunca",
  2: "Casi nunca",
  3: "Algunas veces",
  4: "Frecuentemente",
  5: "Siempre",
};

// Color de las estrellas del aprendiz
export function colorLikert(val) {
  if (val <= 2) return "#dc3545";
  if (val === 3) return "#ffc107";
  return "#00843D";
}

// ---- Escala del panel admin (misma lógica que admin.js del original) ----
const LIKERT = { 1: "Nunca", 2: "Casi Nunca", 3: "Algunas Veces", 4: "Frecuentemente", 5: "Siempre" };

// Promedio (1-5) -> porcentaje alineado a la escala: ((promedio - 1) / 4) x 100
export const pctDePromedio = (p) => (p > 0 ? Math.min(100, Math.round(((p - 1) / 4) * 100)) : 0);

export function etiquetaLikert(p) {
  if (p >= 4.5) return LIKERT[5];
  if (p >= 3.5) return LIKERT[4];
  if (p >= 2.5) return LIKERT[3];
  if (p >= 1.5) return LIKERT[2];
  return LIKERT[1];
}

export function colorPromedio(p) {
  if (p >= 4.5) return "#198754";
  if (p >= 3.5) return "#0d6efd";
  if (p >= 2.5) return "#ffc107";
  if (p >= 1.5) return "#fd7e14";
  return "#dc3545";
}
