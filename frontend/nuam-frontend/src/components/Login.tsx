"use client";
import { useState } from "react";
import {
  loginUsuario,
  setTokenSesion,
  verificarMfaUsuario,
  type SesionUsuario,
} from "@/lib/api";
import Win from "./Win";

type Props = {
  onLogin: (s: SesionUsuario) => void;
  toast: (m: string) => void;
};

// ignacio: pantalla de login con doble factor mfa conectada a /auth/login y /auth/mfa/verify de engelberth
export default function Login({ onLogin, toast }: Props) {
  const [correo, setCorreo] = useState("operador@demo.test");
  const [password, setPassword] = useState("NuamDemo2025!");
  const [mfaToken, setMfaToken] = useState<string | null>(null);
  const [codigoMfa, setCodigoMfa] = useState("123456");
  const [cargando, setCargando] = useState(false);

  const enviarLogin = async () => {
    setCargando(true);
    try {
      const res = await loginUsuario(correo, password);
      if (res.mfa_requerido && res.mfa_token) {
        setMfaToken(res.mfa_token);
        toast("Credenciales validas. Ingresa tu codigo MFA (demo: 123456)");
      } else if (res.access_token) {
        setTokenSesion(res.access_token);
        onLogin({ token: res.access_token, correo, rol: "OPERADOR_CORREDORA" });
      }
    } catch (e) {
      toast(e instanceof Error ? e.message : "error al iniciar sesion");
    } finally {
      setCargando(false);
    }
  };

  const enviarMfa = async () => {
    if (!mfaToken) return;
    setCargando(true);
    try {
      const res = await verificarMfaUsuario(mfaToken, codigoMfa);
      setTokenSesion(res.access_token);
      toast(`Bienvenido (${res.rol})`);
      onLogin({ token: res.access_token, correo, rol: res.rol });
    } catch (e) {
      toast(e instanceof Error ? e.message : "codigo mfa incorrecto");
    } finally {
      setCargando(false);
    }
  };

  return (
    <Win
      title="Acceso al Sistema nuam"
      extra="Autenticacion + MFA"
      style={{ maxWidth: 460, margin: "24px auto" }}
    >
      {!mfaToken ? (
        <>
          <div className="row">
            <label style={{ width: "100%" }}>
              Correo corporativo
              <input
                className="req"
                type="email"
                value={correo}
                onChange={(e) => setCorreo(e.target.value)}
              />
            </label>
          </div>
          <div className="row">
            <label style={{ width: "100%" }}>
              Contraseña
              <input
                className="req"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
          </div>
          <div className="sum">
            Demo: <code>operador@demo.test</code> / <code>auditor@demo.test</code> /{" "}
            <code>admin@demo.test</code> (clave: <code>NuamDemo2025!</code>)
          </div>
          <div className="bar">
            <button
              className="b"
              onClick={() => {
                setTokenSesion(null);
                toast("Modo demo activado sin bloqueo");
                onLogin({ token: "", correo: "operador@demo.test", rol: "OPERADOR_CORREDORA" });
              }}
            >
              Entrar directo (Modo Demo)
            </button>
            <button className="b p sp" disabled={cargando} onClick={enviarLogin}>
              {cargando ? "Validando..." : "Iniciar sesion"}
            </button>
          </div>
        </>
      ) : (
        <>
          <div className="sum good">
            Segundo factor requerido para <b>{correo}</b>
          </div>
          <div className="row">
            <label style={{ width: "100%" }}>
              Codigo TOTP (6 digitos)
              <input
                className="req"
                value={codigoMfa}
                onChange={(e) => setCodigoMfa(e.target.value)}
              />
            </label>
          </div>
          <div className="bar">
            <button className="b" onClick={() => setMfaToken(null)}>
              Volver
            </button>
            <button className="b p sp" disabled={cargando} onClick={enviarMfa}>
              {cargando ? "Verificando..." : "Verificar MFA"}
            </button>
          </div>
        </>
      )}
    </Win>
  );
}
