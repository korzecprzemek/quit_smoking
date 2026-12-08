import { Award, Lock } from "lucide-react";
import { useEffect, useState } from "react";
import PageHeader from "../PageHeader";
import { getBadges } from "../../services/api";
import { formatMoney, tokens } from "../../services/format";

const CATEGORIES = [
  { value: "abstinence", label: "Czas bez używki" },
  { value: "savings", label: "Oszczędności" },
  { value: "streak", label: "Passa" },
  { value: "cravings", label: "Pokonane głody" },
];

// "3 / 7 dni", "120 zł / 250 zł" ... depending on what the threshold measures.
function progressText(badge) {
  if (badge.code === "savings_goal") return badge.earned ? "" : "Osiągnij swój cel";
  switch (badge.category) {
    case "abstinence":
      return `${Math.floor(badge.current_value / 86400)} / ${badge.threshold / 86400} dni`;
    case "savings":
      return `${formatMoney(badge.current_value)} / ${formatMoney(badge.threshold)}`;
    case "streak":
      return `${badge.current_value} / ${badge.threshold} dni`;
    default:
      return `${badge.current_value} / ${badge.threshold}`;
  }
}

function BadgesView({ substances }) {
  const [badges, setBadges] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    getBadges()
      .then((data) => active && setBadges(data))
      .catch((loadError) => active && setError(loadError.message));
    return () => {
      active = false;
    };
  }, []);

  const substanceName = (id) => substances.find((s) => s.id === id)?.name;
  const earnedCount = badges?.filter((badge) => badge.earned).length ?? 0;

  return (
    <main className="App">
      <div className="page">
        <PageHeader
          title="Odznaki"
          subtitle={badges ? `Zdobyte: ${earnedCount} z ${badges.length}` : null}
        />
        {error && <p className="form-error">{error}</p>}
        {!badges && !error && <p className="muted">Wczytywanie…</p>}
        {badges &&
          CATEGORIES.map((category) => (
            <section key={category.value} className="card">
              <h2>{category.label}</h2>
              <ul className="badge-grid">
                {badges
                  .filter((badge) => badge.category === category.value)
                  .map((badge) => (
                    <li
                      key={`${badge.code}-${badge.substance_id ?? "all"}`}
                      className={`badge-tile${badge.earned ? " is-earned" : ""}`}
                    >
                      <span className={`badge-icon${badge.earned ? " is-earned" : ""}`}>
                        {badge.earned ? (
                          <Award size={20} aria-hidden="true" />
                        ) : (
                          <Lock size={18} aria-hidden="true" />
                        )}
                      </span>
                      <div>
                        <strong>{badge.name}</strong>
                        {badge.substance_id && (
                          <small className="muted"> · {substanceName(badge.substance_id)}</small>
                        )}
                        <small className="muted block">
                          {badge.earned ? `+${tokens(badge.token_reward)}` : progressText(badge)}
                        </small>
                      </div>
                    </li>
                  ))}
              </ul>
            </section>
          ))}
      </div>
    </main>
  );
}

export default BadgesView;
