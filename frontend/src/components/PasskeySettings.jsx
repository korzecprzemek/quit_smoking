import { useEffect, useState } from "react";
import PageHeader from "./PageHeader";
import { deletePasskey, getPasskeys, renamePasskey } from "../services/api";
import { createPasskey, passkeysSupported } from "../services/passkeys";

const date = (value) => value ? new Date(value).toLocaleString("pl-PL") : "Jeszcze nie użyto";

function KeyRow({ item, onChange, disabled, act }) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(item.name);
  const [confirmDelete, setConfirmDelete] = useState(false);
  async function save(event) {
    event.preventDefault();
    const result = await act(() => renamePasskey(item.id, name.trim()), "Zmieniono nazwę klucza.");
    if (result) { onChange(result); setEditing(false); }
  }
  return <li className="settings-item">
    <div className="settings-row">
      <div className="settings-row-text"><strong>{item.name}</strong><small>Dodano: {date(item.created_at)}</small><small>Ostatnie użycie: {date(item.last_used_at)}</small></div>
      <button type="button" className="btn-small btn-secondary" disabled={disabled} onClick={() => { setEditing(!editing); setName(item.name); setConfirmDelete(false); }} aria-label={`Zmień nazwę: ${item.name}`}>Zmień nazwę</button>
      <button type="button" className="btn-small btn-secondary" disabled={disabled} onClick={() => { setConfirmDelete(true); setEditing(false); }} aria-label={`Usuń: ${item.name}`}>Usuń</button>
    </div>
    {editing && <form className="settings-editor" onSubmit={save}>
      <label htmlFor={`passkey-name-${item.id}`}>Nazwa klucza</label><input id={`passkey-name-${item.id}`} required maxLength={80} value={name} onChange={(e) => setName(e.target.value)} />
      <div className="form-actions"><button className="btn-small" disabled={disabled || !name.trim()}>Zapisz nazwę</button><button type="button" className="btn-small btn-secondary" disabled={disabled} onClick={() => setEditing(false)}>Anuluj</button></div>
    </form>}
    {confirmDelete && <div className="settings-editor">
      <p>Usunąć „{item.name}” z tego konta? Tym kluczem nie będzie już można się zalogować. Hasło nadal będzie działać.</p>
      <div className="form-actions"><button type="button" className="btn-small" disabled={disabled} onClick={async () => {
        const result = await act(async () => { await deletePasskey(item.id); return true; }, "Usunięto klucz z konta. Możesz też usunąć jego kopię z menedżera kluczy na urządzeniu.");
        if (result) onChange(null);
      }}>Potwierdź usunięcie</button><button type="button" className="btn-small btn-secondary" disabled={disabled} onClick={() => setConfirmDelete(false)}>Anuluj</button></div>
    </div>}
  </li>;
}

export default function PasskeySettings({ standalone = false }) {
  const [keys, setKeys] = useState(null);
  const [loadError, setLoadError] = useState(null);
  const [revision, setRevision] = useState(0);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  useEffect(() => {
    let active = true;
    getPasskeys().then(
      (data) => active && setKeys(data),
      (err) => active && setLoadError(err.message),
    );
    return () => { active = false; };
  }, [revision]);
  async function act(action, success) {
    setBusy(true); setError(null); setMessage(null);
    try {
      const result = await action();
      setMessage(success);
      return result;
    } catch (err) {
      setError(err.message);
      return null;
    } finally { setBusy(false); }
  }
  async function add(event) {
    event.preventDefault();
    const key = await act(() => createPasskey(name.trim(), password), "Dodano passkey. Przy kolejnym logowaniu wybierz „Zaloguj przez passkey”.");
    setPassword("");
    if (key) { setKeys((current) => [...current, key]); setName(""); }
  }
  const content = <section className="card settings-section" aria-labelledby="passkey-title">
    <h2 id="passkey-title">Klucze dostępu (passkey)</h2>
    <p className="muted">Loguj się za pomocą odcisku palca, rozpoznawania twarzy, PIN-u urządzenia lub klucza bezpieczeństwa. Hasło pozostaje dostępne jako alternatywa.</p>
    {message && <p role="status">{message}</p>}
    {error && <p className="form-error" role="alert">{error}</p>}
    {loadError && <div role="alert"><p>{loadError}</p><button type="button" onClick={() => { setLoadError(null); setRevision(revision + 1); }}>Spróbuj ponownie</button></div>}
    {!keys && !loadError && <p role="status">Wczytywanie kluczy…</p>}
    {keys && <>
      {keys.length === 0 ? <p>Nie masz jeszcze kluczy dostępu.</p> : <ul className="settings-list">{keys.map((item) => <KeyRow key={item.id} item={item} act={act} disabled={busy} onChange={(updated) => setKeys((current) => updated ? current.map((k) => k.id === item.id ? updated : k) : current.filter((k) => k.id !== item.id))} />)}</ul>}
      {keys.length >= 10 ? <p>Osiągnięto limit 10 kluczy. Usuń nieużywany klucz, aby dodać kolejny.</p> : <form className="settings-editor" onSubmit={add}>
        <h3>Dodaj passkey</h3>
        <div className="field-row">
          <div className="field"><label htmlFor="new-passkey-name">Nazwa klucza</label><input id="new-passkey-name" required maxLength={80} placeholder="np. MacBook lub telefon" value={name} onChange={(e) => setName(e.target.value)} disabled={busy} /></div>
          <div className="field"><label htmlFor="passkey-password">Potwierdź hasłem konta</label><input id="passkey-password" type="password" autoComplete="current-password" required maxLength={128} value={password} onChange={(e) => setPassword(e.target.value)} disabled={busy} /></div>
        </div>
        {!passkeysSupported() && <p className="muted">Tworzenie passkey wymaga obsługiwanej przeglądarki i HTTPS lub localhost.</p>}
        <button type="submit" disabled={busy || !passkeysSupported() || !name.trim() || !password}>{busy ? "Chwileczkę…" : "Utwórz passkey"}</button>
      </form>}
    </>}
  </section>;
  return standalone ? <main className="App"><div className="page"><PageHeader title="Klucze dostępu" />{content}</div></main> : content;
}
