import { Award, Lock } from "lucide-react";
import { Link } from "react-router";

// The most recently earned badges; the full catalogue lives on /badges.
function BadgeCard({ badges }) {
  return (
    <section className="card badge-card">
      <h2>Odznaki</h2>

      {badges.length === 0 ? (
        <div className="badge-current">
          <span className="badge-icon badge-icon-lg">
            <Lock size={28} aria-hidden="true" />
          </span>
          <p className="muted">Pierwsza odznaka po dobie bez używki.</p>
        </div>
      ) : (
        <ul className="badge-list">
          {badges.map((badge) => (
            <li key={`${badge.code}-${badge.substance_id ?? "all"}`}>
              <span className="badge-icon is-earned">
                <Award size={20} aria-hidden="true" />
              </span>
              <div>
                <strong>{badge.name}</strong>
                <small className="muted">{badge.description}</small>
              </div>
            </li>
          ))}
        </ul>
      )}

      <Link to="/badges">Zobacz wszystkie odznaki</Link>
    </section>
  );
}

export default BadgeCard;
