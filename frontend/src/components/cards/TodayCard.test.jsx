// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import TodayCard from "./TodayCard";

afterEach(cleanup);

const mission = (id, title, status = "assigned") => ({
  id,
  status,
  mission: { title, description: `${title} - opis` },
});

const missions = {
  completed_count: 1,
  total_count: 2,
  items: [mission(1, "Szklanka wody", "completed"), mission(2, "10 minut spaceru")],
};
const noRepair = { available: false, lost_streak: null, missions_completed_today: 1, missions_required: 2 };

describe("TodayCard", () => {
  it("offers the declaration and only the unfinished missions", () => {
    const onDeclare = vi.fn().mockResolvedValue(true);
    const onCompleteMission = vi.fn().mockResolvedValue(true);
    render(
      <TodayCard
        declared={false}
        missions={missions}
        repair={noRepair}
        onDeclare={onDeclare}
        onCompleteMission={onCompleteMission}
      />
    );

    expect(screen.getByText("Misje 1/2")).toBeTruthy();
    expect(screen.getAllByRole("button", { name: "Zrobione" })).toHaveLength(1);

    fireEvent.click(screen.getByRole("button", { name: /dziś nie sięgam/i }));
    expect(onDeclare).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole("button", { name: "Zrobione" }));
    expect(onCompleteMission).toHaveBeenCalledWith(missions.items[1]);
  });

  it("shows the declaration as done and the streak repair notice", () => {
    render(
      <TodayCard
        declared
        missions={missions}
        repair={{ ...noRepair, available: true, lost_streak: 5 }}
        onDeclare={vi.fn()}
        onCompleteMission={vi.fn()}
      />
    );
    expect(screen.getByText(/deklaracja na dziś złożona/i)).toBeTruthy();
    expect(screen.queryByRole("button", { name: /dziś nie sięgam/i })).toBeNull();
    expect(screen.getByText(/passa \(5 dni\) przepadła/i)).toBeTruthy();
  });
});
