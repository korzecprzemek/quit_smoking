import { Check, CircleCheck } from "lucide-react";
import { useState } from "react";
import { days } from "../../services/format";

// "Dzień z aplikacją": the daily declaration and today's random missions.
function TodayCard({ declared, missions, repair, onDeclare, onCompleteMission }) {
  const [busyId, setBusyId] = useState(null);

  async function guarded(id, action) {
    setBusyId(id);
    await action();
    setBusyId(null);
  }

  return (
    <section className="card today-card">
      <div className="progress-head">
        <h2>Dziś</h2>
        <span className="card-label">
          Misje {missions.completed_count}/{missions.total_count}
        </span>
      </div>

      {declared ? (
        <p className="progress-success" role="status">
          <Check size={18} aria-hidden="true" />
          Deklaracja na dziś złożona
        </p>
      ) : (
        <button
          type="button"
          disabled={busyId === "declare"}
          onClick={() => guarded("declare", onDeclare)}
        >
          Dziś nie sięgam po używkę (+5 XP)
        </button>
      )}

      {repair.available && (
        <p className="notice">
          Passa ({days(repair.lost_streak)}) przepadła, ale możesz ją uratować: wykonaj dziś{" "}
          {repair.missions_required} misje ({repair.missions_completed_today}/
          {repair.missions_required}).
        </p>
      )}

      <ul className="mission-list">
        {missions.items.map((item) => {
          const done = item.status === "completed";
          return (
            <li key={item.id} className={`mission${done ? " is-done" : ""}`}>
              <div className="mission-text">
                <strong>{item.mission.title}</strong>
                <small>{item.mission.description}</small>
              </div>
              {done ? (
                <span className="mission-done" aria-label="Wykonana">
                  <CircleCheck size={22} aria-hidden="true" />
                </span>
              ) : (
                <button
                  type="button"
                  className="btn-small"
                  disabled={busyId === item.id}
                  onClick={() => guarded(item.id, () => onCompleteMission(item))}
                >
                  Zrobione
                </button>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

export default TodayCard;
