import { substanceType } from "../services/format";

// The inputs describing one substance (onboarding and "add substance").
// Controlled: `fields` in, `onChange(changes)` out. `idPrefix` keeps the
// label/input ids unique when several of these are on one page.
function SubstanceFields({ type, fields, onChange, idPrefix }) {
  const info = substanceType(type);
  const id = (name) => `${idPrefix}-${name}`;
  const input = (name) => ({
    id: id(name),
    value: fields[name],
    onChange: (event) => onChange({ [name]: event.target.value }),
  });

  return (
    <div className="substance-fields">
      <label className="checkbox">
        <input
          type="checkbox"
          checked={fields.quitNow}
          onChange={(event) => onChange({ quitNow: event.target.checked })}
        />
        Rzucam teraz – licznik ruszy od tej sekundy
      </label>
      {!fields.quitNow && (
        <div className="field">
          <label htmlFor={id("quitAt")}>Data i godzina rzucenia (z sekundami)</label>
          <input type="datetime-local" step="1" required {...input("quitAt")} />
        </div>
      )}

      <div className="field">
        <label htmlFor={id("dailyUse")}>Ile {info.dose}?</label>
        <input
          type="number"
          inputMode="decimal"
          required
          min="0.1"
          step="any"
          {...input("dailyUse")}
        />
      </div>

      {type === "cigarettes" ? (
        <div className="field-row">
          <div className="field">
            <label htmlFor={id("packPrice")}>Cena paczki (zł)</label>
            <input
              type="number"
              inputMode="decimal"
              required
              min="0"
              step="0.01"
              {...input("packPrice")}
            />
          </div>
          <div className="field">
            <label htmlFor={id("packSize")}>Sztuk w paczce</label>
            <input type="number" inputMode="numeric" required min="1" step="1" {...input("packSize")} />
          </div>
        </div>
      ) : (
        <div className="field">
          <label htmlFor={id("unitPrice")}>Cena jednej dawki (zł)</label>
          <input
            type="number"
            inputMode="decimal"
            required
            min="0"
            step="0.01"
            {...input("unitPrice")}
          />
        </div>
      )}

      <div className="field">
        <label htmlFor={id("reason")}>Dlaczego rzucasz?</label>
        <textarea
          required
          maxLength={500}
          rows={2}
          placeholder="np. Chcę biegać bez zadyszki"
          {...input("reason")}
        />
      </div>

      <div className="field">
        <label htmlFor={id("name")}>Własna nazwa (opcjonalnie)</label>
        <input maxLength={80} placeholder={info.label} {...input("name")} />
      </div>
    </div>
  );
}

export default SubstanceFields;
