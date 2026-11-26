import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";
import ChangePasswordModal from "./ChangePasswordModal.jsx";

/** Equivalente de base.html: navbar + contenido + footer + modal de contraseña. */
export default function Layout({ children }) {
  const { usuario, logout } = useAuth();
  const navigate = useNavigate();
  const [verPassword, setVerPassword] = useState(false);

  const cerrarSesion = async (e) => {
    e.preventDefault();
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <>
      <nav className="navbar navbar-expand-lg feedback-navbar">
        <div className="container-fluid px-4">
          <a className="navbar-brand d-flex align-items-center gap-3" href="#" onClick={(e) => e.preventDefault()}>
            <div className="feedback-logo-nav">
              <img src="/img/Logo Nuevo_ _Feedback_.png" alt="feedback" width="200" />
              <img src="/img/CGMLTI.jpg" alt="CGMLTI" width="420" height="100" />
            </div>
          </a>
          <div className="feedbacknav ms-auto">
            <img src="/img/apren.png" alt="feedback" width="200" />
          </div>
          <div className="ms-auto d-flex align-items-center gap-3">
            {usuario && (
              <>
                <span className="nav-rol-badge d-inline-flex align-items-center">{usuario.rol.toUpperCase()}</span>
                <button type="button" className="btn-cambiar-password d-inline-flex align-items-center gap-2"
                  onClick={() => setVerPassword(true)}>
                  <i className="bi bi-key-fill"></i>Cambiar contraseña
                </button>
                <a href="/login" className="btn-cerrar-sesion d-inline-flex align-items-center gap-2" onClick={cerrarSesion}>
                  <i className="bi bi-box-arrow-right"></i>Cerrar sesión
                </a>
              </>
            )}
          </div>
        </div>
      </nav>

      <main className="main-content">{children}</main>

      <footer className="feedback-footer">
        <div className="container">
          <div className="row py-4">
            <div className="col-md-4 mb-3">
              <div className="footer-marca">
                <img src="/img/Logo Nuevo_ _Feedback_.png" alt="feedback" width="160" />
                <img src="/img/CGMLTI.jpg" alt="CGMLTI" width="200" height="60" />
              </div>
            </div>
            <div className="col-md-4 mb-3">
              <h6 className="footer-titulo">Dirección</h6>
              <p className="footer-info"><i className="bi bi-geo-alt-fill me-2"></i>Calle 52 N° 13 – 65, Bogotá D.C., Colombia</p>
              <p className="footer-info"><i className="bi bi-building me-2"></i>SENA Centro de Gestión de Mercados, Logística y Tecnologías de la Información - Sede Principal</p>
            </div>
            <div className="col-md-4 mb-3">
              <h6 className="footer-titulo">Contacto</h6>
              <p className="footer-info"><i className="bi bi-telephone-fill me-2"></i>+(57) 601 594 1301</p>
              <p className="footer-info"><i className="bi bi-envelope-fill me-2"></i>info@sena.edu.co</p>
              <p className="footer-info"><i className="bi bi-globe me-2"></i>mercadoslogisticaytecnologia.blogspot.com</p>
            </div>
          </div>
          <div className="footer-bottom">
            <span>© 2026 SENA - Servicio Nacional de Aprendizaje &amp; Software Rangers. Todos los derechos reservados.</span>
          </div>
        </div>
      </footer>

      <ChangePasswordModal abierto={verPassword} onCerrar={() => setVerPassword(false)} />
    </>
  );
}
