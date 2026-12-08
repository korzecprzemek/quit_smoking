import { describe, expect, it } from "vitest";
import { days, plural, rewardMessages, splitDuration, tokens, triggerLabel } from "./format";

describe("plural", () => {
  it("follows Polish plural rules", () => {
    const form = (n) => plural(n, "żeton", "żetony", "żetonów");
    expect([1, 2, 4, 5, 12, 14, 22, 25, 101].map(form)).toEqual([
      "żeton", "żetony", "żetony", "żetonów", "żetonów", "żetonów", "żetony", "żetonów", "żetonów",
    ]);
    expect(days(1)).toBe("1 dzień");
    expect(days(3)).toBe("3 dni");
    expect(tokens(30)).toBe("30 żetonów");
  });
});

describe("splitDuration", () => {
  it("splits seconds into days, hours, minutes and seconds", () => {
    expect(splitDuration(2 * 86400 + 3 * 3600 + 4 * 60 + 5)).toEqual({
      days: 2, hours: 3, minutes: 4, seconds: 5,
    });
    expect(splitDuration(-5)).toEqual({ days: 0, hours: 0, minutes: 0, seconds: 0 });
  });
});

describe("rewardMessages", () => {
  it("lists only what was actually earned", () => {
    const reward = {
      xp_awarded: 15,
      tokens_awarded: 5,
      leveled_up: true,
      level: { level: 2 },
      new_badges: [{ name: "Doba" }],
    };
    expect(rewardMessages(reward)).toEqual(["+15 XP", "+5 żetonów", "Nowy poziom: 2!", "Odznaka: Doba"]);
    expect(
      rewardMessages({ xp_awarded: 0, tokens_awarded: 0, leveled_up: false, new_badges: [] })
    ).toEqual([]);
    expect(rewardMessages(undefined)).toEqual([]);
  });
});

describe("triggerLabel", () => {
  it("translates API values", () => {
    expect(triggerLabel("after_meal")).toBe("Po jedzeniu");
    expect(triggerLabel(null)).toBe("—");
  });
});
