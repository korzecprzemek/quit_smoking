import { useState } from "react";
import TriggerPicker from "./TriggerPicker";

// What happened and a short reflection (rewarded with XP by the API).
function RelapseForm({ initialTrigger = null, onSubmit, onCancel, submitLabel = "Zapisz wpadkę" }) {
  const [trigger, setTrigger] = useState(initialTrigger);
  const [reflection, setReflection] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setBusy(true);
    const ok = await onSubmit({ trigger, reflection: reflection.trim() || null });
    if (!ok) setBusy(false);
  }

  return (
    <form className="relapse-form" onSubmit={handleSubmit}>
      <p className="muted">
        Wpadka zeruje tylko licznik tej używki. Rekord, poziom, odznaki, oszczędności i passa
        zostają.
      </p>
      <TriggerPicker value={trigger} onChange={setTrigger} legend="Co było wyzwalaczem?" />
      <div className="field">
        <label htmlFor="relapse-reflection">Krótka refleksja (+5 XP)</label>
        <textarea
          id="relapse-reflection"
          rows={3}
          maxLength={1000}
          placeholder="Co się stało? Co zrobisz inaczej następnym razem?"
          value={reflection}
          onChange={(event) => setReflection(event.target.value)}
        />
      </div>
      <button type="submit" disabled={busy}>
        {busy ? "Zapisywanie…" : submitLabel}
      </button>
      {onCancel && (
        <button type="button" className="btn-secondary" onClick={onCancel}>
          Anuluj
        </button>
      )}
    </form>
  );
}

export default RelapseForm;
