import { useEffect, useState } from "react";

type State = "Available" | "Unavailable" | "Unknown";
const services = [
  { name: "API service", path: "/health/live" },
  { name: "Database readiness", path: "/health/ready" },
];

async function probe(path: string, signal: AbortSignal): Promise<State> {
  try {
    const response = await fetch(path, { signal, cache: "no-store" });
    const data: unknown = await response.json();
    if (
      response.ok &&
      typeof data === "object" &&
      data &&
      "status" in data &&
      data.status === "ok"
    )
      return "Available";
    if (response.status === 503) return "Unavailable";
  } catch {
    /* Network errors cannot establish service health. */
  }
  return "Unknown";
}

export function Status() {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<{ states: State[]; time: Date } | null>(
    null,
  );
  useEffect(() => {
    const controller = new AbortController();
    const signal = AbortSignal.any([
      controller.signal,
      AbortSignal.timeout(6500),
    ]);
    Promise.all(services.map((s) => probe(s.path, signal))).then((states) => {
      if (!controller.signal.aborted) setResult({ states, time: new Date() });
    });
    return () => controller.abort();
  }, [attempt]);
  const healthy = result?.states.every((state) => state === "Available");
  return (
    <>
      <header>
        <div className="bar">
          <span className="brand">
            <svg width="34" height="34" viewBox="0 0 36 36" aria-hidden="true">
              <rect width="36" height="36" rx="10" fill="#007766" />
              <path
                d="M7 26V10m22 0v16M7 16q11-10 22 0M7 22h6l3-5 4 9 3-4h6"
                fill="none"
                stroke="white"
                strokeWidth="2.3"
                strokeLinejoin="round"
                strokeLinecap="round"
              />
            </svg>
            HealthBridge AI
          </span>
          <a href="/docs">API docs ↗</a>
        </div>
      </header>
      <main>
        <p className="label">Developer workspace</p>
        <h1>System status</h1>
        <section aria-label="Service checks">
          <div className="summary" data-healthy={healthy}>
            <h2 role="status">
              {!result
                ? "Checking services…"
                : healthy
                  ? "All services available"
                  : "Service checks incomplete"}
            </h2>
            <button
              disabled={!result}
              onClick={() => {
                setResult(null);
                setAttempt((n) => n + 1);
              }}
            >
              Check again
            </button>
          </div>
          {services.map((service, i) => (
            <div key={service.path} className="row">
              <div>
                <strong>{service.name}</strong>
                <code>GET {service.path}</code>
              </div>
              <span className="state" data-state={result?.states[i]}>
                {result?.states[i] ?? "Checking"}
              </span>
            </div>
          ))}
        </section>
        <footer>
          <span>
            {result
              ? "Last checked " + result.time.toLocaleTimeString()
              : "Waiting for response"}
          </span>
          <a href="/openapi.json">OpenAPI schema</a>
        </footer>
      </main>
    </>
  );
}
