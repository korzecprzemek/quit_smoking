// The only file that talks to the backend. Components call these functions and
// get plain JSON back (or an ApiError they can show).
//
// In development Vite proxies /api to the FastAPI server (see vite.config.js),
// so the browser never makes a cross-origin request. In production set
// VITE_API_URL to the API's address.
import { clearSession, getSession, saveSession } from "./session";

const BASE = (import.meta.env.VITE_API_URL ?? "/api").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(status, message, code = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

// Called when the session can't be recovered (refresh token expired/invalid),
// so the app can drop back to the login screen.
let onSessionLost = () => {};
export function setSessionLostHandler(handler) {
  onSessionLost = handler;
}

// FastAPI errors are either {detail: "text", code} (our domain errors) or
// {detail: [{loc, msg}, ...]} (request validation).
async function toApiError(response) {
  let body = null;
  try {
    body = await response.json();
  } catch {
    // not JSON (e.g. proxy error page)
  }
  const detail = body?.detail;
  let message;
  if (typeof detail === "string") {
    message = detail;
  } else if (Array.isArray(detail)) {
    message = detail
      .map((item) => {
        const field = item.loc?.filter((part) => part !== "body").join(".");
        return field ? `${field}: ${item.msg}` : item.msg;
      })
      .join("; ");
  } else if (response.status >= 500 || response.status === 0) {
    message = "Serwer nie odpowiada. Spróbuj ponownie za chwilę.";
  } else {
    message = `Błąd ${response.status}`;
  }
  return new ApiError(response.status, message, body?.code ?? null);
}

// Several requests may hit an expired token at once; they share one refresh.
let refreshing = null;

async function refreshSession() {
  const session = getSession();
  if (!session) return false;
  refreshing ??= fetch(`${BASE}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: session.refreshToken }),
  })
    .then(async (response) => {
      if (!response.ok) return false;
      saveSession(await response.json());
      return true;
    })
    .catch(() => false)
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

export async function request(path, { method = "GET", body, auth = true, retry = true } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (auth) {
    const session = getSession();
    if (session) headers.Authorization = `Bearer ${session.accessToken}`;
  }

  let response;
  try {
    response = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Brak połączenia z serwerem.");
  }

  if (response.status === 401 && auth) {
    if (retry && (await refreshSession())) {
      return request(path, { method, body, auth, retry: false });
    }
    clearSession();
    onSessionLost();
  }
  if (!response.ok) throw await toApiError(response);
  if (response.status === 204) return null;
  return response.json();
}

// ---------------------------------------------------------------- auth

export async function login(email, password) {
  const tokens = await request("/auth/login", {
    method: "POST",
    body: { email, password },
    auth: false,
  });
  return saveSession(tokens);
}

export async function register(email, password, displayName) {
  await request("/auth/register", {
    method: "POST",
    body: { email, password, display_name: displayName || null },
    auth: false,
  });
  return login(email, password);
}

export function logout() {
  clearSession();
}

// ------------------------------------------------------------- account

export const getMe = () => request("/users/me");
export const updateMe = (changes) => request("/users/me", { method: "PATCH", body: changes });
export const completeOnboarding = (payload) =>
  request("/onboarding", { method: "POST", body: payload });

// --------------------------------------------------- substances & goal

export const getDashboard = () => request("/dashboard");
export const createSubstance = (payload) =>
  request("/substances", { method: "POST", body: payload });
export const updateSubstance = (id, changes) =>
  request(`/substances/${id}`, { method: "PATCH", body: changes });
export const deleteSubstance = (id) => request(`/substances/${id}`, { method: "DELETE" });
export const registerRelapse = (substanceId, payload) =>
  request(`/substances/${substanceId}/relapses`, { method: "POST", body: payload });
export const saveGoal = (goal) => request("/goal", { method: "PUT", body: goal });
export const deleteGoal = () => request("/goal", { method: "DELETE" });

// ------------------------------------------------------- SOS & journal

export const startCraving = (payload) => request("/cravings", { method: "POST", body: payload });
export const surviveCraving = (id, note) =>
  request(`/cravings/${id}/survive`, { method: "POST", body: { note: note || null } });
export const getCravings = ({ limit = 50, offset = 0 } = {}) =>
  request(`/cravings?limit=${limit}&offset=${offset}`);

// -------------------------------------------------------- gamification

export const getTodayMissions = () => request("/missions/today");
export const getWeeklyMissions = () => request("/missions/weekly");
export const completeMission = (id) => request(`/missions/${id}/complete`, { method: "POST" });
export const declareToday = () => request("/declarations", { method: "POST" });
export const buyFreeze = () => request("/streak/freezes", { method: "POST" });
export const getBadges = () => request("/badges");
export const getWeeklySummary = (weekStart) =>
  request(`/summaries/weekly${weekStart ? `?week_start=${weekStart}` : ""}`);

// Administration (the server checks the role on every request).
export const getAdminOverview = () => request("/admin/overview");
export const getAdminUsers = (params) => request(`/admin/users?${new URLSearchParams(params)}`);
export const getAdminUser = (id) => request(`/admin/users/${id}`);

// Passkeys
export const getPasskeys = () => request("/auth/passkeys");
export const getPasskeyRegistrationOptions = (currentPassword) =>
  request("/auth/passkeys/register/options", { method: "POST", body: { current_password: currentPassword } });
export const verifyPasskeyRegistration = (body) =>
  request("/auth/passkeys/register/verify", { method: "POST", body });
export const getPasskeyLoginOptions = () =>
  request("/auth/passkeys/login/options", { method: "POST", auth: false });
export async function verifyPasskeyLogin(body) {
  const tokens = await request("/auth/passkeys/login/verify", { method: "POST", body, auth: false });
  return saveSession(tokens);
}
export const renamePasskey = (id, name) => request(`/auth/passkeys/${id}`, { method: "PATCH", body: { name } });
export const deletePasskey = (id) => request(`/auth/passkeys/${id}`, { method: "DELETE" });
