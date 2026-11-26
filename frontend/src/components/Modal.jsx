import { useEffect } from "react";

/**
 * Modal con el mismo marcado que Bootstrap (solo usa su CSS, no su JS).
 * props: abierto, onCerrar, titulo, icono, tamano ("lg" | "xl" | ""), clase, children, pie
 */
export default function Modal({
  abierto, onCerrar, titulo, subtitulo, icono, tamano = "", centrado = false,
  claseContenido = "", claseHeader = "feedback-modal-header", children, pie,
}) {
  useEffect(() => {
    if (!abierto) return;
    document.body.classList.add("modal-open");
    const onKey = (e) => e.key === "Escape" && onCerrar?.();
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.classList.remove("modal-open");
      window.removeEventListener("keydown", onKey);
    };
  }, [abierto, onCerrar]);

  if (!abierto) return null;
  return (
    <>
      <div className="modal fade show d-block" tabIndex="-1" role="dialog" onMouseDown={(e) => {
        if (e.target === e.currentTarget) onCerrar?.();
      }}>
        <div className={`modal-dialog modal-dialog-scrollable ${tamano ? `modal-${tamano}` : ""} ${centrado ? "modal-dialog-centered" : ""}`}>
          <div className={`modal-content ${claseContenido}`}>
            <div className={`modal-header ${claseHeader}`}>
              <div>
                <h5 className="modal-title">
                  {icono && <i className={`bi ${icono} me-2`}></i>}
                  {titulo}
                </h5>
                {subtitulo && <p className="modal-subtitulo">{subtitulo}</p>}
              </div>
              <button type="button" className="btn-close btn-close-white" aria-label="Cerrar" onClick={onCerrar}></button>
            </div>
            <div className="modal-body">{children}</div>
            {pie && <div className="modal-footer">{pie}</div>}
          </div>
        </div>
      </div>
      <div className="modal-backdrop fade show"></div>
    </>
  );
}
