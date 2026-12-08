import { describe, expect, it } from "vitest";
import { emptySubstanceFields, substancePayload, unitPriceOf } from "./substanceForm";

describe("substancePayload", () => {
  it("converts pack price to the price of one cigarette", () => {
    const fields = {
      ...emptySubstanceFields("cigarettes", new Date(2026, 10, 24, 8, 0, 15)),
      quitNow: false,
      packPrice: "25",
      packSize: "20",
      dailyUse: "15",
      reason: "  Zdrowie ",
    };
    const payload = substancePayload("cigarettes", fields);
    expect(payload).toMatchObject({
      type: "cigarettes",
      name: null,
      daily_use: 15,
      unit_price: 1.25,
      reason: "Zdrowie",
    });
    // local 08:00:15 sent as an absolute instant with timezone, seconds included
    expect(new Date(payload.quit_at).getTime()).toBe(new Date(2026, 10, 24, 8, 0, 15).getTime());
    expect(payload.quit_at.endsWith("Z")).toBe(true);
  });

  it("quitting now sends the exact moment of submitting", () => {
    const fields = { ...emptySubstanceFields("vape", new Date(2026, 10, 24, 8, 0)), reason: "x" };
    expect(fields.quitNow).toBe(true);
    const submittedAt = new Date(2026, 10, 24, 8, 7, 42, 500);
    expect(substancePayload("vape", fields, submittedAt).quit_at).toBe(submittedAt.toISOString());
  });

  it("uses the unit price for other substances", () => {
    const fields = { ...emptySubstanceFields("alcohol"), unitPrice: "9.5", name: "Piwo", reason: "x" };
    expect(substancePayload("alcohol", fields)).toMatchObject({ unit_price: 9.5, name: "Piwo" });
  });

  it("does not divide by zero", () => {
    expect(unitPriceOf("cigarettes", { packPrice: "20", packSize: "0" })).toBe(0);
  });
});
