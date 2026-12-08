import { Bell, LogOut, Palette, Pencil, PiggyBank, Plus, ShieldCheck, UserRound } from "lucide-react";
import { useState } from "react";
import PasskeySettings from "../PasskeySettings";
import PageHeader from "../PageHeader";
import SubstanceFields from "../SubstanceFields";
import SubstanceIcon from "../SubstanceIcon";
import * as api from "../../services/api";
import { deviceTimezone, toDayString } from "../../services/dates";
import { SUBSTANCE_TYPES, formatDate, formatMoney, substanceType } from "../../services/format";
import { emptySubstanceFields, substancePayload } from "../../services/substanceForm";
import { THEMES } from "../../services/theme";

// Layout: what changes most often first (substances, goal), then reminders and
// profile, looks, and the account at the bottom. Lists show a one-line summary;
// a form opens only for the item being edited, so the page stays short.

function SectionHead({ icon: Icon, title, hint }) {
  return (
    <div className="settings-head">
      <h2>
        <Icon size={20} aria-hidden="true" />
        {title}
      </h2>
      {hint && <p className="muted">{hint}</p>}
    </div>
  );
}

const number = (value) => Number(value).toLocaleString("pl-PL", { maximumFractionDigits: 2 });

// "15 papierosów dziennie · 18,75 zł/dzień" and "Rzucone 28 listopada"
function substanceSummary(substance) {
  const perDay = formatMoney(substance.daily_use * substance.unit_price);
  const since = formatDate(toDayString(new Date(substance.quit_at)));
  return [
    `${number(substance.daily_use)} ${substanceType(substance.type).dose} · ${perDay}/dzień`,
    `Rzucone ${since}`,
  ];
}

/* ---------- Substances ---------- */

function SubstanceEditor({ substance, run, onClose }) {
  const [name, setName] = useState(substance.name);
  const [dailyUse, setDailyUse] = useState(String(substance.daily_use));
  const [unitPrice, setUnitPrice] = useState(String(substance.unit_price));
  const [reason, setReason] = useState(substance.reason);
  const [busy, setBusy] = useState(false);

  const changed =
    name.trim() !== substance.name ||
    Number(dailyUse) !== substance.daily_use ||
    Number(unitPrice) !== substance.unit_price ||
    reason.trim() !== substance.reason;

  async function handleSubmit(event) {
    event.preventDefault();
    setBusy(true);
    const ok = await run(
      () =>
        api.updateSubstance(substance.id, {
          name: name.trim(),
          daily_use: Number(dailyUse),
          unit_price: Number(unitPrice),
          reason: reason.trim(),
        }),
      { success: `Zapisano: ${name.trim()}` }
    );
    setBusy(false);
    if (ok) onClose();
  }

  function handleDelete() {
    const ok = window.confirm(
      `Usunąć „${substance.name}” razem z historią wpadek i odznakami czasowymi? Tego nie da się cofnąć.`
    );
    if (ok) run(() => api.deleteSubstance(substance.id), { success: "Usunięto używkę" });
  }

  const id = (field) => `sub-${substance.id}-${field}`;
  return (
    <form className="settings-editor" onSubmit={handleSubmit}>
      <div className="field-row">
        <div className="field">
          <label htmlFor={id("name")}>Nazwa</label>
          <input
            id={id("name")}
            required
            maxLength={80}
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor={id("daily")}>Dawek dziennie</label>
          <input
            id={id("daily")}
            type="number"
            inputMode="decimal"
            min="0.1"
            step="any"
            required
            value={dailyUse}
            onChange={(event) => setDailyUse(event.target.value)}
          />
        </div>
      </div>
      <div className="field">
        <label htmlFor={id("price")}>Cena jednej dawki (zł)</label>
        <input
          id={id("price")}
          type="number"
          inputMode="decimal"
          min="0"
          step="0.0001"
          required
          value={unitPrice}
          onChange={(event) => setUnitPrice(event.target.value)}
        />
        <small className="muted">
          To {formatMoney(Number(dailyUse) * Number(unitPrice))} dziennie.
        </small>
      </div>
      <div className="field">
        <label htmlFor={id("reason")}>Powód rzucenia</label>
        <textarea
          id={id("reason")}
          rows={2}
          required
          maxLength={500}
          value={reason}
          onChange={(event) => setReason(event.target.value)}
        />
      </div>
      <div className="form-actions">
        <button type="submit" className="btn-small" disabled={!changed || busy}>
          {busy ? "Zapisywanie…" : "Zapisz zmiany"}
        </button>
        <button type="button" className="btn-small btn-secondary" onClick={onClose}>
          Anuluj
        </button>
        <span className="spacer" />
        <button type="button" className="link-button link-danger" onClick={handleDelete}>
          Usuń używkę
        </button>
      </div>
    </form>
  );
}

function AddSubstance({ run, onClose }) {
  const [type, setType] = useState(null);
  const [fields, setFields] = useState(null);

  function choose(value) {
    setType(value);
    setFields(emptySubstanceFields(value));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const ok = await run(() => api.createSubstance(substancePayload(type, fields)), {
      success: "Dodano używkę",
    });
    if (ok) onClose();
  }

  return (
    <div className="settings-item is-open">
      <div className="settings-editor">
        <span className="card-label">Co chcesz rzucić?</span>
        <div className="chips">
          {SUBSTANCE_TYPES.map((option) => (
            <button
              key={option.value}
              type="button"
              className={`chip${type === option.value ? " is-selected" : ""}`}
              aria-pressed={type === option.value}
              onClick={() => choose(option.value)}
            >
              {option.label}
            </button>
          ))}
        </div>
        {type && (
          <form onSubmit={handleSubmit} className="substance-fields">
            <SubstanceFields
              type={type}
              idPrefix="new-substance"
              fields={fields}
              onChange={(changes) => setFields((current) => ({ ...current, ...changes }))}
            />
            <div className="form-actions">
              <button type="submit" className="btn-small">
                Dodaj
              </button>
              <button type="button" className="btn-small btn-secondary" onClick={onClose}>
                Anuluj
              </button>
            </div>
          </form>
        )}
        {!type && (
          <div className="form-actions">
            <button type="button" className="btn-small btn-secondary" onClick={onClose}>
              Anuluj
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

function SubstancesSection({ substances, run }) {
  // Only one thing is edited at a time: a substance id, "new", or null.
  const [editing, setEditing] = useState(null);
  const close = () => setEditing(null);

  return (
    <section className="card settings-section">
      <SectionHead
        icon={ShieldCheck}
        title="Używki"
        hint="Zużycie i cena dawki to podstawa wyliczeń oszczędności."
      />
      <ul className="settings-list">
        {substances.map((substance) => {
          const open = editing === substance.id;
          return (
            <li key={substance.id} className={`settings-item${open ? " is-open" : ""}`}>
              <div className="settings-row">
                <span className={`type-icon type-${substance.type}`}>
                  <SubstanceIcon type={substance.type} />
                </span>
                <div className="settings-row-text">
                  <strong>{substance.name}</strong>
                  {substanceSummary(substance).map((line) => (
                    <small key={line}>{line}</small>
                  ))}
                </div>
                {!open && (
                  <button
                    type="button"
                    className="btn-small btn-secondary"
                    aria-label={`Edytuj: ${substance.name}`}
                    onClick={() => setEditing(substance.id)}
                  >
                    <Pencil size={16} aria-hidden="true" />
                    <span className="hide-narrow">Edytuj</span>
                  </button>
                )}
              </div>
              {open && <SubstanceEditor substance={substance} run={run} onClose={close} />}
            </li>
          );
        })}
      </ul>
      {editing === "new" ? (
        <AddSubstance run={run} onClose={close} />
      ) : (
        <button type="button" className="add-button" onClick={() => setEditing("new")}>
          <Plus size={18} aria-hidden="true" />
          Dodaj używkę
        </button>
      )}
    </section>
  );
}

/* ---------- Savings goal ---------- */

function GoalForm({ goal, run, onClose }) {
  const [name, setName] = useState(goal?.name ?? "");
  const [amount, setAmount] = useState(goal ? String(goal.target_amount) : "");

  async function handleSubmit(event) {
    event.preventDefault();
    const ok = await run(
      () => api.saveGoal({ name: name.trim(), target_amount: Number(amount) }),
      { success: "Zapisano cel" }
    );
    if (ok) onClose();
  }

  return (
    <form className="settings-editor" onSubmit={handleSubmit}>
      <div className="field-row">
        <div className="field">
          <label htmlFor="goal-name">Na co oszczędzasz?</label>
          <input
            id="goal-name"
            required
            maxLength={120}
            placeholder="np. Słuchawki"
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="goal-amount">Kwota (zł)</label>
          <input
            id="goal-amount"
            type="number"
            inputMode="decimal"
            min="1"
            step="0.01"
            required
            value={amount}
            onChange={(event) => setAmount(event.target.value)}
          />
        </div>
      </div>
      <small className="muted">Postęp liczy się od chwili zapisania celu.</small>
      <div className="form-actions">
        <button type="submit" className="btn-small">
          Zapisz cel
        </button>
        <button type="button" className="btn-small btn-secondary" onClick={onClose}>
          Anuluj
        </button>
      </div>
    </form>
  );
}

function GoalSection({ goal, run }) {
  const [editing, setEditing] = useState(false);
  // An achieved goal is history: the form then starts a new one.
  const open = goal && !goal.achieved ? goal : null;

  function handleDelete() {
    if (window.confirm(`Usunąć cel „${goal.name}”?`)) {
      run(api.deleteGoal, { success: "Usunięto cel" });
    }
  }

  return (
    <section className="card settings-section">
      <SectionHead icon={PiggyBank} title="Cel oszczędnościowy" />
      <div className={`settings-item${editing ? " is-open" : ""}`}>
        {open && (
          <div className="settings-goal">
            <div className="settings-row-text">
              <strong>{open.name}</strong>
              <small>
                {formatMoney(open.saved_amount)} z {formatMoney(open.target_amount)} ·{" "}
                {Math.floor(open.progress_percent)}%
              </small>
            </div>
            <div
              className="goal-bar"
              role="progressbar"
              aria-label={`Postęp celu ${open.name}`}
              aria-valuenow={Math.floor(open.progress_percent)}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <div style={{ width: `${open.progress_percent}%` }} />
            </div>
          </div>
        )}
        {!open && !editing && (
          <p className="settings-empty muted">
            {goal?.achieved
              ? `Cel „${goal.name}” osiągnięty! Ustaw kolejny.`
              : "Nie masz jeszcze celu. Wybierz coś, na co odłożysz zaoszczędzone pieniądze."}
          </p>
        )}
        {editing ? (
          <GoalForm goal={open} run={run} onClose={() => setEditing(false)} />
        ) : (
          <div className="form-actions settings-actions">
            <button type="button" className="btn-small btn-secondary" onClick={() => setEditing(true)}>
              {open ? "Zmień cel" : "Ustaw cel"}
            </button>
            {goal && (
              <>
                <span className="spacer" />
                <button type="button" className="link-button link-danger" onClick={handleDelete}>
                  Usuń cel
                </button>
              </>
            )}
          </div>
        )}
      </div>
    </section>
  );
}

/* ---------- Reminders and profile ---------- */

function timezoneOptions(current) {
  let zones;
  try {
    zones = Intl.supportedValuesOf("timeZone");
  } catch {
    zones = []; // very old browser: only the saved zone is offered
  }
  return zones.includes(current) ? zones : [current, ...zones];
}

function ProfileSection({ user, run }) {
  const [displayName, setDisplayName] = useState(user.display_name ?? "");
  const [notificationTime, setNotificationTime] = useState(
    user.notification_time?.slice(0, 5) ?? ""
  );
  const [timezone, setTimezone] = useState(user.timezone);
  const [busy, setBusy] = useState(false);

  const changed =
    displayName.trim() !== (user.display_name ?? "") ||
    notificationTime !== (user.notification_time?.slice(0, 5) ?? "") ||
    timezone !== user.timezone;

  async function handleSubmit(event) {
    event.preventDefault();
    setBusy(true);
    await run(
      () =>
        api.updateMe({
          display_name: displayName.trim() || null,
          notification_time: notificationTime || null,
          timezone,
        }),
      { success: "Zapisano" }
    );
    setBusy(false);
  }

  return (
    <form className="card settings-section" onSubmit={handleSubmit}>
      <SectionHead icon={Bell} title="Przypomnienia i profil" />
      <div className="field-row">
        <div className="field">
          <label htmlFor="set-name">Imię lub pseudonim</label>
          <input
            id="set-name"
            maxLength={80}
            value={displayName}
            onChange={(event) => setDisplayName(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="set-notify">Codzienne przypomnienie</label>
          <input
            id="set-notify"
            type="time"
            value={notificationTime}
            onChange={(event) => setNotificationTime(event.target.value)}
          />
        </div>
      </div>
      <div className="field">
        <label htmlFor="set-tz">Strefa czasowa</label>
        <select id="set-tz" value={timezone} onChange={(event) => setTimezone(event.target.value)}>
          {timezoneOptions(timezone).map((zone) => (
            <option key={zone} value={zone}>
              {zone.replaceAll("_", " ")}
            </option>
          ))}
        </select>
        <small className="muted">
          Od niej zależy, kiedy zaczyna się nowy dzień (passa, misje, limity XP).
        </small>
        {timezone !== deviceTimezone() && (
          <button type="button" className="link-button" onClick={() => setTimezone(deviceTimezone())}>
            Użyj strefy tego urządzenia ({deviceTimezone()})
          </button>
        )}
      </div>
      <div className="form-actions">
        <button type="submit" className="btn-small" disabled={!changed || busy}>
          {busy ? "Zapisywanie…" : "Zapisz zmiany"}
        </button>
      </div>
    </form>
  );
}

/* ---------- Page ---------- */

function SettingsView({ user, dashboard, theme, run, onThemeChange, onLogout }) {
  return (
    <main className="App">
      <div className="page">
        <PageHeader title="Ustawienia" />

        <PasskeySettings />

        <SubstancesSection substances={dashboard.substances} run={run} />

        <GoalSection
          key={dashboard.goal ? `${dashboard.goal.id}-${dashboard.goal.achieved}` : "none"}
          goal={dashboard.goal}
          run={run}
        />

        <ProfileSection
          key={`${user.display_name}-${user.notification_time}-${user.timezone}`}
          user={user}
          run={run}
        />

        <section className="card settings-section">
          <SectionHead icon={Palette} title="Wygląd" />
          <div className="segmented" role="group" aria-label="Motyw">
            {THEMES.map((option) => (
              <button
                key={option.value}
                type="button"
                className={theme === option.value ? "" : "btn-secondary"}
                aria-pressed={theme === option.value}
                onClick={() => onThemeChange(option.value)}
              >
                {option.label}
              </button>
            ))}
          </div>
        </section>

        <section className="card settings-section">
          <SectionHead icon={UserRound} title="Konto" />
          <div className="settings-row settings-account">
            <div className="settings-row-text">
              <small>Zalogowano jako</small>
              <strong>{user.email}</strong>
            </div>
            <button type="button" className="btn-small btn-secondary" onClick={onLogout}>
              <LogOut size={16} aria-hidden="true" />
              Wyloguj
            </button>
          </div>
        </section>
      </div>
    </main>
  );
}

export default SettingsView;
