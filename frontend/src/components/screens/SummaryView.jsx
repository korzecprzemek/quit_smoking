import { ChevronLeft, ChevronRight } from "lucide-react";
import { useEffect, useState } from "react";
import PageHeader from "../PageHeader";
import { getWeeklySummary } from "../../services/api";
import { formatDate, formatMoney, triggerLabel } from "../../services/format";

const METRICS = [
  { key: "cravings_survived", label: "Pokonane głody", better: "up" },
  { key: "money_saved", label: "Zaoszczędzone", better: "up", money: true },
  { key: "doses_avoided", label: "Pominięte dawki", better: "up" },
  { key: "relapses", label: "Wpadki", better: "down" },
  { key: "missions_completed", label: "Wykonane misje", better: "up" },
  { key: "declarations", label: "Deklaracje", better: "up" },
  { key: "xp_gained", label: "Zdobyte XP", better: "up" },
];

function shiftWeek(isoMonday, weeks) {
  const [y, m, d] = isoMonday.split("-").map(Number);
  const date = new Date(y, m - 1, d + weeks * 7);
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

function Change({ metric, value }) {
  if (value === 0) return <small className="muted">bez zmian</small>;
  const good = metric.better === "up" ? value > 0 : value < 0;
  const text = metric.money ? formatMoney(Math.abs(value)) : Math.abs(value);
  return (
    <small className={good ? "change-good" : "change-bad"}>
      {value > 0 ? "▲" : "▼"} {text} vs poprzedni tydzień
    </small>
  );
}

// "Koniec tygodnia": the week's numbers compared with the week before.
function SummaryView() {
  // null = the API's default, i.e. the last completed week.
  const [weekStart, setWeekStart] = useState(null);
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    getWeeklySummary(weekStart)
      .then((data) => {
        if (!active) return;
        setSummary(data);
        setError(null);
      })
      .catch((loadError) => active && setError(loadError.message));
    return () => {
      active = false;
    };
  }, [weekStart]);

  const current = summary?.current;

  return (
    <main className="App">
      <div className="page">
        <PageHeader title="Podsumowanie tygodnia" />
        {error && <p className="form-error">{error}</p>}
        {current && (
          <>
            <div className="week-nav">
              <button
                type="button"
                className="icon-button"
                aria-label="Poprzedni tydzień"
                onClick={() => setWeekStart(shiftWeek(current.week_start, -1))}
              >
                <ChevronLeft size={20} aria-hidden="true" />
              </button>
              <strong>
                {formatDate(current.week_start)} – {formatDate(current.week_end)}
                {!summary.is_complete && " (w trakcie)"}
              </strong>
              <button
                type="button"
                className="icon-button"
                aria-label="Następny tydzień"
                disabled={!summary.is_complete}
                onClick={() => setWeekStart(shiftWeek(current.week_start, 1))}
              >
                <ChevronRight size={20} aria-hidden="true" />
              </button>
            </div>

            <section className="card">
              <span className="card-label">Najczęstszy wyzwalacz</span>
              <h2>
                {current.top_trigger
                  ? `${triggerLabel(current.top_trigger)} (${current.top_trigger_count}×)`
                  : "Brak danych"}
              </h2>
            </section>

            <div className="summary-grid">
              {METRICS.map((metric) => (
                <div key={metric.key} className="stat-card">
                  <span>{metric.label}</span>
                  <strong>
                    {metric.money ? formatMoney(current[metric.key]) : current[metric.key]}
                  </strong>
                  <Change metric={metric} value={summary.change[metric.key]} />
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </main>
  );
}

export default SummaryView;
