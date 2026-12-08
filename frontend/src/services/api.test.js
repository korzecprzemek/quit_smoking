// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, getMe, login, request, setSessionLostHandler } from "./api";
import { getSession, saveSession } from "./session";

const json = (status, body) =>
  new Response(body === undefined ? null : JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });

let fetchMock;

beforeEach(() => {
  localStorage.clear();
  fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
  setSessionLostHandler(() => {});
});

describe("request", () => {
  it("sends the access token and parses JSON", async () => {
    saveSession({ access_token: "A1", refresh_token: "R1" });
    fetchMock.mockResolvedValueOnce(json(200, { id: 1 }));

    expect(await getMe()).toEqual({ id: 1 });
    const [url, options] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/users/me");
    expect(options.headers.Authorization).toBe("Bearer A1");
  });

  it("refreshes an expired token once and retries", async () => {
    saveSession({ access_token: "old", refresh_token: "R1" });
    fetchMock
      .mockResolvedValueOnce(json(401, { detail: "Token wygasł", code: "token_expired" }))
      .mockResolvedValueOnce(json(200, { access_token: "new", refresh_token: "R2" }))
      .mockResolvedValueOnce(json(200, { id: 1 }));

    expect(await getMe()).toEqual({ id: 1 });
    expect(fetchMock.mock.calls[1][0]).toBe("/api/auth/refresh");
    expect(fetchMock.mock.calls[2][1].headers.Authorization).toBe("Bearer new");
    expect(getSession()).toEqual({ accessToken: "new", refreshToken: "R2" });
  });

  it("drops the session when the refresh fails", async () => {
    saveSession({ access_token: "old", refresh_token: "expired" });
    const lost = vi.fn();
    setSessionLostHandler(lost);
    fetchMock
      .mockResolvedValueOnce(json(401, { detail: "Token wygasł" }))
      .mockResolvedValueOnce(json(401, { detail: "Token wygasł" }));

    await expect(getMe()).rejects.toBeInstanceOf(ApiError);
    expect(lost).toHaveBeenCalledTimes(1);
    expect(getSession()).toBeNull();
  });

  it("turns domain errors into ApiError with code", async () => {
    fetchMock.mockResolvedValueOnce(json(409, { detail: "Już złożona", code: "already_declared" }));
    const error = await request("/declarations", { method: "POST", auth: false }).catch((e) => e);
    expect(error).toMatchObject({ status: 409, code: "already_declared", message: "Już złożona" });
  });

  it("joins validation errors into one readable message", async () => {
    fetchMock.mockResolvedValueOnce(
      json(422, { detail: [{ loc: ["body", "intensity"], msg: "Input should be <= 10" }] })
    );
    const error = await request("/cravings", { method: "POST", body: {}, auth: false }).catch((e) => e);
    expect(error.message).toBe("intensity: Input should be <= 10");
  });

  it("reports a network failure clearly", async () => {
    fetchMock.mockRejectedValueOnce(new TypeError("Failed to fetch"));
    const error = await request("/health", { auth: false }).catch((e) => e);
    expect(error).toMatchObject({ status: 0, message: "Brak połączenia z serwerem." });
  });

  it("returns null for 204 responses", async () => {
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
    expect(await request("/goal", { method: "DELETE", auth: false })).toBeNull();
  });
});

describe("login", () => {
  it("stores the token pair", async () => {
    fetchMock.mockResolvedValueOnce(json(200, { access_token: "A", refresh_token: "R" }));
    await login("anna@example.com", "haslo1234");
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({
      email: "anna@example.com",
      password: "haslo1234",
    });
    expect(getSession()).toEqual({ accessToken: "A", refreshToken: "R" });
  });
});
