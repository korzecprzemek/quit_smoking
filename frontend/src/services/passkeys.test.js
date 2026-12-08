// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { startAuthentication, startRegistration } from "@simplewebauthn/browser";
import * as api from "./api";
import { createPasskey, loginWithPasskey, passkeysSupported } from "./passkeys";

vi.mock("@simplewebauthn/browser", () => ({ startAuthentication: vi.fn(), startRegistration: vi.fn() }));
vi.mock("./api", async (original) => ({ ...(await original()), getPasskeyRegistrationOptions: vi.fn(), verifyPasskeyRegistration: vi.fn(), getPasskeyLoginOptions: vi.fn(), verifyPasskeyLogin: vi.fn() }));
beforeEach(() => {
  vi.resetAllMocks();
  vi.stubGlobal("isSecureContext", true);
  vi.stubGlobal("PublicKeyCredential", class {});
  Object.defineProperty(navigator, "credentials", { value: {}, configurable: true });
});
afterEach(() => vi.unstubAllGlobals());

it("passes server options and the browser credential to registration verification", async () => {
  const options = { challenge: "server", user: { id: "opaque" } };
  api.getPasskeyRegistrationOptions.mockResolvedValue({ challenge_id: "attempt", public_key: options });
  startRegistration.mockResolvedValue({ id: "key" });
  api.verifyPasskeyRegistration.mockResolvedValue({ id: 1 });
  expect(await createPasskey("MacBook", "secret")).toEqual({ id: 1 });
  expect(api.getPasskeyRegistrationOptions).toHaveBeenCalledWith("secret");
  expect(startRegistration).toHaveBeenCalledWith({ optionsJSON: options });
  expect(api.verifyPasskeyRegistration).toHaveBeenCalledWith({ challenge_id: "attempt", credential: { id: "key" }, name: "MacBook" });
});

it("logs in without an email and returns only the server-verified session", async () => {
  api.getPasskeyLoginOptions.mockResolvedValue({ challenge_id: "login", public_key: { challenge: "challenge" } });
  startAuthentication.mockResolvedValue({ id: "key" });
  api.verifyPasskeyLogin.mockResolvedValue({ accessToken: "verified" });
  expect(await loginWithPasskey()).toEqual({ accessToken: "verified" });
  expect(startAuthentication).toHaveBeenCalledWith({ optionsJSON: { challenge: "challenge" } });
  expect(api.verifyPasskeyLogin).toHaveBeenCalledWith({ challenge_id: "login", credential: { id: "key" } });
});

it("does not contact the backend in an unsupported context", async () => {
  vi.stubGlobal("isSecureContext", false);
  expect(passkeysSupported()).toBe(false);
  await expect(loginWithPasskey()).rejects.toThrow("HTTPS lub localhost");
  expect(api.getPasskeyLoginOptions).not.toHaveBeenCalled();
});

it("handles cancellation without verifying or creating a session", async () => {
  api.getPasskeyLoginOptions.mockResolvedValue({ challenge_id: "login", public_key: {} });
  startAuthentication.mockRejectedValue(new DOMException("cancelled", "NotAllowedError"));
  await expect(loginWithPasskey()).rejects.toThrow("Nie potwierdzono operacji");
  expect(api.verifyPasskeyLogin).not.toHaveBeenCalled();
});

it("preserves actionable API errors", async () => {
  api.getPasskeyRegistrationOptions.mockRejectedValue(new api.ApiError(400, "Obecne hasło jest nieprawidłowe"));
  await expect(createPasskey("Mac", "wrong")).rejects.toThrow("Obecne hasło jest nieprawidłowe");
  expect(startRegistration).not.toHaveBeenCalled();
});
