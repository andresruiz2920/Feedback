import { useState } from "react";
import { useNavigate } from "react-router-dom";
import Modal from "./Modal.jsx";
import PasswordInput from "./PasswordInput.jsx";
import { api } from "../api/client.js";
import { useAuth } from "../context/AuthContext.jsx";

export default function ChangePasswordModal({ abierto, onCerrar }) {
  const [actual, setActual] = useState("");
  const [nueva, setNueva] = useState("");
  const [confirmar, setConfirmar] = useState("");
  const [mensaje, setMensaje] = useState(null); // {tipo, texto}
  const [enviando, setEnviando] = useState(false);
  const { refrescar } = useAuth();
  const navigate = useNavigate();

  const cerrar = () => {
    setActual(""); setNueva(""); setConfirmar(""); setMensaje(null);
    onCerrar();
  };

  const enviar = async () => {
    setMensaje(null);
    if (!actual || !nueva || !confirmar) return setMensaje({ tipo: "danger", texto: "Todos los campos son obligatorios." });
    if (nueva.length < 6) return setMensaje({ tipo: "danger", texto: "La nueva contraseña debe tener al menos 6 caracteres." });
    if (nueva !== confirmar) return setMensaje({ tipo: "danger", texto: "Las contraseñas nuevas no coinciden." });

    setEnviando(true);
    try {
      const data = await api.post("/api/cambiar-password", { passwordActual: actual, passwordNueva: nueva });
      setMensaje({ tipo: "success", texto: `${data.message} Cerrando sesión...` });
      setTimeout(async () => {
        await refrescar();
        navigate("/login", { replace: true });
      }, 1500);
    } catch (e) {
      setMensaje({ tipo: "danger", texto: e.message });
      setEnviando(false);
    }
  };

  const estilos = mensaje && {
    background: mensaje.tipo === "success" ? "#d4edda" : "#fde8e8",
    border: `1px solid ${mensaje.tipo === "success" ? "#c3e6cb" : "#f5c6cb"}`,
    color: mensaje.tipo === "success" ? "#155724" : "#c0392b",
    borderRadius: 10, padding: "12px 16px", fontSize: "0.85rem",
    display: "flex", alignItems: "center", gap: 10,
  };

  return (
    <Modal abierto={abierto} onCerrar={cerrar} centrado icono="bi-key-fill" titulo="Cambiar contraseña"
      subtitulo="Debes ingresar tu contraseña actual para crear una nueva"
      claseContenido="modal-recuperar" claseHeader="modal-recuperar-header"
      pie={
        <div className="modal-recuperar-botones d-flex gap-2">
          <button type="button" className="btn-cancelar-recuperacion" onClick={cerrar}>Cancelar</button>
          <button type="button" className="btn-enviar-recuperacion" disabled={enviando} onClick={enviar}>
            {enviando ? <><span className="spinner-border spinner-border-sm me-2"></span>Procesando...</>
              : <><i className="bi bi-check-lg me-2"></i>Cambiar contraseña</>}
          </button>
        </div>
      }>
      {mensaje && (
        <div className="mb-3" style={estilos}>
          <i className={`bi ${mensaje.tipo === "success" ? "bi-check-circle-fill" : "bi-exclamation-triangle-fill"}`}></i>
          <span>{mensaje.texto}</span>
        </div>
      )}
      <div className="campo-grupo">
        <label className="campo-label"><i className="bi bi-lock-fill me-2"></i>Contraseña actual</label>
        <PasswordInput value={actual} onChange={(e) => setActual(e.target.value)} placeholder="Ingresa tu contraseña actual" autoComplete="current-password" />
      </div>
      <div className="campo-grupo">
        <label className="campo-label"><i className="bi bi-lock-fill me-2"></i>Nueva contraseña</label>
        <PasswordInput value={nueva} onChange={(e) => setNueva(e.target.value)} placeholder="Mínimo 6 caracteres" autoComplete="new-password" />
      </div>
      <div className="campo-grupo">
        <label className="campo-label"><i className="bi bi-lock-fill me-2"></i>Confirmar nueva contraseña</label>
        <PasswordInput value={confirmar} onChange={(e) => setConfirmar(e.target.value)} placeholder="Repite la nueva contraseña" autoComplete="new-password" />
      </div>
    </Modal>
  );
}
