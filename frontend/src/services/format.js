// Display helpers and Polish labels for values coming from the API.

const money = new Intl.NumberFormat("pl-PL", { style: "currency", currency: "PLN" });

export function formatMoney(amount) {
  return money.format(Number.isFinite(amount) ? amount : 0);
}

export function splitDuration(totalSeconds) {
  const seconds = Math.max(0, Math.floor(totalSeconds || 0));
  return {
    days: Math.floor(seconds / 86400),
    hours: Math.floor((seconds % 86400) / 3600),
    minutes: Math.floor((seconds % 3600) / 60),
    seconds: seconds % 60,
  };
}

// Polish has three plural forms: 1 dzień, 2-4 dni, 5+ dni (for "dzień" the
// last two are equal, but not for e.g. "żeton": 1 żeton, 2 żetony, 5 żetonów).
export function plural(count, one, few, many) {
  const n = Math.abs(count);
  if (n === 1) return one;
  const lastTwo = n % 100;
  const last = n % 10;
  if (last >= 2 && last <= 4 && !(lastTwo >= 12 && lastTwo <= 14)) return few;
  return many;
}

export const days = (n) => `${n} ${plural(n, "dzień", "dni", "dni")}`;
export const tokens = (n) => `${n} ${plural(n, "żeton", "żetony", "żetonów")}`;

export function formatDateTime(iso) {
  return new Date(iso).toLocaleString("pl-PL", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatDate(isoDay) {
  // "2026-11-23" -> local date without the UTC shift of new Date("2026-11-23")
  const [y, m, d] = isoDay.split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString("pl-PL", { day: "numeric", month: "long" });
}

export const SUBSTANCE_TYPES = [
  { value: "cigarettes", label: "Papierosy", dose: "papierosów dziennie", avoided: "Niezapalone papierosy" },
  { value: "vape", label: "Vape", dose: "sesji dziennie", avoided: "Pominięte sesje" },
  { value: "snus", label: "Snus", dose: "saszetek dziennie", avoided: "Pominięte saszetki" },
  { value: "alcohol", label: "Alkohol", dose: "drinków dziennie", avoided: "Niewypite drinki" },
  { value: "other", label: "Inne", dose: "dawek dziennie", avoided: "Pominięte dawki" },
];

export function substanceType(value) {
  return SUBSTANCE_TYPES.find((type) => type.value === value) ?? SUBSTANCE_TYPES.at(-1);
}

export const TRIGGERS = [
  { value: "stress", label: "Stres" },
  { value: "boredom", label: "Nuda" },
  { value: "social", label: "Towarzystwo" },
  { value: "alcohol", label: "Alkohol" },
  { value: "coffee", label: "Kawa" },
  { value: "after_meal", label: "Po jedzeniu" },
  { value: "emotions", label: "Emocje" },
  { value: "work_break", label: "Przerwa w pracy" },
  { value: "habit", label: "Nawyk" },
  { value: "other", label: "Inne" },
];

export function triggerLabel(value) {
  return TRIGGERS.find((trigger) => trigger.value === value)?.label ?? "—";
}

// What a reward from the API means in a few short lines for a toast.
export function rewardMessages(reward) {
  if (!reward) return [];
  const lines = [];
  if (reward.xp_awarded > 0) lines.push(`+${reward.xp_awarded} XP`);
  if (reward.tokens_awarded > 0) lines.push(`+${tokens(reward.tokens_awarded)}`);
  if (reward.leveled_up) lines.push(`Nowy poziom: ${reward.level.level}!`);
  for (const badge of reward.new_badges ?? []) lines.push(`Odznaka: ${badge.name}`);
  return lines;
}
