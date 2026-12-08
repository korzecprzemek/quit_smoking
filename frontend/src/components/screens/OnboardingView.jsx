import { useState } from "react";
import SubstanceFields from "../SubstanceFields";
import { deviceTimezone } from "../../services/dates";
import { SUBSTANCE_TYPES } from "../../services/format";
import { emptySubstanceFields, substancePayload } from "../../services/substanceForm";

// First-run setup: which substances, the details of each, notification time
// and an optional savings goal. Everything is sent in one request.
function OnboardingView({ user, onSubmit, onLogout }) {
  const [selected, setSelected] = useState(["cigarettes"]);
  const [fieldsByType, setFieldsByType] = useState(() => ({
    cigarettes: emptySubstanceFields("cigarettes"),
  }));
  const [displayName, setDisplayName] = useState(user.display_name ?? "");
  const [notificationTime, setNotificationTime] = useState("20:00");
  const [goalEnabled, setGoalEnabled] = useState(true);
  const [goalName, setGoalName] = useState("");
  const [goalAmount, setGoalAmount] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  function toggleType(type) {
    setSelected((current) =>
      current.includes(type) ? current.filter((t) => t !== type) : [...current, type]
    );
    setFieldsByType((current) =>
      current[type] ? current : { ...current, [type]: emptySubstanceFields(type) }
    );
  }

  function updateFields(type, changes) {
    setFieldsByType((current) => ({ ...current, [type]: { ...current[type], ...changes } }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (selected.length === 0) {
      setError("Wybierz przynajmniej jedną używkę.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onSubmit({
        substances: selected.map((type) => substancePayload(type, fieldsByType[type])),
        notification_time: notificationTime || null,
        timezone: deviceTimezone(),
        display_name: displayName.trim() || null,
        savings_goal:
          goalEnabled && goalName.trim() && Number(goalAmount) > 0
            ? { name: goalName.trim(), target_amount: Number(goalAmount) }
            : null,
      });
    } catch (submitError) {
      setError(submitError.message);
      setBusy(false);
    }
  }

  // Keep the order of SUBSTANCE_TYPES, not the order of clicks.
  const orderedSelection = SUBSTANCE_TYPES.filter((type) => selected.includes(type.value));

  return (
    <main className="onboarding">
      <div>
        <h1>Witaj w Puffless</h1>
        <p className="subtitle">Ustawmy Twój start. Wszystko zmienisz później w ustawieniach.</p>
      </div>

      <form className="card onboarding-card onboarding-wide" onSubmit={handleSubmit}>
        <fieldset className="field">
          <legend className="card-label">Z czym kończysz?</legend>
          <div className="chips">
            {SUBSTANCE_TYPES.map((type) => (
              <button
                key={type.value}
                type="button"
                className={`chip${selected.includes(type.value) ? " is-selected" : ""}`}
                aria-pressed={selected.includes(type.value)}
                onClick={() => toggleType(type.value)}
              >
                {type.label}
              </button>
            ))}
          </div>
        </fieldset>

        {orderedSelection.map((type) => (
          <section key={type.value} className="form-section">
            <h2>{type.label}</h2>
            <SubstanceFields
              type={type.value}
              idPrefix={`ob-${type.value}`}
              fields={fieldsByType[type.value]}
              onChange={(changes) => updateFields(type.value, changes)}
            />
          </section>
        ))}

        <section className="form-section">
          <h2>Cel oszczędnościowy</h2>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={goalEnabled}
              onChange={(event) => setGoalEnabled(event.target.checked)}
            />
            Chcę odkładać na konkretny cel
          </label>
          {goalEnabled && (
            <div className="field-row">
              <div className="field">
                <label htmlFor="ob-goal-name">Na co?</label>
                <input
                  id="ob-goal-name"
                  maxLength={120}
                  placeholder="np. Słuchawki"
                  required
                  value={goalName}
                  onChange={(event) => setGoalName(event.target.value)}
                />
              </div>
              <div className="field">
                <label htmlFor="ob-goal-amount">Kwota (zł)</label>
                <input
                  id="ob-goal-amount"
                  type="number"
                  inputMode="decimal"
                  min="1"
                  step="0.01"
                  required
                  value={goalAmount}
                  onChange={(event) => setGoalAmount(event.target.value)}
                />
              </div>
            </div>
          )}
        </section>

        <section className="form-section">
          <h2>O Tobie</h2>
          <div className="field-row">
            <div className="field">
              <label htmlFor="ob-name">Jak się do Ciebie zwracać?</label>
              <input
                id="ob-name"
                maxLength={80}
                value={displayName}
                onChange={(event) => setDisplayName(event.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="ob-notify">Przypomnienie o</label>
              <input
                id="ob-notify"
                type="time"
                value={notificationTime}
                onChange={(event) => setNotificationTime(event.target.value)}
              />
            </div>
          </div>
          <small className="muted">
            Datę rzucenia możesz ustawić też w przyszłości – licznik ruszy wtedy sam.
          </small>
        </section>

        {error && (
          <p className="form-error" role="alert">
            {error}
          </p>
        )}

        <button type="submit" className="btn-lg" disabled={busy}>
          {busy ? "Zapisywanie…" : "Zaczynamy"}
        </button>
        <button type="button" className="btn-secondary" onClick={onLogout}>
          Wyloguj
        </button>
      </form>
    </main>
  );
}

export default OnboardingView;
