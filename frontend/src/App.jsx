import { useCallback, useEffect, useState } from "react";
import { Navigate, Route, Routes, useNavigate } from "react-router";
import PasskeySettings from "./components/PasskeySettings";
import { loginWithPasskey } from "./services/passkeys";
import AdminView from "./components/screens/AdminView";
import Toasts from "./components/Toasts";
import AuthView from "./components/screens/AuthView";
import BadgesView from "./components/screens/BadgesView";
import CravingScreen from "./components/screens/CravingScreen";
import Dashboard from "./components/screens/Dashboard";
import GamePage from "./components/screens/GamePage";
import JournalView from "./components/screens/JournalView";
import OnboardingView from "./components/screens/OnboardingView";
import RelapseView from "./components/screens/RelapseView";
import SettingsView from "./components/screens/SettingsView";
import SummaryView from "./components/screens/SummaryView";
import * as api from "./services/api";
import { rewardMessages } from "./services/format";
import { getSession } from "./services/session";
import { getClockOffset } from "./services/stats";
import { applyTheme, getTheme, saveTheme } from "./services/theme";

let nextToastId = 1;

// Everything the logged-in screens need. Before onboarding only the user.
async function loadAppData() {
  const me = await api.getMe();
  if (me.is_admin || !me.onboarding_completed) return { me, dash: null, today: null };
  const [dash, today] = await Promise.all([api.getDashboard(), api.getTodayMissions()]);
  return { me, dash, today };
}

// Owns the session, the server data (user, dashboard, today's missions), the
// clock and the routes. Screens get data and callbacks; every change goes
// through `run`, which shows the reward or the error and reloads the data.
function App() {
  const navigate = useNavigate();
  const [session, setSession] = useState(getSession);
  const [user, setUser] = useState(null);
  const [dashboard, setDashboard] = useState(null);
  const [missions, setMissions] = useState(null);
  const [loadError, setLoadError] = useState(null);
  const [theme, setTheme] = useState(getTheme);
  const [toasts, setToasts] = useState([]);
  const [localNow, setLocalNow] = useState(() => Date.now());
  const [clockOffset, setClockOffset] = useState(0);

  // Server time, so timers don't depend on the computer's clock being right.
  const now = localNow + clockOffset;

  useEffect(() => {
    const timerId = setInterval(() => setLocalNow(Date.now()), 1_000);
    return () => clearInterval(timerId);
  }, []);

  useEffect(() => {
    applyTheme(theme);
  }, [theme]);

  useEffect(() => {
    api.setSessionLostHandler(() => {
      setSession(null);
      setUser(null);
      setDashboard(null);
      setMissions(null);
    });
  }, []);

  const notify = useCallback((lines, kind = "info") => {
    if (!lines.length) return;
    const id = nextToastId++;
    setToasts((current) => [...current, { id, lines, kind }]);
    setTimeout(() => setToasts((current) => current.filter((t) => t.id !== id)), 4500);
  }, []);

  const applyData = useCallback(({ me, dash, today }) => {
    setUser(me);
    if (dash) {
      setDashboard(dash);
      setMissions(today);
      setClockOffset(getClockOffset(dash.now, Date.now()));
    }
    setLoadError(null);
  }, []);

  const handleLoadError = useCallback((error) => {
    if (error.status !== 401) setLoadError(error.message);
  }, []);

  const refresh = useCallback(
    () => loadAppData().then(applyData, handleLoadError),
    [applyData, handleLoadError]
  );

  useEffect(() => {
    if (!session) return undefined;
    let active = true;
    loadAppData().then(
      (data) => active && applyData(data),
      (error) => active && handleLoadError(error)
    );
    return () => {
      active = false;
    };
  }, [session, applyData, handleLoadError]);

  // Runs one API action. Returns its result, or null if it failed (the error
  // is already shown).
  const run = useCallback(
    async (action, { success } = {}) => {
      try {
        const result = await action();
        const lines = rewardMessages(result?.reward);
        if (success) lines.unshift(success);
        notify(lines);
        await refresh();
        return result ?? true;
      } catch (error) {
        notify([error.message], "error");
        return null;
      }
    },
    [notify, refresh]
  );

  async function handleLogin(email, password) {
    setSession(await api.login(email, password));
    navigate("/");
  }

  async function handlePasskeyLogin() {
    setSession(await loginWithPasskey());
    navigate("/");
  }

  async function handleRegister(email, password, displayName) {
    setSession(await api.register(email, password, displayName));
    navigate("/");
  }

  function handleLogout() {
    api.logout();
    setSession(null);
    setUser(null);
    setDashboard(null);
    setMissions(null);
    navigate("/login");
  }

  // Playing a game completes today's "relaxing game" mission, if it was drawn.
  function handleGameComplete() {
    const mission = missions?.items.find(
      (item) => item.mission.code === "daily_game" && item.status === "assigned"
    );
    if (mission) {
      run(() => api.completeMission(mission.id), {
        success: `Misja „${mission.mission.title}” wykonana`,
      });
    }
  }

  function handleThemeChange(value) {
    setTheme(saveTheme(value));
  }

  const toastLayer = <Toasts toasts={toasts} />;

  if (!session) {
    return (
      <>
        <Routes>
          <Route path="/login" element={<AuthView mode="login" onSubmit={handleLogin} onPasskeyLogin={handlePasskeyLogin} />} />
          <Route
            path="/register"
            element={<AuthView mode="register" onSubmit={handleRegister} />}
          />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
        {toastLayer}
      </>
    );
  }

  if (!user || (!user.is_admin && user.onboarding_completed && (!dashboard || !missions))) {
    return (
      <main className="center-screen">
        {loadError ? (
          <section className="card narrow-card" role="alert">
            <h1>Nie udało się wczytać danych</h1>
            <p className="muted">{loadError}</p>
            <button type="button" onClick={refresh}>
              Spróbuj ponownie
            </button>
            <button type="button" className="btn-secondary" onClick={handleLogout}>
              Wyloguj
            </button>
          </section>
        ) : (
          <p className="muted">Wczytywanie…</p>
        )}
      </main>
    );
  }

  if (user.is_admin) {
    return (
      <Routes>
        <Route path="/admin" element={<AdminView user={user} onLogout={handleLogout} />} />
        <Route path="/passkeys" element={<PasskeySettings standalone />} />
        <Route path="*" element={<Navigate to="/admin" replace />} />
      </Routes>
    );
  }

  if (!user.onboarding_completed) {
    return (
      <>
        <OnboardingView
          user={user}
          onSubmit={async (payload) => {
            await api.completeOnboarding(payload);
            await refresh();
            navigate("/");
          }}
          onLogout={handleLogout}
        />
        {toastLayer}
      </>
    );
  }

  const substances = dashboard.substances;

  return (
    <>
      <Routes>
        <Route
          path="/"
          element={
            <Dashboard
              now={now}
              dashboard={dashboard}
              missions={missions}
              onDeclare={() =>
                run(api.declareToday, { success: "Deklaracja złożona. Trzymamy kciuki!" })
              }
              onCompleteMission={(item) =>
                run(() => api.completeMission(item.id), {
                  success: `Misja „${item.mission.title}” wykonana`,
                })
              }
              onBuyFreeze={() => run(api.buyFreeze, { success: "Kupiono zamrożenie passy" })}
            />
          }
        />
        <Route
          path="/sos"
          element={
            <CravingScreen
              substances={substances}
              run={run}
              onGameComplete={handleGameComplete}
              onDone={() => navigate("/")}
            />
          }
        />
        <Route
          path="/relapse/:substanceId"
          element={<RelapseView substances={substances} run={run} onDone={() => navigate("/")} />}
        />
        <Route
          path="/games/:gameId"
          element={<GamePage onComplete={handleGameComplete} />}
        />
        <Route path="/passkeys" element={<PasskeySettings standalone />} />
        <Route path="/badges" element={<BadgesView substances={substances} />} />
        <Route path="/journal" element={<JournalView substances={substances} />} />
        <Route path="/summary" element={<SummaryView />} />
        <Route
          path="/settings"
          element={
            <SettingsView
              user={user}
              dashboard={dashboard}
              theme={theme}
              run={run}
              onThemeChange={handleThemeChange}
              onLogout={handleLogout}
            />
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      {toastLayer}
    </>
  );
}

export default App;
