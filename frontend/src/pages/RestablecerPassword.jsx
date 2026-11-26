import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import "../styles/restablecer_password.css";
import PasswordInput from "../components/PasswordInput.jsx";
import { api } from "../api/client.js";

// Esta pantalla usa su propio CSS (igual que el original); al terminar se
// recarga la página completa hacia /login para no arrastrar sus estilos.
const irAlLogin = (e) => { e?.preventDefault(); window.location.assign("/login"); };

export default function RestablecerPassword() {
  const { token } = useParams();
  const [estado, setEstado] = useState("cargando"); // cargando | invalido | formulario | exito
  const [info, setInfo] = useState(null);
  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState("");
  const [nueva, setNueva] = useState("");
  const [confirmar, setConfirmar] = useState("");
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    api.get(`/api/restablecer-password/${token}`)
      .then((d) => {
        if (d.valido) { setInfo(d); setEstado("formulario"); }
        else { setMensaje(d.message); setEstado("invalido"); }
      })
      .catch((e) => { setMensaje(e.message); setEstado("invalido"); });
  }, [token]);

  const guardar = async (e) => {
    e.preventDefault();
    setError("");
    if (!nueva || !confirmar) return setError("Debes completar ambos campos.");
    if (nueva !== confirmar) return setError("Las contraseñas no coinciden.");
    if (nueva.length < 6) return setError("La contraseña debe tener al menos 6 caracteres.");
    setEnviando(true);
    try {
      const r = await api.post(`/api/restablecer-password/${token}`, { nueva_contrasena: nueva, confirmar_contrasena: confirmar });
      setMensaje(r.message); setEstado("exito");
    } catch (err) {
      setError(err.message);
    } finally { setEnviando(false); }
  };

  const u = info?.usuario_datos;
  return (
    <div className="reset-wrapper">
      <div className="logo-card"><img src="/img/Logo Nuevo_ _Feedback_.png" alt="FeedBack Logo" /></div>
      <div className="reset-card">
        {estado === "cargando" && <p className="text-center">Verificando enlace...</p>}

        {estado === "invalido" && (
          <>
            <div className="token-error-container">
              <div className="icono-error"><i className="bi bi-x-lg"></i></div>
              <h2>Enlace no válido</h2><p>{mensaje}</p>
            </div>
            <a href="/login" className="btn-restablecer" onClick={irAlLogin}><i className="bi bi-box-arrow-in-right"></i>Volver al inicio de sesión</a>
          </>
        )}

        {estado === "exito" && (
          <>
            <div className="exito-container">
              <div className="icono-exito"><i className="bi bi-check-lg"></i></div>
              <h2>¡Contraseña actualizada!</h2><p>{mensaje}</p>
              <p style={{ color: "#00843D", fontWeight: 600 }}><i className="bi bi-shield-check me-1"></i>Tu cuenta está segura</p>
            </div>
            <a href="/login" className="btn-restablecer" onClick={irAlLogin}><i className="bi bi-box-arrow-in-right"></i>Iniciar sesión</a>
          </>
        )}

        {estado === "formulario" && (
          <>
            <div className="reset-card-header">
              <div className="icono-header"><i className="bi bi-key-fill"></i></div>
              <h2>Restablecer contraseña</h2>
              <p>Ingresa tu nueva contraseña para recuperar el acceso a tu cuenta.</p>
            </div>
            {u && (
              <div className="user-info-card">
                <div className="user-info-title"><i className="bi bi-person-vcard-fill"></i>Información de la cuenta</div>
                <div className="user-info-grid">
                  <div className="user-info-item"><span className="label">👤 Rol</span><span className="valor">{info.rol.charAt(0).toUpperCase() + info.rol.slice(1)}</span></div>
                  <div className="user-info-item"><span className="label">📝 Nombre</span><span className="valor">{u.nombre}</span></div>
                  {u.ficha && u.ficha !== "N/A" && <div className="user-info-item"><span className="label">📚 Ficha</span><span className="valor">{u.ficha}</span></div>}
                  {u.programa && <div className="user-info-item"><span className="label">📖 Programa</span><span className="valor" style={{ fontSize: "0.8rem" }}>{u.programa}</span></div>}
                  <div className="user-info-item"><span className="label">🆔 Documento</span><span className="valor">{u.documento}</span></div>
                </div>
              </div>
            )}
            {error && <div className="alert-custom alert-error"><i className="bi bi-exclamation-triangle-fill"></i><span>{error}</span></div>}
            <form onSubmit={guardar}>
              <div className="campo-grupo">
                <label className="campo-label"><i className="bi bi-lock-fill me-1"></i>Nueva contraseña</label>
                <PasswordInput value={nueva} onChange={(e) => setNueva(e.target.value)} placeholder="Escribe tu nueva contraseña" />
                <div className="password-rules"><i className="bi bi-info-circle"></i> Mínimo 6 caracteres</div>
              </div>
              <div className="campo-grupo">
                <label className="campo-label"><i className="bi bi-lock-fill me-1"></i>Confirmar contraseña</label>
                <PasswordInput value={confirmar} onChange={(e) => setConfirmar(e.target.value)} placeholder="Repite tu nueva contraseña" />
              </div>
              <button type="submit" className="btn-restablecer" disabled={enviando}>
                <i className="bi bi-check-circle-fill"></i>Restablecer contraseña
              </button>
            </form>
          </>
        )}
        <div className="reset-card-footer">
          <p>© 2026 SENA - Servicio Nacional de Aprendizaje &amp; Software Rangers. Todos los derechos reservados.</p>
        </div>
      </div>
    </div>
  );
}
