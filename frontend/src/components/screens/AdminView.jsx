import { Link } from "react-router";
import { useEffect, useState } from "react";
import { getAdminOverview, getAdminUser, getAdminUsers } from "../../services/api";
import { formatMoney } from "../../services/format";
import "../../admin.css";

const TYPES = { cigarettes: "Papierosy", vape: "Vape", snus: "Snus", alcohol: "Alkohol", other: "Inna używka" };
const date = (value) => value ? new Date(value).toLocaleDateString("pl-PL") : "Brak";

function Metrics({ items }) {
  return <dl className="admin-metrics">{items.map(([label, value]) => (
    <div className="card" key={label}><dt>{label}</dt><dd>{value}</dd></div>
  ))}</dl>;
}

function UserDetail({ id, onClose }) {
  const [state, setState] = useState({ loading: true });
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    getAdminUser(id).then(
      (data) => active && setState({ data }),
      (error) => active && setState({ error: error.message }),
    );
    return () => { active = false; };
  }, [id, retry]);
  const data = state.data;
  return <section className="card admin-detail" aria-label="Szczegóły użytkownika" aria-live="polite">
    <div className="admin-heading"><h2>Postępy użytkownika</h2><button className="btn-secondary" onClick={onClose}>Zamknij szczegóły</button></div>
    {state.loading && <p role="status">Wczytywanie postępów…</p>}
    {state.error && <div role="alert"><p>{state.error}</p><button onClick={() => { setState({ loading: true }); setRetry(retry + 1); }}>Spróbuj ponownie</button></div>}
    {data && <>
      <h3>{data.display_name || data.email}</h3>
      <p className="muted">{data.email} · Konto od {date(data.created_at)} · {data.timezone}</p>
      <Metrics items={[
        ["Poziom", data.level], ["Przyznane XP", data.xp], ["Passa / rekord", `${data.streak_current} / ${data.streak_best} dni`],
        ["Oszczędności", formatMoney(data.money_saved)], ["Przetrwane głody", data.cravings_survived],
        ["Ukończone misje", data.completed_missions], ["Odznaki", data.badges], ["Żetony", data.tokens],
      ]} />
      <h3>Postępy odstawiania</h3>
      {data.substances.length === 0 ? <p className="muted">Użytkownik nie dodał jeszcze używek.</p> :
        <div className="admin-table-wrap"><table><caption className="muted">Pełne dni abstynencji i zgłoszone wpadki</caption><thead><tr><th>Używka</th><th>Obecnie</th><th>Rekord</th><th>Oszczędności</th><th>Wpadki</th></tr></thead>
          <tbody>{data.substances.map((s) => <tr key={s.id}><th scope="row">{TYPES[s.type] || s.type} · #{s.id}</th><td>{s.abstinence_days} dni</td><td>{s.best_days} dni</td><td>{formatMoney(s.money_saved)}</td><td>{s.relapses}</td></tr>)}</tbody>
        </table></div>}
    </>}
  </section>;
}

function Users({ query, status, offset, onPage, onSelect, selectedId }) {
  const [state, setState] = useState({ loading: true });
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    getAdminUsers({ q: query, status, offset, limit: 20 }).then(
      (data) => active && setState({ data }),
      (error) => active && setState({ error: error.message }),
    );
    return () => { active = false; };
  }, [query, status, offset, retry]);
  if (state.loading) return <p role="status">Wczytywanie użytkowników…</p>;
  if (state.error) return <div role="alert"><p>{state.error}</p><button onClick={() => { setState({ loading: true }); setRetry(retry + 1); }}>Spróbuj ponownie</button></div>;
  const { items, total } = state.data;
  return <>
    <p role="status" className="muted">Znaleziono: {total}</p>
    {items.length === 0 ? <p>Brak użytkowników spełniających kryteria.</p> : <div className="admin-table-wrap">
      <table><thead><tr><th>Użytkownik</th><th>Status</th><th>Poziom / XP</th><th>Passa</th><th>Ostatni dzień passy</th><th>Postępy</th></tr></thead>
        <tbody>{items.map((u) => <tr key={u.id} className={selectedId === u.id ? "is-selected" : ""}>
          <th scope="row"><strong>{u.display_name || "Bez nazwy"}</strong><small>{u.email}</small></th>
          <td><span className="admin-status">{u.is_admin ? "Administrator" : u.onboarding_completed ? "Po onboardingu" : "Przed onboardingiem"}</span></td>
          <td>{u.level} / {u.xp} XP</td><td>{u.streak_current} dni</td><td>{date(u.last_streak_activity)}</td>
          <td><button className="btn-small btn-secondary" aria-label={`Zobacz postępy: ${u.email}`} aria-pressed={selectedId === u.id} onClick={() => onSelect(u.id)}>Szczegóły</button></td>
        </tr>)}</tbody>
      </table>
    </div>}
    <nav className="admin-pagination" aria-label="Strony użytkowników">
      <button className="btn-secondary" disabled={offset === 0} onClick={() => onPage(Math.max(0, offset - 20))}>Poprzednia</button>
      <span>{total ? `${offset + 1}–${Math.min(offset + 20, total)} z ${total}` : "0 wyników"}</span>
      <button className="btn-secondary" disabled={offset + 20 >= total} onClick={() => onPage(offset + 20)}>Następna</button>
    </nav>
  </>;
}

export default function AdminView({ user, onLogout }) {
  const [overview, setOverview] = useState(null);
  const [error, setError] = useState(null);
  const [revision, setRevision] = useState(0);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState({ query: "", status: "all", offset: 0 });
  const [selectedId, setSelectedId] = useState(null);
  useEffect(() => {
    let active = true;
    getAdminOverview().then(
      (data) => active && setOverview(data),
      (err) => active && setError(err.message),
    );
    return () => { active = false; };
  }, [revision]);
  function refresh() { setError(null); setOverview(null); setRevision(revision + 1); }
  return <main className="App"><div className="admin-page">
    <header className="admin-heading"><div><span className="card-label">Puffless · Administracja</span><h1>Użytkownicy i postępy</h1><p className="muted">Zalogowano: {user.email}</p></div>
      <div className="admin-actions"><Link to="/passkeys">Klucze dostępu</Link><button className="btn-secondary" onClick={refresh}>Odśwież</button><button className="btn-secondary" onClick={onLogout}>Wyloguj</button></div>
    </header>
    {error && <p role="alert">{error} <button onClick={refresh}>Spróbuj ponownie</button></p>}
    {!overview && !error && <p role="status">Wczytywanie statystyk…</p>}
    {overview && <Metrics items={[["Wszystkie konta", overview.users], ["Po onboardingu", overview.onboarded], ["Administratorzy", overview.administrators], ["Śledzone używki", overview.substances], ["Przetrwane głody", overview.cravings_survived]]} />}
    <p className="muted">Podgląd postępów nie obejmuje prywatnych notatek ani powodów rzucania. XP i odznaki pokazują już przyznane nagrody; liczniki abstynencji i oszczędności są obliczane na moment odczytu.</p>
    <section className="card admin-users" aria-label="Użytkownicy">
      <form className="admin-filters" onSubmit={(event) => { event.preventDefault(); setFilter({ ...filter, query: search.trim(), offset: 0 }); setSelectedId(null); }}>
        <div className="field"><label htmlFor="admin-search">Szukaj po e-mailu lub nazwie</label><input id="admin-search" type="search" value={search} maxLength={100} onChange={(e) => setSearch(e.target.value)} placeholder="np. anna" /></div>
        <div className="field"><label htmlFor="admin-status">Status konta</label><select id="admin-status" value={filter.status} onChange={(e) => { setFilter({ ...filter, status: e.target.value, offset: 0 }); setSelectedId(null); }}>
          <option value="all">Wszystkie konta</option><option value="onboarded">Po onboardingu</option><option value="pending">Przed onboardingiem</option><option value="admin">Administratorzy</option>
        </select></div><button type="submit">Szukaj</button>
      </form>
      <Users key={JSON.stringify([filter, revision])} {...filter} onPage={(offset) => { setFilter({ ...filter, offset }); setSelectedId(null); }} onSelect={setSelectedId} selectedId={selectedId} />
    </section>
    {selectedId !== null && <UserDetail key={`${selectedId}-${revision}`} id={selectedId} onClose={() => setSelectedId(null)} />}
  </div></main>;
}
