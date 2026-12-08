import { Flame, Snowflake } from "lucide-react";
import { days, tokens as tokensLabel } from "../../services/format";

// Streak, freezes and the token shop for them.
function StreakCard({ streak, tokens, onBuyFreeze }) {
  const canBuy = tokens >= streak.freeze_price_tokens && streak.freezes < streak.max_freezes;

  return (
    <section className="card streak-card">
      <div className="progress-head">
        <h2>Passa</h2>
        <span className={`streak-pill${streak.current > 0 ? "" : " is-empty"}`}>
          <Flame size={16} aria-hidden="true" />
          {streak.current > 0 ? days(streak.current) : "Brak passy"}
        </span>
      </div>
      <p className="muted">
        Najdłuższa: <strong>{days(streak.best)}</strong>.{" "}
        {streak.active_today
          ? "Dzisiejszy dzień zaliczony."
          : "Złóż deklarację albo wykonaj misję, żeby zaliczyć dzień."}
      </p>
      <div className="freeze-row">
        <span>
          <Snowflake size={16} aria-hidden="true" /> Zamrożenia: {streak.freezes}/
          {streak.max_freezes}
        </span>
        <span className="muted">Masz {tokensLabel(tokens)}</span>
      </div>
      <button type="button" className="btn-secondary" disabled={!canBuy} onClick={onBuyFreeze}>
        Kup zamrożenie ({tokensLabel(streak.freeze_price_tokens)})
      </button>
    </section>
  );
}

export default StreakCard;
