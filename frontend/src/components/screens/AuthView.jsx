import { useState } from "react";
import { Link } from "react-router";
import { passkeysSupported } from "../../services/passkeys";

// Login and registration share one form; `mode` decides the extra field,
// the texts and where the switch link points.
function AuthView({ mode, onSubmit, onPasskeyLogin }) {
  const isRegister = mode === "register";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onSubmit(email.trim(), password, displayName.trim());
    } catch (submitError) {
      setError(submitError.message);
      setBusy(false);
    }
  }

  async function handlePasskey() {
    setBusy(true);
    setError(null);
    try {
      await onPasskeyLogin();
    } catch (loginError) {
      setError(loginError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="onboarding">
      <div>
        <h1>Puffless</h1>
        <p className="subtitle">
          {isRegister ? "Załóż konto i zacznij od dziś." : "Dzień po dniu. Zaloguj się."}
        </p>
      </div>

      <form className="card onboarding-card" onSubmit={handleSubmit}>
        <h2>{isRegister ? "Rejestracja" : "Logowanie"}</h2>

        {isRegister && (
          <div className="field">
            <label htmlFor="auth-name">Imię lub pseudonim (opcjonalnie)</label>
            <input
              id="auth-name"
              autoComplete="nickname"
              maxLength={80}
              value={displayName}
              onChange={(event) => setDisplayName(event.target.value)}
            />
          </div>
        )}

        <div className="field">
          <label htmlFor="auth-email">E-mail</label>
          <input
            id="auth-email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </div>

        <div className="field">
          <label htmlFor="auth-password">Hasło</label>
          <input
            id="auth-password"
            type="password"
            autoComplete={isRegister ? "new-password" : "current-password"}
            required
            minLength={isRegister ? 8 : undefined}
            maxLength={128}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
          {isRegister && <small className="muted">Co najmniej 8 znaków.</small>}
        </div>

        {error && (
          <p className="form-error" role="alert">
            {error}
          </p>
        )}

        <button type="submit" className="btn-lg" disabled={busy}>
          {busy ? "Chwileczkę…" : isRegister ? "Załóż konto" : "Zaloguj się"}
        </button>

        {!isRegister && <>
          <button type="button" className="btn-lg btn-secondary" disabled={busy || !passkeysSupported()} onClick={handlePasskey}>
            Zaloguj przez passkey
          </button>
          <small className="muted">{passkeysSupported()
            ? "Użyj wcześniej dodanego klucza — bez wpisywania e-maila i hasła."
            : "Passkey wymaga obsługiwanej przeglądarki i HTTPS lub localhost."}</small>
        </>}

        <p className="muted center">
          {isRegister ? "Masz już konto? " : "Nie masz konta? "}
          <Link to={isRegister ? "/login" : "/register"}>
            {isRegister ? "Zaloguj się" : "Zarejestruj się"}
          </Link>
        </p>
      </form>
    </main>
  );
}

export default AuthView;
