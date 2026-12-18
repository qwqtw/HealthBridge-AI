import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Workspace } from "./Workspace";

const profile = {
  display_name: "Test Owner",
  expires_at: new Date(Date.now() + 600000).toISOString(),
};
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});
function responses(...values: Response[]) {
  const mock = vi.fn();
  values.forEach((value) => mock.mockResolvedValueOnce(value));
  vi.stubGlobal("fetch", mock);
  return mock;
}
it("blocks an anonymous deep link and handles a rejected password", async () => {
  window.history.replaceState(null, "", "/measurements/private");
  const mock = responses(
    new Response(null, { status: 401 }),
    Response.json({ token: "nonce" }),
    new Response(null, { status: 401 }),
  );
  render(<Workspace />);
  expect(screen.getByRole("status")).toBeTruthy();
  fireEvent.change(await screen.findByLabelText("Username"), {
    target: { value: "demo" },
  });
  fireEvent.change(screen.getByLabelText("Password"), {
    target: { value: "rejected" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect((await screen.findByRole("alert")).textContent).toContain(
    "Check your username",
  );
  expect(mock.mock.calls[2][1].headers["X-CSRF-Token"]).toBe("nonce");
  expect(window.location.pathname).toBe("/login");
});
it("separates empty data from a backend failure", async () => {
  responses(Response.json(profile), Response.json({ items: [], more: false }));
  render(<Workspace />);
  await screen.findByText("No measurements yet.");
  cleanup();
  responses(Response.json(profile), new Response(null, { status: 503 }));
  render(<Workspace />);
  await screen.findByText(/Unable to load/);
});
it("shows a retry when the profile is unavailable", async () => {
  responses(new Response(null, { status: 503 }));
  render(<Workspace />);
  await screen.findByText(/Service unavailable/);
});
it("shows only selected records, with a source and a failed logout message", async () => {
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true;
  };
  const items = Array.from({ length: 9 }, (_, i) => ({
    id: String(i),
    label: i === 8 ? "Lab" : "Sensor",
    category: i === 8 ? "laboratory" : "wearable",
    code: i === 8 ? "test" : "other",
    value: String(i + 1),
    unit: "{steps}",
    observed_at: new Date(2026, 1, 10 - i).toISOString(),
    created_at: new Date().toISOString(),
    provenance: { method: "Device" },
    source_system: "Fixture device",
    source_record_id: "test-id",
  }));
  responses(
    Response.json(profile),
    Response.json({ items, more: false }),
    Response.json(items[0]),
    new Response(null, { status: 503 }),
  );
  render(<Workspace />);
  await screen.findByRole("img");
  fireEvent.click(screen.getByText("Show more"));
  fireEvent.click(
    screen.getByRole("button", { name: /Lab.*9 steps/, pressed: false }),
  );
  await screen.findByText(/At least two/);
  fireEvent.change(screen.getByLabelText("Filter measurements"), {
    target: { value: screen.getAllByRole("option")[1].getAttribute("value") },
  });
  fireEvent.click(
    screen.getByRole("button", { name: /Sensor.*Fixture device.*1 steps/ }),
  );
  await screen.findByText("test-id");
  fireEvent.click(screen.getByLabelText("Close details"));
  fireEvent.click(screen.getByText("Sign out"));
  await screen.findByText(/Sign-out failed/);
});
