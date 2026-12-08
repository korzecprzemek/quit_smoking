import { useEffect, useState } from "react";
import PageHeader from "../PageHeader";
import { getCravings } from "../../services/api";
import { formatDateTime, triggerLabel } from "../../services/format";

const STATUS = {
  active: "w trakcie",
  survived: "pokonany",
  relapsed: "wpadka",
};

const PAGE_SIZE = 20;

// The private craving journal, newest first.
function JournalView({ substances }) {
  const [entries, setEntries] = useState([]);
  const [total, setTotal] = useState(null);
  const [offset, setOffset] = useState(0);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    getCravings({ limit: PAGE_SIZE, offset })
      .then((page) => {
        if (!active) return;
        setEntries((current) => (offset === 0 ? page.items : [...current, ...page.items]));
        setTotal(page.total);
      })
      .catch((loadError) => active && setError(loadError.message));
    return () => {
      active = false;
    };
  }, [offset]);

  const substanceName = (id) => substances.find((s) => s.id === id)?.name ?? "usunięta używka";

  return (
    <main className="App">
      <div className="page">
        <PageHeader title="Dziennik głodów" subtitle="Widzisz go tylko Ty." />
        {error && <p className="form-error">{error}</p>}
        {total === 0 && (
          <section className="card">
            <p className="muted">Pusto. Gdy użyjesz przycisku SOS, wpis pojawi się tutaj.</p>
          </section>
        )}
        <ul className="journal">
          {entries.map((entry) => (
            <li key={entry.id} className={`card journal-entry is-${entry.status}`}>
              <div className="progress-head">
                <strong>{substanceName(entry.substance_id)}</strong>
                <span className="card-label">{formatDateTime(entry.started_at)}</span>
              </div>
              <p>
                Siła {entry.intensity}/10 · {triggerLabel(entry.trigger)} ·{" "}
                <span className="status">{STATUS[entry.status]}</span>
                {entry.xp_awarded > 0 && ` · +${entry.xp_awarded} XP`}
              </p>
              {entry.exercise && <small className="muted">Ćwiczenie: {entry.exercise.title}</small>}
              {entry.note && <p className="journal-note">{entry.note}</p>}
            </li>
          ))}
        </ul>
        {total !== null && entries.length < total && (
          <button type="button" className="btn-secondary" onClick={() => setOffset(entries.length)}>
            Pokaż starsze
          </button>
        )}
      </div>
    </main>
  );
}

export default JournalView;
