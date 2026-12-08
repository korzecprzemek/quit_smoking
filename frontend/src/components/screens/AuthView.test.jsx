// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import AuthView from "./AuthView";

vi.mock("../../services/passkeys", () => ({ passkeysSupported: () => true }));
afterEach(cleanup);
it("starts passkey login without requiring email or password", async () => {
  const onPasskeyLogin = vi.fn().mockRejectedValue(new Error("Anulowano logowanie"));
  const onSubmit = vi.fn();
  render(<MemoryRouter><AuthView mode="login" onSubmit={onSubmit} onPasskeyLogin={onPasskeyLogin} /></MemoryRouter>);
  fireEvent.click(screen.getByRole("button", { name: "Zaloguj przez passkey" }));
  await screen.findByText("Anulowano logowanie");
  expect(onPasskeyLogin).toHaveBeenCalledOnce();
  expect(onSubmit).not.toHaveBeenCalled();
  expect(screen.getByRole("button", { name: "Zaloguj się" }).disabled).toBe(false);
});
