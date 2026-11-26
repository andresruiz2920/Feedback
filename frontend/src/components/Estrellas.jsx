import { useState } from "react";
import { LIKERT_LABELS, colorLikert } from "../utils/likert.js";

/** Grupo de 5 estrellas (editable o solo lectura) con etiqueta Likert. */
export default function Estrellas({ valor, onCambiar, soloLectura = false, resaltarError = false }) {
  const [hover, setHover] = useState(0);
  const mostrado = hover || valor || 0;
  const color = colorLikert(mostrado);
  return (
    <div className="d-flex align-items-center gap-2" style={resaltarError ? { outline: "2px solid #dc3545", borderRadius: 8 } : undefined}>
      <div className="estrella-grupo" onMouseLeave={() => setHover(0)}>
        {[1, 2, 3, 4, 5].map((v) => (
          <i key={v}
            className={`estrella${mostrado > 0 && v <= mostrado ? " activa" : ""}`}
            style={{ color: mostrado > 0 && v <= mostrado ? color : "#d1d5db", cursor: soloLectura ? "default" : "pointer" }}
            onMouseEnter={() => !soloLectura && setHover(v)}
            onClick={() => !soloLectura && onCambiar?.(v)} />
        ))}
      </div>
      <span style={{ fontWeight: 600, color: mostrado ? color : "#666", fontSize: "0.85rem", width: "8.5rem", flexShrink: 0 }}>
        {mostrado ? `${mostrado} — ${LIKERT_LABELS[mostrado]}` : "Sin calificar"}
      </span>
    </div>
  );
}
