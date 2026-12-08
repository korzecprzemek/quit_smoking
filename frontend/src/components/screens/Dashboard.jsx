import { BookOpen, CalendarDays, Coins, Settings } from "lucide-react";
import { Link, useNavigate } from "react-router";
import BadgeCard from "../cards/BadgeCard";
import CravingCard from "../cards/CravingCard";
import GoalCard from "../cards/GoalCard";
import SmokeFreeClock from "../cards/SmokeFreeClock";
import StatCard from "../cards/StatCard";
import StreakCard from "../cards/StreakCard";
import TodayCard from "../cards/TodayCard";
import GameMenu from "../games/GameMenu";
import { formatMoney } from "../../services/format";
import { liveGoal, liveTotals } from "../../services/stats";

// The home screen. Numbers come from the last /dashboard snapshot and are
// rolled forward to `now` every second, so timers and savings tick live.
function Dashboard({ now, dashboard, missions, onDeclare, onCompleteMission, onBuyFreeze }) {
  const navigate = useNavigate();
  const { level, streak, substances, totals, today } = dashboard;

  const live = liveTotals(substances, now);
  const goal = liveGoal(dashboard.goal, totals.money_saved, live.moneySaved);
  const levelPercent = Math.round((level.xp_into_level / (level.next_level_xp - level.level_start_xp)) * 100);

  return (
    <main className="App">
      <div className="dashboard">
        <header className="dashboard-header">
          <div>
            <h1>{dashboard.display_name ? `Cześć, ${dashboard.display_name}` : "Puffless"}</h1>
            <p className="subtitle">Dzień po dniu.</p>
          </div>
          <div className="header-side">
            <div className="level-box" title={`${level.xp_to_next} XP do kolejnego poziomu`}>
              <span>
                Poziom <strong>{level.level}</strong> · {level.xp} XP
              </span>
              <div className="level-bar" aria-hidden="true">
                <div style={{ width: `${levelPercent}%` }} />
              </div>
            </div>
            <span className="token-pill" title="Żetony">
              <Coins size={16} aria-hidden="true" />
              {dashboard.tokens}
            </span>
            <button
              type="button"
              className="icon-button"
              aria-label="Ustawienia"
              onClick={() => navigate("/settings")}
            >
              <Settings size={22} aria-hidden="true" />
            </button>
          </div>
        </header>

        <div className="dashboard-grid">
          <div className="pane pane-left">
            <CravingCard
              cravingsSurvived={totals.cravings_survived}
              onStart={() => navigate("/sos")}
            />
            <TodayCard
              declared={today.declared}
              missions={missions}
              repair={streak.repair}
              onDeclare={onDeclare}
              onCompleteMission={onCompleteMission}
            />
            <BadgeCard badges={dashboard.recent_badges} />
          </div>

          <div className="pane pane-main">
            {substances.length === 0 ? (
              <section className="card">
                <h2>Brak używek</h2>
                <p className="muted">
                  <Link to="/settings">Dodaj używkę w ustawieniach</Link>, żeby ruszył licznik.
                </p>
              </section>
            ) : (
              substances.map((substance) => (
                <SmokeFreeClock key={substance.id} substance={substance} now={now} />
              ))
            )}
            <div className="stats">
              <StatCard label="Zaoszczędzone razem" value={formatMoney(live.moneySaved)} />
              <StatCard label="Pominięte dawki" value={String(live.dosesAvoided)} />
            </div>
            <GoalCard goal={goal} />
          </div>

          <div className="pane pane-games">
            <StreakCard streak={streak} tokens={dashboard.tokens} onBuyFreeze={onBuyFreeze} />
            <nav className="card link-card" aria-label="Więcej">
              <Link to="/summary">
                <CalendarDays size={18} aria-hidden="true" /> Podsumowanie tygodnia
              </Link>
              <Link to="/journal">
                <BookOpen size={18} aria-hidden="true" /> Dziennik głodów
              </Link>
            </nav>
            <GameMenu onSelect={(gameId) => navigate(`/games/${gameId}`)} />
          </div>
        </div>
      </div>
    </main>
  );
}

export default Dashboard;
