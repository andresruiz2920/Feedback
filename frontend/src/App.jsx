import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./context/AuthContext.jsx";
import Login from "./pages/Login.jsx";

const RestablecerPassword = lazy(() => import("./pages/RestablecerPassword.jsx"));
const Aprendiz = lazy(() => import("./pages/Aprendiz.jsx"));
const Instructor = lazy(() => import("./pages/Instructor.jsx"));
const Admin = lazy(() => import("./pages/Admin.jsx"));

/** Protege una ruta: solo entra el rol indicado; si no, vuelve al login. */
function Protegida({ rol, children }) {
  const { usuario, cargando } = useAuth();
  if (cargando) return <div className="container py-5 text-center">Cargando...</div>;
  if (!usuario || usuario.rol !== rol) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  return (
    <Suspense fallback={<div className="container py-5 text-center">Cargando...</div>}>
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route path="/login" element={<Login />} />
        <Route path="/restablecer-password/:token" element={<RestablecerPassword />} />
        <Route path="/aprendiz" element={<Protegida rol="aprendiz"><Aprendiz /></Protegida>} />
        <Route path="/instructor" element={<Protegida rol="instructor"><Instructor /></Protegida>} />
        <Route path="/admin" element={<Protegida rol="admin"><Admin /></Protegida>} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </Suspense>
  );
}
