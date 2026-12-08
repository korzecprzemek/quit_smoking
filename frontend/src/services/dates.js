// Local calendar day as "YYYY-MM-DD".
// Not toISOString(): that is UTC, so just after local midnight it can still
// return yesterday (or tomorrow).
export function toDayString(date = new Date()) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

// Local date and time as "YYYY-MM-DDTHH:mm:ss", the format <input type="datetime-local"
// step="1"> uses for its value. Seconds matter: the abstinence timer starts at exactly
// this instant.
export function toInputDateTime(date = new Date()) {
  const pad = (value) => String(value).padStart(2, "0");
  const time = `${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
  return `${toDayString(date)}T${time}`;
}

// "2026-11-24T08:00:15" (local, from datetime-local) -> ISO with timezone, as the API requires.
export function localInputToIso(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date.toISOString();
}

export function deviceTimezone() {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || "Europe/Warsaw";
  } catch {
    return "Europe/Warsaw";
  }
}
