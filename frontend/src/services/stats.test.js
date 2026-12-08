import { describe, expect, it } from "vitest";
import {
  getAbstinenceSeconds,
  getClockOffset,
  liveGoal,
  nextMilestone,
  liveSubstanceStats,
  liveTotals,
} from "./stats";

const START = "2026-11-24T10:00:00Z";
const at = (iso) => Date.parse(iso);

// Shaped like one entry of GET /dashboard -> substances.
function substance({ started = START, total = 0, current = 0, record = 0, dailyUse = 10, price = 1 } = {}) {
  return {
    daily_use: dailyUse,
    unit_price: price,
    stats: {
      abstinence_started_at: started,
      abstinence_seconds: current,
      total_abstinent_seconds: total,
      record_seconds: record,
    },
  };
}

describe("getAbstinenceSeconds", () => {
  it("counts whole seconds since the start", () => {
    expect(getAbstinenceSeconds(START, at("2026-11-24T11:00:00.900Z"))).toBe(3600);
  });

  it("is 0 before the start and for invalid dates", () => {
    expect(getAbstinenceSeconds(START, at("2026-11-24T09:00:00Z"))).toBe(0);
    expect(getAbstinenceSeconds("nonsense", at(START))).toBe(0);
  });
});

describe("getClockOffset", () => {
  it("is the difference between the server clock and the local one", () => {
    expect(getClockOffset("2026-11-24T10:00:05Z", at("2026-11-24T10:00:00Z"))).toBe(5000);
    expect(getClockOffset("bad", 123)).toBe(0);
  });
});

describe("liveSubstanceStats", () => {
  it("rolls the server snapshot forward like the backend does", () => {
    const live = liveSubstanceStats(substance(), at("2026-11-26T22:00:00Z")); // 2.5 days
    expect(live.abstinenceSeconds).toBe(2.5 * 86400);
    expect(live.dosesAvoided).toBe(25);
    expect(live.moneySaved).toBe(25);
  });

  it("keeps periods that ended with a relapse", () => {
    // 3 days before the relapse; the current period started at START
    const s = substance({ total: 3 * 86400, current: 0, record: 3 * 86400 });
    const live = liveSubstanceStats(s, at("2026-11-25T10:00:00Z"));
    expect(live.abstinenceSeconds).toBe(86400);
    expect(live.recordSeconds).toBe(3 * 86400);
    expect(live.dosesAvoided).toBe(40);
  });

  it("counts nothing for a quit date in the future", () => {
    const live = liveSubstanceStats(substance(), at("2026-11-23T10:00:00Z"));
    expect(live).toEqual({ abstinenceSeconds: 0, recordSeconds: 0, dosesAvoided: 0, moneySaved: 0 });
  });
});

describe("liveTotals", () => {
  it("sums all substances", () => {
    const now = at("2026-11-25T10:00:00Z");
    const totals = liveTotals([substance(), substance({ dailyUse: 2, price: 8 })], now);
    expect(totals).toEqual({ dosesAvoided: 12, moneySaved: 26 });
  });
});

describe("liveGoal", () => {
  const goal = { saved_amount: 10, target_amount: 40, achieved: false, progress_percent: 25 };

  it("adds what was saved since the snapshot", () => {
    const live = liveGoal(goal, 100, 110);
    expect(live.saved_amount).toBe(20);
    expect(live.remaining_amount).toBe(20);
    expect(live.progress_percent).toBe(50);
  });

  it("never goes over 100% and leaves achieved goals alone", () => {
    expect(liveGoal(goal, 100, 200).progress_percent).toBe(100);
    const done = { ...goal, achieved: true, saved_amount: 40, progress_percent: 100 };
    expect(liveGoal(done, 100, 500).saved_amount).toBe(40);
  });

  it("is null without a goal", () => {
    expect(liveGoal(null, 0, 0)).toBeNull();
  });
});

describe("nextMilestone", () => {
  const DAY = 24 * 60 * 60;

  it("counts towards the first day from the start", () => {
    expect(nextMilestone(0)).toEqual({ days: 1, percent: 0 });
    expect(nextMilestone(DAY / 2)).toEqual({ days: 1, percent: 50 });
  });

  it("measures progress from the previous milestone", () => {
    expect(nextMilestone(DAY)).toEqual({ days: 3, percent: 0 });
    expect(nextMilestone(2 * DAY)).toEqual({ days: 3, percent: 50 });
  });

  it("returns null after the last milestone", () => {
    expect(nextMilestone(365 * DAY)).toBeNull();
  });
});
