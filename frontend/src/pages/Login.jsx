import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import Layout from "../components/Layout.jsx";
import Modal from "../components/Modal.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../context/ToastContext.jsx";
import { api } from "../api/client.js";

export default function Login() {
  const { usuario, login } = useAuth();
  const navigate = useNavigate();
  const showToast = useToast();
  const [identificacion, setIdentificacion] = useState("");
  const [contrasena, setContrasena] = useState("");
  const [verPass, setVerPass] = useState(false);
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  const [modal, setModal] = useState(false);
  const [recDoc, setRecDoc] = useState("");
  const [recCorreo, setRecCorreo] = useState("");
  const [recError, setRecError] = useState("");
  const [recEnviando, setRecEnviando] = useState(false);

  if (usuario) return <Navigate to={`/${usuario.rol}`} replace />;

  const enviar = async (e) => {
    e.preventDefault();
    setError("");
    if (!identificacion.trim() || !contrasena) {
      return setError("Número de identificación y contraseña son obligatorios.");
    }
    setEnviando(true);
    try {
      const r = await login(identificacion.trim(), contrasena);
      navigate(`/${r.rol}`, { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setEnviando(false);
    }
  };

  const enviarRecuperacion = async () => {
    setRecError("");
    if (!recDoc.trim()) return setRecError("Debes ingresar tu número de documento.");
    if (!recCorreo.trim()) return setRecError("Debes ingresar tu correo electrónico.");
    if (!recCorreo.includes("@") || !recCorreo.includes(".")) return setRecError("Ingresa un correo electrónico válido.");
    setRecEnviando(true);
    try {
      const r = await api.post("/api/recuperar-password", { documento: recDoc.trim(), correo: recCorreo.trim() });
      if (r.success) {
        setModal(false); setRecDoc(""); setRecCorreo("");
        showToast(r.message, "success");
      } else {
        setRecError(r.message);
      }
    } catch (err) {
      setRecError(err.message);
    } finally {
      setRecEnviando(false);
    }
  };

  return (
    <Layout>
      <div className="login-bg">
        <div className="login-container">
          <div className="login-card">
            <form className="login-form" onSubmit={enviar} noValidate>
              {error && (
                <div className="alert-error"><i className="bi bi-exclamation-triangle-fill me-2"></i>{error}</div>
              )}
              <div className="campo-grupo">
                <label className="campo-label">
                  <i className="bi bi-person-vcard me-2"></i>
                  Número de identificación
                </label>
                <input type="text" className="campo-input" value={identificacion}
                  onChange={(e) => setIdentificacion(e.target.value)} placeholder="Ingresa tu número de ID" />
              </div>
              <div className="campo-grupo">
                <label className="campo-label"><i className="bi bi-lock-fill me-2"></i>Contraseña</label>
                <div className="input-group">
                  <input type={verPass ? "text" : "password"} className="form-control campo-input" value={contrasena}
                    onChange={(e) => setContrasena(e.target.value)} placeholder="Ingresa tu contraseña"
                    style={{ borderTopRightRadius: 0, borderBottomRightRadius: 0 }} />
                  <button type="button" className="btn btn-outline-secondary" onClick={() => setVerPass((v) => !v)}
                    style={{ borderTopLeftRadius: 0, borderBottomLeftRadius: 0, borderLeft: "none" }}>
                    <i className={`bi ${verPass ? "bi-eye-slash" : "bi-eye"}`}></i>
                  </button>
                </div>
              </div>
              <button type="submit" className="btn-ingresar" disabled={enviando}>
                <i className="bi bi-box-arrow-in-right me-2"></i>
                {enviando ? "Ingresando..." : "Iniciar Sesión"}
              </button>
              <div className="recuperar-link">
                <a href="#" onClick={(e) => { e.preventDefault(); setRecError(""); setModal(true); }}>¿Olvidaste tu contraseña?</a>
              </div>
            </form>
          </div>
        </div>
      </div>

      <Modal abierto={modal} onCerrar={() => setModal(false)} centrado icono="bi-key-fill" titulo="Recuperar contraseña"
        subtitulo="Verifica tus datos para recuperar el acceso" claseContenido="modal-recuperar" claseHeader="modal-recuperar-header"
        pie={
          <div className="modal-recuperar-botones d-flex gap-2">
            <button type="button" className="btn-cancelar-recuperacion" onClick={() => setModal(false)}>Cancelar</button>
            <button type="button" className="btn-enviar-recuperacion" disabled={recEnviando} onClick={enviarRecuperacion}>
              {recEnviando ? <><span className="spinner-border spinner-border-sm me-2"></span>Enviando...</>
                : <><i className="bi bi-send-fill me-2"></i>Enviar verificación</>}
            </button>
          </div>
        }>
        <div className="recuperacion-info">
          <i className="bi bi-info-circle-fill"></i>
          <span>Ingresa tu número de documento y el correo electrónico asociado a tu cuenta.</span>
        </div>
        <div className="campo-grupo">
          <label className="campo-label"><i className="bi bi-person-vcard me-2"></i>Número de documento</label>
          <input type="text" className="campo-input" value={recDoc} onChange={(e) => setRecDoc(e.target.value)} placeholder="Ej: 1234567890" />
        </div>
        <div className="campo-grupo">
          <label className="campo-label"><i className="bi bi-envelope-fill me-2"></i>Correo electrónico</label>
          <input type="email" className="campo-input" value={recCorreo} onChange={(e) => setRecCorreo(e.target.value)} placeholder="Ej: usuario@correo.com" />
        </div>
        {recError && (
          <div className="alert-error"><i className="bi bi-exclamation-triangle-fill me-2"></i><span>{recError}</span></div>
        )}
      </Modal>
    </Layout>
  );
}
