import { TRIGGERS } from "../services/format";

// Single choice of a trigger as chips; clicking the selected one clears it.
function TriggerPicker({ value, onChange, legend }) {
  return (
    <fieldset className="field">
      <legend className="card-label">{legend}</legend>
      <div className="chips">
        {TRIGGERS.map((trigger) => (
          <button
            key={trigger.value}
            type="button"
            className={`chip${value === trigger.value ? " is-selected" : ""}`}
            aria-pressed={value === trigger.value}
            onClick={() => onChange(value === trigger.value ? null : trigger.value)}
          >
            {trigger.label}
          </button>
        ))}
      </div>
    </fieldset>
  );
}

export default TriggerPicker;
