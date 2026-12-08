// Form state <-> API payload for one substance. Inputs keep strings while the
// user types; numbers are parsed once, on submit.
import { localInputToIso, toInputDateTime } from "./dates";

const DEFAULTS = {
  cigarettes: { dailyUse: "15", packPrice: "20", packSize: "20" },
  vape: { dailyUse: "10", unitPrice: "1" },
  snus: { dailyUse: "8", unitPrice: "1.5" },
  alcohol: { dailyUse: "2", unitPrice: "8" },
  other: { dailyUse: "1", unitPrice: "5" },
};

export function emptySubstanceFields(type, now = new Date()) {
  return {
    name: "",
    // "Quitting right now": the moment the form is submitted is sent, so the
    // timer starts at that very second. Otherwise quitAt (with seconds) is used.
    quitNow: true,
    quitAt: toInputDateTime(now),
    reason: "",
    dailyUse: "",
    unitPrice: "",
    packPrice: "",
    packSize: "",
    ...DEFAULTS[type],
  };
}

// Cigarettes are priced per pack in the form (that's what people know);
// the API wants the price of a single dose.
export function unitPriceOf(type, fields) {
  if (type === "cigarettes") {
    const size = Number(fields.packSize);
    return size > 0 ? Math.round((Number(fields.packPrice) / size) * 10000) / 10000 : 0;
  }
  return Number(fields.unitPrice);
}

export function substancePayload(type, fields, now = new Date()) {
  return {
    type,
    name: fields.name.trim() || null,
    quit_at: fields.quitNow ? now.toISOString() : localInputToIso(fields.quitAt),
    daily_use: Number(fields.dailyUse),
    unit_price: unitPriceOf(type, fields),
    reason: fields.reason.trim(),
  };
}
