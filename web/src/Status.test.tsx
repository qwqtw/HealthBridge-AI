import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Status } from "./Status";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
it("shows readiness failure and clears stale results on retry", async () => {
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ status: "ok" }))
    .mockResolvedValueOnce(
      Response.json({ code: "unavailable" }, { status: 503 }),
    )
    .mockImplementation(() => Promise.resolve(Response.json({ status: "ok" })));
  vi.stubGlobal("fetch", fetcher);
  render(<Status />);
  expect(screen.getByText("Checking services…")).toBeTruthy();
  await screen.findByText("Unavailable");
  expect(fetcher.mock.calls.map((call) => call[0])).toEqual([
    "/health/live",
    "/health/ready",
  ]);
  fireEvent.click(screen.getByRole("button"));
  expect(screen.queryByText("Unavailable")).toBeNull();
  await screen.findByText("All services available");
});
it("does not report success for an unreachable or malformed probe", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockRejectedValueOnce(new Error())
      .mockResolvedValueOnce(Response.json({})),
  );
  render(<Status />);
  expect(await screen.findAllByText("Unknown")).toHaveLength(2);
});
