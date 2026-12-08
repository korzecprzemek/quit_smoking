import { Link } from "react-router";
import { formatMoney } from "../../services/format";

// Progress bar towards the savings goal (already rolled forward to "now").
function GoalCard({ goal }) {
  if (!goal) {
    return (
      <section className="card goal-card">
        <h2>Cel oszczędnościowy</h2>
        <p className="muted">
          Wyznacz cel, na który odkładasz – <Link to="/settings">ustaw go w ustawieniach</Link>.
        </p>
      </section>
    );
  }

  return (
    <section className="card goal-card">
      <div className="progress-head">
        <h2>{goal.name}</h2>
        <span className="card-label">{goal.progress_percent}%</span>
      </div>
      <div
        className="goal-bar"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={goal.progress_percent}
        aria-label={`Postęp celu ${goal.name}`}
      >
        <div style={{ width: `${goal.progress_percent}%` }} />
      </div>
      <p className="muted">
        {goal.achieved
          ? `Cel osiągnięty! Odłożone: ${formatMoney(goal.target_amount)}.`
          : `${formatMoney(goal.saved_amount)} z ${formatMoney(goal.target_amount)} – brakuje ${formatMoney(goal.remaining_amount)}.`}
      </p>
    </section>
  );
}

export default GoalCard;
