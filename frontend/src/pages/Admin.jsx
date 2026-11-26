import { useEffect, useState } from "react";
import "../styles/admin.css";
import Layout from "../components/Layout.jsx";
import { api } from "../api/client.js";
import CargaMasiva from "./admin/CargaMasiva.jsx";
import GestionAprendices from "./admin/GestionAprendices.jsx";
import GestionInstructores from "./admin/GestionInstructores.jsx";
import Trimestres from "./admin/Trimestres.jsx";
import Asignaciones from "./admin/Asignaciones.jsx";
import { CrearFormulario, GestionFormularios } from "./admin/Formularios.jsx";
import Evaluaciones from "./admin/Evaluaciones.jsx";
import Reporte from "./admin/Reporte.jsx";

const SECCIONES = [
  { clase: "aprendices", icono: "bi-mortarboard-fill", titulo: "Opciones de Aprendices", tarjetas: [
    { id: "cargaAprendices", icono: "bi-file-earmark-arrow-up", titulo: "Cargar aprendices", desc: "Carga masiva desde el reporte de SENA (Excel)", boton: "bi-upload" },
    { id: "gestionAprendices", icono: "bi-person-gear", titulo: "Gestionar aprendices", desc: "Consulta el listado de aprendices por ficha o nombre", boton: "bi-gear" } ] },
  { clase: "instructores", icono: "bi-person-badge-fill", titulo: "Opciones de Instructores", tarjetas: [
    { id: "cargaInstructores", icono: "bi-file-earmark-arrow-up", titulo: "Cargar instructores", desc: "Carga masiva de instructores desde archivo", boton: "bi-upload" },
    { id: "gestionInstructores", icono: "bi-person-gear", titulo: "Gestionar instructores", desc: "Consulta y edita cuentas de instructores", boton: "bi-gear" } ] },
  { clase: "cronograma", icono: "bi-clipboard2-check-fill", titulo: "Opciones de Cronograma", tarjetas: [
    { id: "trimestres", icono: "bi-calendar3", titulo: "Crear y Gestionar Trimestres", desc: "Crea y activa/desactiva trimestres", boton: "bi-calendar-plus" },
    { id: "asignaciones", icono: "bi-people", titulo: "Asignar Instructores", desc: "Asigna instructores a fichas", boton: "bi-person-plus" } ] },
  { clase: "evaluacion", icono: "bi-clipboard2-check-fill", titulo: "Opciones de Evaluación", tarjetas: [
    { id: "crearFormulario", icono: "bi-file-earmark-text", titulo: "Crear formulario de evaluación", desc: "Diseña el formulario de evaluación", boton: "bi-plus-lg" },
    { id: "gestionFormularios", icono: "bi-clipboard-check", titulo: "Gestionar formularios", desc: "Observa, edita o elimina formularios de evaluación creados", boton: "bi-gear" } ] },
  { clase: "reportes", icono: "bi-clipboard2-check-fill", titulo: "Opciones de Reportes", tarjetas: [
    { id: "evaluaciones", icono: "bi-clipboard-data", titulo: "Gestionar evaluaciones", desc: "Explora evaluaciones por ficha e instructor, con detalle por criterio", boton: "bi-eye" },
    { id: "reporte", icono: "bi-file-earmark-pdf", titulo: "Reportes finales de trimestre", desc: "Descarga el PDF del rendimiento de instructores en un trimestre", boton: "bi-download" } ] },
];

export default function Admin() {
  const [d, setD] = useState(null);
  const [error, setError] = useState("");
  const [abierto, setAbierto] = useState(null);
  useEffect(() => { api.get("/api/admin/dashboard").then(setD).catch((e) => setError(e.message)); }, []);

  const cerrar = () => setAbierto(null);
  if (error) return <Layout><div className="container py-4"><div className="alert alert-danger">{error}</div></div></Layout>;
  if (!d) return <Layout><div className="container py-5 text-center">Cargando...</div></Layout>;

  return (
    <Layout>
      <div className="container py-4">
        <div className="saludo-bar mb-4">
          <div>
            <h4 className="saludo-texto"><i className="bi bi-hand-wave me-2"></i>¡Hola, <span className="nombre-verde">{d.nombre}</span>!</h4>
            <p className="ficha-texto mb-1"><i className="bi bi-person-badge me-2"></i><strong>Rol:</strong> Administrador</p>
            <p className="ficha-texto mb-0"><i className="bi bi-person-vcard me-2"></i><strong>Usuario:</strong> {d.identificacion}
              <span className="ms-3"><i className="bi bi-gear me-2"></i>Panel de control — FeedBack</span></p>
            <p className="ficha-texto mb-0 mt-1"><i className="bi bi-bar-chart me-2"></i>
              {d.total_aprendices} aprendices · {d.total_instructores} instructores · {d.total_evaluaciones} evaluaciones</p>
          </div>
        </div>

        <div className="admin-grid">
          {SECCIONES.map((s) => (
            <div className="admin-seccion" key={s.titulo}>
              <div className={`admin-seccion-header ${s.clase}`}><i className={`bi ${s.icono} me-2`}></i>{s.titulo}</div>
              <div className="admin-opciones">
                {s.tarjetas.map((t) => (
                  <div className="admin-card" key={t.id}>
                    <div className="admin-card-icono"><i className={`bi ${t.icono}`}></i></div>
                    <div className="admin-card-info"><div className="admin-card-titulo">{t.titulo}</div><div className="admin-card-desc">{t.desc}</div></div>
                    <button type="button" className="btn-admin-accion" onClick={() => setAbierto(t.id)}><i className={`bi ${t.boton}`}></i></button>
                  </div>))}
              </div>
            </div>))}
        </div>
      </div>

      <CargaMasiva abierto={abierto === "cargaAprendices"} onCerrar={cerrar} tipo="aprendices" />
      <CargaMasiva abierto={abierto === "cargaInstructores"} onCerrar={cerrar} tipo="instructores" />
      <GestionAprendices abierto={abierto === "gestionAprendices"} onCerrar={cerrar} />
      <GestionInstructores abierto={abierto === "gestionInstructores"} onCerrar={cerrar} />
      <Trimestres abierto={abierto === "trimestres"} onCerrar={cerrar} />
      <Asignaciones abierto={abierto === "asignaciones"} onCerrar={cerrar} />
      <CrearFormulario abierto={abierto === "crearFormulario"} onCerrar={cerrar} />
      <GestionFormularios abierto={abierto === "gestionFormularios"} onCerrar={cerrar} />
      <Evaluaciones abierto={abierto === "evaluaciones"} onCerrar={cerrar} />
      <Reporte abierto={abierto === "reporte"} onCerrar={cerrar} />
    </Layout>
  );
}
