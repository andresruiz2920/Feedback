import { createContext, useCallback, useContext, useState } from "react";

const ToastContext = createContext(() => {});

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const showToast = useCallback((mensaje, tipo = "success") => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t, { id, mensaje, tipo, visible: false }]);
    requestAnimationFrame(() =>
      requestAnimationFrame(() =>
        setToasts((t) => t.map((x) => (x.id === id ? { ...x, visible: true } : x)))
      )
    );
    setTimeout(() => setToasts((t) => t.map((x) => (x.id === id ? { ...x, visible: false } : x))), 3000);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 3400);
  }, []);

  return (
    <ToastContext.Provider value={showToast}>
      {children}
      <div className="toast-container">
        {toasts.map((t) => (
          <div key={t.id} className={`toast-feedback ${t.tipo}${t.visible ? " show" : ""}`}>
            <div className="toast-icon">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="4">
                <path d={t.tipo === "success" ? "M5 13l4 4L19 7" : "M6 6l12 12M6 18L18 6"} />
              </svg>
            </div>
            <span>{t.mensaje}</span>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export const useToast = () => useContext(ToastContext);
