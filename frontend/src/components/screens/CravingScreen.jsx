import { useState } from "react";
import GameMenu from "../games/GameMenu";
import GameRunner from "../games/GameRunner";
import RelapseForm from "../RelapseForm";
import TriggerPicker from "../TriggerPicker";
import { getGame } from "../../game-logic/registry";
import { startCraving, registerRelapse, surviveCraving } from "../../services/api";
import { days, splitDuration } from "../../services/format";

// The SOS flow:
//   rate     -> which substance, how strong (1-10), what triggered it
//   help     -> your reason for quitting + an exercise (or a game)
//   playing  -> one of the games
//   survived -> optional journal note, then +XP
//   relapsed -> trigger + reflection, registered as a relapse of this craving
function CravingScreen({ substances, run, onGameComplete, onDone }) {
  const [step, setStep] = useState("rate");
  const [substanceId, setSubstanceId] = useState(substances[0]?.id ?? null);
  const [intensity, setIntensity] = useState(6);
  const [trigger, setTrigger] = useState(null);
  const [session, setSession] = useState(null); // response of POST /cravings
  const [gameId, setGameId] = useState(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleStart(event) {
    event.preventDefault();
    setBusy(true);
    const result = await run(() => startCraving({ substance_id: substanceId, intensity, trigger }));
    setBusy(false);
    if (result) {
      setSession(result);
      setStep("help");
    }
  }

  async function handleSurvived(event) {
    event.preventDefault();
    setBusy(true);
    const result = await run(() => surviveCraving(session.craving.id, note.trim()), {
      success: "Głód pokonany. Brawo!",
    });
    if (result) onDone();
    else setBusy(false);
  }

  async function handleRelapse({ trigger: relapseTrigger, reflection }) {
    const result = await run(
      () =>
        registerRelapse(session.craving.substance_id, {
          craving_id: session.craving.id,
          trigger: relapseTrigger,
          reflection,
        }),
      { success: "Zapisane. Jutro jest nowy dzień." }
    );
    if (result) onDone();
    return result;
  }

  if (substances.length === 0) {
    return (
      <main className="game-screen">
        <section className="card craving-outcome">
          <h1>Najpierw dodaj używkę</h1>
          <button type="button" onClick={onDone}>
            Wróć
          </button>
        </section>
      </main>
    );
  }

  if (step === "playing") {
    return (
      <GameRunner
        game={getGame(gameId)}
        onComplete={onGameComplete}
        onBack={() => setStep("help")}
        doneLabel="Dalej"
      />
    );
  }

  if (step === "help") {
    const abstinence = splitDuration(session.abstinence_seconds);
    return (
      <main className="game-screen">
        <div className="craving-flow">
          <section className="card">
            <span className="card-label">Pamiętaj, dlaczego rzucasz</span>
            <h1 className="reason">„{session.reason}”</h1>
            {abstinence.days > 0 && (
              <p className="muted">Wytrzymujesz już {days(abstinence.days)}. Nie oddawaj tego.</p>
            )}
          </section>

          {session.exercise && (
            <section className="card">
              <span className="card-label">
                Ćwiczenie
                {session.exercise.duration_minutes ? ` · ${session.exercise.duration_minutes} min` : ""}
              </span>
              <h2>{session.exercise.title}</h2>
              <p>{session.exercise.description}</p>
            </section>
          )}

          <GameMenu
            onSelect={(id) => {
              setGameId(id);
              setStep("playing");
            }}
          />

          <section className="card">
            <h2>Jak poszło?</h2>
            <button type="button" onClick={() => setStep("survived")}>
              Głód minął
            </button>
            <button type="button" className="btn-secondary" onClick={() => setStep("relapsed")}>
              Nie udało się – zgłoś wpadkę
            </button>
          </section>
        </div>
      </main>
    );
  }

  if (step === "survived") {
    return (
      <main className="game-screen">
        <form className="card craving-outcome" onSubmit={handleSurvived}>
          <h1>Udało się!</h1>
          <p className="muted">Zapisz, co pomogło – notatka trafi do Twojego prywatnego dziennika.</p>
          <div className="field">
            <label htmlFor="craving-note">Notatka (opcjonalnie)</label>
            <textarea
              id="craving-note"
              rows={3}
              maxLength={2000}
              value={note}
              onChange={(event) => setNote(event.target.value)}
            />
          </div>
          <button type="submit" disabled={busy}>
            {busy ? "Zapisywanie…" : "Zapisz (+15 XP)"}
          </button>
        </form>
      </main>
    );
  }

  if (step === "relapsed") {
    return (
      <main className="game-screen">
        <section className="card craving-outcome">
          <h1>Zdarza się</h1>
          <RelapseForm
            initialTrigger={session.craving.trigger}
            onSubmit={handleRelapse}
            onCancel={() => setStep("help")}
          />
        </section>
      </main>
    );
  }

  return (
    <main className="game-screen">
      <form className="card craving-outcome" onSubmit={handleStart}>
        <h1>Przetrwaj to</h1>
        <p className="muted">Głód narasta, a potem mija. Najczęściej w kilka minut.</p>

        {substances.length > 1 && (
          <div className="field">
            <label htmlFor="sos-substance">Na co masz ochotę?</label>
            <select
              id="sos-substance"
              value={substanceId}
              onChange={(event) => setSubstanceId(Number(event.target.value))}
            >
              {substances.map((substance) => (
                <option key={substance.id} value={substance.id}>
                  {substance.name}
                </option>
              ))}
            </select>
          </div>
        )}

        <div className="field">
          <label htmlFor="sos-intensity">
            Jak silna jest ochota? <strong>{intensity}/10</strong>
          </label>
          <input
            id="sos-intensity"
            type="range"
            min="1"
            max="10"
            value={intensity}
            onChange={(event) => setIntensity(Number(event.target.value))}
          />
        </div>

        <TriggerPicker value={trigger} onChange={setTrigger} legend="Co ją wywołało?" />

        <button type="submit" className="btn-lg" disabled={busy}>
          {busy ? "Chwileczkę…" : "Pomóż mi"}
        </button>
        <button type="button" className="btn-secondary" onClick={onDone}>
          Anuluj
        </button>
      </form>
    </main>
  );
}

export default CravingScreen;
