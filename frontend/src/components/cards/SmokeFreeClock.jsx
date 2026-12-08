import { Link } from "react-router";
import SubstanceIcon from "../SubstanceIcon";
import { days, formatMoney, splitDuration, substanceType } from "../../services/format";
import { liveSubstanceStats, nextMilestone } from "../../services/stats";

const pad = (value) => String(value).padStart(2, "0");

// "1 gru 2026, 14:03:27": the exact instant the timer counts from.
function formatStart(iso) {
  return new Date(iso).toLocaleString("pl-PL", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

// Live abstinence timer for one substance, with its record and savings.
function SmokeFreeClock({ substance, now }) {
  const live = liveSubstanceStats(substance, now);
  const time = splitDuration(live.abstinenceSeconds);
  const record = splitDuration(live.recordSeconds);
  const startedAt = substance.stats.abstinence_started_at;
  const notStarted = Date.parse(startedAt) > now;
  const milestone = nextMilestone(live.abstinenceSeconds);

  return (
    <section
      className={`hero-card hero-${substance.type}`}
      aria-label={`Licznik: ${substance.name}`}
    >
      <span className="hero-title">
        <SubstanceIcon type={substance.type} />
        {substance.name} – bez używki
      </span>
      <strong className="timer">
        <span>{days(time.days)}</span>
        {pad(time.hours)}:{pad(time.minutes)}:{pad(time.seconds)}
      </strong>
      <small className="hero-note">
        {notStarted ? "Licznik ruszy " : "Od "}
        {formatStart(startedAt)}
      </small>

      {milestone ? (
        <div className="hero-milestone">
          <div className="hero-milestone-label">
            <span>Następny cel: {days(milestone.days)}</span>
            <span>{milestone.percent}%</span>
          </div>
          <div
            className="hero-bar"
            role="progressbar"
            aria-label={`Postęp do celu ${days(milestone.days)}`}
            aria-valuenow={milestone.percent}
            aria-valuemin={0}
            aria-valuemax={100}
          >
            <div style={{ width: `${milestone.percent}%` }} />
          </div>
        </div>
      ) : (
        <p className="hero-note">Wszystkie kamienie milowe zdobyte!</p>
      )}

      <dl className="hero-stats">
        <div>
          <dt>Rekord</dt>
          <dd>{days(record.days)}</dd>
        </div>
        <div>
          <dt>{substanceType(substance.type).avoided}</dt>
          <dd>{live.dosesAvoided}</dd>
        </div>
        <div>
          <dt>Zaoszczędzone</dt>
          <dd>{formatMoney(live.moneySaved)}</dd>
        </div>
      </dl>
      <Link className="hero-link" to={`/relapse/${substance.id}`}>
        Zgłoś wpadkę
      </Link>
    </section>
  );
}

export default SmokeFreeClock;
