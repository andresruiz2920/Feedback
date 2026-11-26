import { useState } from "react";

export default function PasswordInput({ value, onChange, placeholder, autoComplete, name }) {
  const [ver, setVer] = useState(false);
  return (
    <div className="campo-password">
      <input
        type={ver ? "text" : "password"}
        className="campo-input"
        name={name}
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        autoComplete={autoComplete}
      />
      <button
        type="button"
        className="btn-password-toggle"
        onClick={() => setVer((v) => !v)}
        aria-label={ver ? "Ocultar contraseña" : "Mostrar contraseña"}
        title={ver ? "Ocultar contraseña" : "Mostrar contraseña"}
      >
        <i className={`bi ${ver ? "bi-eye-slash" : "bi-eye"}`}></i>
      </button>
    </div>
  );
}
