// Live numbers between two dashboard fetches. The server sends a snapshot
// (taken at `serverNow`); these functions roll it forward to "now" with the
// same formulas the backend uses, so the timer and the money tick every second
// without asking the server.

const SECONDS_PER_DAY = 24 * 60 * 60;

// Milliseconds to add to the local clock to get the server's clock, so a
// wrong computer clock doesn't skew the timers.
export function getClockOffset(serverNowIso, localNowMs) {
  const server = Date.parse(serverNowIso);
  return Number.isFinite(server) ? server - localNowMs : 0;
}

export function getAbstinenceSeconds(startedAtIso, nowMs) {
  const started = Date.parse(startedAtIso);
  if (!Number.isFinite(started)) return 0;
  return Math.max(0, Math.floor((nowMs - started) / 1000));
}

// One substance from the dashboard, brought up to `nowMs` (server clock).
export function liveSubstanceStats(substance, nowMs) {
  const { stats } = substance;
  const current = getAbstinenceSeconds(stats.abstinence_started_at, nowMs);
  // Periods that ended with a relapse don't change; only the current one grows.
  const total = stats.total_abstinent_seconds - stats.abstinence_seconds + current;
  const doses = Math.max(0, Math.floor((total / SECONDS_PER_DAY) * substance.daily_use));
  return {
    abstinenceSeconds: current,
    recordSeconds: Math.max(stats.record_seconds, current),
    dosesAvoided: doses,
    moneySaved: Math.round(doses * substance.unit_price * 100) / 100,
  };
}

// Same day thresholds as the abstinence badges on the server.
export const MILESTONE_DAYS = [1, 3, 7, 30, 90, 180, 365];

// The next abstinence milestone and how far along the way from the previous
// one the current period is. null once the last milestone is passed.
export function nextMilestone(abstinenceSeconds) {
  const index = MILESTONE_DAYS.findIndex((day) => abstinenceSeconds < day * SECONDS_PER_DAY);
  if (index === -1) return null;
  const from = index === 0 ? 0 : MILESTONE_DAYS[index - 1] * SECONDS_PER_DAY;
  const to = MILESTONE_DAYS[index] * SECONDS_PER_DAY;
  return {
    days: MILESTONE_DAYS[index],
    percent: Math.floor(((abstinenceSeconds - from) / (to - from)) * 100),
  };
}

export function liveTotals(substances, nowMs) {
  return substances.reduce(
    (totals, substance) => {
      const live = liveSubstanceStats(substance, nowMs);
      return {
        dosesAvoided: totals.dosesAvoided + live.dosesAvoided,
        moneySaved: Math.round((totals.moneySaved + live.moneySaved) * 100) / 100,
      };
    },
    { dosesAvoided: 0, moneySaved: 0 }
  );
}

// The goal counts savings since it was set: the server's figure plus whatever
// was saved since the snapshot.
export function liveGoal(goal, snapshotMoney, liveMoney) {
  if (!goal) return null;
  const saved = goal.achieved
    ? goal.saved_amount
    : Math.max(0, goal.saved_amount + (liveMoney - snapshotMoney));
  const percent = Math.min(100, (saved / goal.target_amount) * 100);
  return {
    ...goal,
    saved_amount: Math.round(saved * 100) / 100,
    remaining_amount: Math.max(0, Math.round((goal.target_amount - saved) * 100) / 100),
    progress_percent: Math.round(percent * 10) / 10,
  };
}
