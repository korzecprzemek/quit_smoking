// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import PasskeySettings from "./PasskeySettings";
import * as api from "../services/api";
import * as passkeys from "../services/passkeys";

vi.mock("../services/api", () => ({ getPasskeys: vi.fn(), renamePasskey: vi.fn(), deletePasskey: vi.fn() }));
vi.mock("../services/passkeys", () => ({ createPasskey: vi.fn(), passkeysSupported: vi.fn() }));
afterEach(cleanup);
beforeEach(() => { vi.resetAllMocks(); passkeys.passkeysSupported.mockReturnValue(true); });

it("creates a named key and clears the password", async () => {
  api.getPasskeys.mockResolvedValue([]);
  passkeys.createPasskey.mockResolvedValue({ id: 1, name: "MacBook", created_at: "2026-12-08T10:00:00Z", last_used_at: null });
  render(<PasskeySettings />);
  await screen.findByText("Nie masz jeszcze kluczy dostępu.");
  fireEvent.change(screen.getByLabelText("Nazwa klucza"), { target: { value: "MacBook" } });
  fireEvent.change(screen.getByLabelText("Potwierdź hasłem konta"), { target: { value: "password" } });
  fireEvent.click(screen.getByRole("button", { name: "Utwórz passkey" }));
  await screen.findByText("MacBook");
  expect(passkeys.createPasskey).toHaveBeenCalledWith("MacBook", "password");
  expect(screen.getByLabelText("Potwierdź hasłem konta").value).toBe("");
});

it("renames a key and requires confirmation before deleting", async () => {
  api.getPasskeys.mockResolvedValue([{ id: 1, name: "Old", created_at: "2026-12-08T10:00:00Z" }]);
  api.renamePasskey.mockResolvedValue({ id: 1, name: "New", created_at: "2026-12-08T10:00:00Z" });
  api.deletePasskey.mockResolvedValue(null);
  render(<PasskeySettings />);
  fireEvent.click(await screen.findByRole("button", { name: "Zmień nazwę: Old" }));
  fireEvent.change(screen.getAllByLabelText("Nazwa klucza")[0], { target: { value: "New" } });
  fireEvent.click(screen.getByRole("button", { name: "Zapisz nazwę" }));
  await screen.findByText("New");
  fireEvent.click(screen.getByRole("button", { name: "Usuń: New" }));
  expect(api.deletePasskey).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Potwierdź usunięcie" }));
  await screen.findByText("Nie masz jeszcze kluczy dostępu.");
  expect(api.deletePasskey).toHaveBeenCalledWith(1);
});

it("retains existing keys when creation is cancelled", async () => {
  api.getPasskeys.mockResolvedValue([]);
  passkeys.createPasskey.mockRejectedValue(new Error("Anulowano"));
  render(<PasskeySettings />);
  await screen.findByText("Nie masz jeszcze kluczy dostępu.");
  fireEvent.change(screen.getByLabelText("Nazwa klucza"), { target: { value: "Mac" } });
  fireEvent.change(screen.getByLabelText("Potwierdź hasłem konta"), { target: { value: "password" } });
  fireEvent.click(screen.getByRole("button", { name: "Utwórz passkey" }));
  await screen.findByRole("alert");
  await waitFor(() => expect(screen.getByLabelText("Potwierdź hasłem konta").value).toBe(""));
  expect(screen.getByText("Nie masz jeszcze kluczy dostępu.")).toBeTruthy();
});
