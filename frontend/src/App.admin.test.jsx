// @vitest-environment jsdom
import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import App from "./App";
import * as api from "./services/api";

vi.mock("./services/session", () => ({ getSession: () => ({ accessToken: "test", refreshToken: "test" }) }));
vi.mock("./services/api", () => ({
  getMe: vi.fn(), getDashboard: vi.fn(), getTodayMissions: vi.fn(),
  setSessionLostHandler: vi.fn(), getAdminOverview: vi.fn(), getAdminUsers: vi.fn(),
}));
afterEach(() => { cleanup(); vi.clearAllMocks(); });

it("opens administration for an admin without onboarding or loading personal progress", async () => {
  api.getMe.mockResolvedValue({ is_admin: true, onboarding_completed: false, email: "admin@example.com" });
  api.getAdminOverview.mockResolvedValue({ users: 1, onboarded: 0, administrators: 1, substances: 0, cravings_survived: 0 });
  api.getAdminUsers.mockResolvedValue({ items: [], total: 0 });
  render(<MemoryRouter initialEntries={["/"]}><App /></MemoryRouter>);
  await screen.findByRole("heading", { name: "Użytkownicy i postępy" });
  await screen.findByText("Brak użytkowników spełniających kryteria.");
  expect(api.getDashboard).not.toHaveBeenCalled();
  expect(api.getTodayMissions).not.toHaveBeenCalled();
});

it("does not render administration or request admin data for a regular account", async () => {
  api.getMe.mockResolvedValue({ is_admin: false, onboarding_completed: false, email: "anna@example.com", timezone: "UTC" });
  render(<MemoryRouter initialEntries={["/admin"]}><App /></MemoryRouter>);
  await screen.findByRole("button", { name: /wyloguj/i });
  expect(screen.queryByRole("heading", { name: "Użytkownicy i postępy" })).toBeNull();
  expect(api.getAdminUsers).not.toHaveBeenCalled();
  expect(api.getAdminOverview).not.toHaveBeenCalled();
});
