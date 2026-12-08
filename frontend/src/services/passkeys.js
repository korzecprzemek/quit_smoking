import { startAuthentication, startRegistration } from "@simplewebauthn/browser";
import * as api from "./api";

export function passkeysSupported() {
  return Boolean(window.isSecureContext && window.PublicKeyCredential && navigator.credentials);
}

function friendlyError(error) {
  if (error instanceof api.ApiError) return error;
  if (error.name === "NotAllowedError" || error.name === "AbortError" || error.code === "ERROR_PASSTHROUGH_SEE_CAUSE_PROPERTY") {
    return new Error("Nie potwierdzono operacji lub upłynął jej czas. Możesz spróbować ponownie.");
  }
  if (error.name === "InvalidStateError" || error.code === "ERROR_AUTHENTICATOR_PREVIOUSLY_REGISTERED") {
    return new Error("Ten klucz jest już dodany. Użyj innego urządzenia lub menedżera kluczy.");
  }
  if (error.name === "SecurityError" || error.code === "ERROR_INVALID_RP_ID") {
    return new Error("Passkey nie jest skonfigurowany dla tego adresu aplikacji. Lokalnie otwórz http://localhost:5173.");
  }
  return new Error("Nie udało się użyć passkey. Spróbuj ponownie lub wybierz logowanie hasłem.");
}

function requireSupport() {
  if (!passkeysSupported()) throw new Error("Ta przeglądarka lub adres strony nie obsługuje passkey. Wymagane HTTPS lub localhost.");
}

export async function createPasskey(name, password) {
  requireSupport();
  try {
    const options = await api.getPasskeyRegistrationOptions(password);
    const credential = await startRegistration({ optionsJSON: options.public_key });
    return await api.verifyPasskeyRegistration({ challenge_id: options.challenge_id, credential, name });
  } catch (error) {
    throw friendlyError(error);
  }
}

export async function loginWithPasskey() {
  requireSupport();
  try {
    const options = await api.getPasskeyLoginOptions();
    const credential = await startAuthentication({ optionsJSON: options.public_key });
    return await api.verifyPasskeyLogin({ challenge_id: options.challenge_id, credential });
  } catch (error) {
    throw friendlyError(error);
  }
}
