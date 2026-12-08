// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router";
import AdminView from "./AdminView";
import * as api from "../../services/api";

vi.mock("../../services/api", () => ({ getAdminOverview: vi.fn(), getAdminUsers: vi.fn(), getAdminUser: vi.fn() }));
afterEach(cleanup);
const person = { id: 1, email: "anna@example.com", display_name: "Anna", is_admin: false, onboarding_completed: true, level: 2, xp: 100, streak_current: 3 };
beforeEach(() => {
  vi.resetAllMocks();
  api.getAdminOverview.mockResolvedValue({ users: 21, onboarded: 20, administrators: 1, substances: 20, cravings_survived: 40 });
  api.getAdminUsers.mockResolvedValue({ items: [person], total: 21 });
});
function show() { render(<MemoryRouter><AdminView user={{ email: "admin@example.com" }} onLogout={vi.fn()} /></MemoryRouter>); }

it("paginates and resets the page when searching or changing status", async () => {
  show();
  await screen.findByText("Anna");
  fireEvent.click(screen.getByRole("button", { name: "Następna" }));
  await waitFor(() => expect(api.getAdminUsers).toHaveBeenLastCalledWith({ q: "", status: "all", offset: 20, limit: 20 }));
  fireEvent.change(screen.getByLabelText("Szukaj po e-mailu lub nazwie"), { target: { value: "anna" } });
  fireEvent.click(screen.getByRole("button", { name: "Szukaj" }));
  await waitFor(() => expect(api.getAdminUsers).toHaveBeenLastCalledWith({ q: "anna", status: "all", offset: 0, limit: 20 }));
  fireEvent.change(screen.getByLabelText("Status konta"), { target: { value: "pending" } });
  await waitFor(() => expect(api.getAdminUsers).toHaveBeenLastCalledWith({ q: "anna", status: "pending", offset: 0, limit: 20 }));
});

it("loads the selected account's progress and closes the detail", async () => {
  api.getAdminUser.mockResolvedValue({ ...person, timezone: "UTC", streak_best: 5, money_saved: 30, cravings_survived: 2, completed_missions: 4, badges: 1, tokens: 10, substances: [] });
  show();
  fireEvent.click(await screen.findByRole("button", { name: "Zobacz postępy: anna@example.com" }));
  expect(api.getAdminUser).toHaveBeenCalledWith(1);
  await screen.findByText("Użytkownik nie dodał jeszcze używek.");
  fireEvent.click(screen.getByRole("button", { name: "Zamknij szczegóły" }));
  expect(screen.queryByRole("region", { name: "Szczegóły użytkownika" })).toBeNull();
});

it("allows retry after a list failure and shows an empty result", async () => {
  api.getAdminUsers.mockRejectedValueOnce(new Error("Brak połączenia"));
  show();
  await screen.findByText("Brak połączenia");
  api.getAdminUsers.mockResolvedValue({ items: [], total: 0 });
  fireEvent.click(screen.getByRole("button", { name: "Spróbuj ponownie" }));
  await screen.findByText("Brak użytkowników spełniających kryteria.");
});
