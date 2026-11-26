import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../api/client.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(null); // {rol, nombre, identificacion}
  const [cargando, setCargando] = useState(true);

  const refrescar = useCallback(async () => {
    try {
      const s = await api.get("/api/session");
      setUsuario(s.autenticado ? s : null);
    } catch {
      setUsuario(null);
    } finally {
      setCargando(false);
    }
  }, []);

  useEffect(() => {
    refrescar();
  }, [refrescar]);

  // Si el backend responde 401/403, la sesión caducó: volver al login.
  useEffect(() => {
    const alExpirar = () => setUsuario(null);
    window.addEventListener("feedback:no-autorizado", alExpirar);
    return () => window.removeEventListener("feedback:no-autorizado", alExpirar);
  }, []);

  const login = async (identificacion, contrasena) => {
    const r = await api.post("/api/login", { identificacion, contrasena });
    await refrescar();
    return r;
  };

  const logout = async () => {
    try {
      await api.post("/api/logout");
    } finally {
      setUsuario(null);
    }
  };

  return (
    <AuthContext.Provider value={{ usuario, cargando, login, logout, refrescar }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
