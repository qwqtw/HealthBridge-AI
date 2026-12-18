import { useEffect, useRef, useState } from "react";
import {
  api,
  ApiError,
  sessionChanged,
  type Profile,
  type Reading,
  type Page,
} from "./api";
import { Brand, Login } from "./Login";

const format = (iso: string, full = false) =>
  new Date(iso).toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
    ...(full
      ? { hour: "2-digit", minute: "2-digit", timeZoneName: "short" }
      : {}),
  });
const number = (r: Reading) =>
  Number(r.value).toLocaleString("en-US", { maximumFractionDigits: 6 });
const unit = (r: Reading) =>
  r.unit === "/min" ? "bpm" : r.unit === "{steps}" ? "steps" : r.unit;
const keyOf = (r: Reading) =>
  [
    r.system,
    r.code,
    r.unit_system,
    r.unit,
    r.source_system,
    r.provenance.method,
  ].join("|");
function Icon({ kind }: { kind: string }) {
  const path =
    kind === "laboratory"
      ? "M12 3C10 7 5 12 5 15a7 7 0 0014 0c0-3-5-8-7-12zM8 15q0 3 3 3"
      : kind === "wearable"
        ? "M8 3q3 0 3 8H5Q4 3 8 3ZM6 14h5v2a2.5 2.5 0 01-5 0zM16 6q4 0 3 9h-6q0-9 3-9ZM13 18h5a2.5 2.5 0 01-5 0Z"
        : "M2 12h5l3-8 4 16 3-8h5";
  return (
    <span className="icon" data-type={kind}>
      <svg width="23" height="23" viewBox="0 0 24 24" aria-hidden="true">
        <path
          d={path}
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinejoin="round"
          strokeLinecap="round"
        />
      </svg>
    </span>
  );
}

function Trend({ rows }: { rows: Reading[] }) {
  const points = rows.slice(0, 12).reverse();
  const values = points.map((r) => Number(r.value));
  const min = Math.min(...values),
    max = Math.max(...values);
  const padding = Math.max((max - min) * 0.25, 1);
  const start = Date.parse(points[0].observed_at),
    end = Date.parse(points.at(-1)!.observed_at);
  if (points.length < 2 || end === start)
    return <p>At least two different dates are needed for a trend.</p>;
  const coords = points.map((r, i) => [
    10 + ((Date.parse(r.observed_at) - start) / (end - start)) * 620,
    145 - (135 * (values[i] - min + padding)) / (max - min + 2 * padding),
  ]);
  const path = coords.map(([x, y], i) => `${i ? "L" : "M"}${x},${y}`).join(" ");
  return (
    <div className="trend">
      <div className="scale">
        {[max + padding, (max + min) / 2, min - padding].map((v) => (
          <span key={v}>
            {v.toLocaleString("en-US", { maximumFractionDigits: 1 })}
          </span>
        ))}
      </div>
      <div>
        <svg
          viewBox="0 0 640 155"
          preserveAspectRatio="none"
          role="img"
          aria-label={`${rows[0].label}, ${points.length} readings from ${format(points[0].observed_at)} to ${format(rows[0].observed_at)}. Values in measurement history.`}
        >
          <defs>
            <linearGradient id="fade" x1="0" x2="0" y1="0" y2="1">
              <stop stopColor="#16a38a" stopOpacity=".21" />
              <stop offset="1" stopColor="#16a38a" stopOpacity="0" />
            </linearGradient>
          </defs>
          {[10, 43.75, 77.5, 111.25, 145].map((y) => (
            <path
              key={y}
              d={`M0 ${y}H640`}
              stroke="#dce9e6"
              strokeDasharray="4 4"
            />
          ))}
          <path d={path + " L630 150H10Z"} fill="url(#fade)" />
          <path
            d={path}
            fill="none"
            stroke="#00776b"
            strokeWidth="3"
            vectorEffect="non-scaling-stroke"
          />
          {coords.map(([x, y], i) => (
            <circle
              key={i}
              cx={x}
              cy={y}
              r={4}
              fill="white"
              stroke="#00776b"
              strokeWidth="2"
            >
              <title>
                {format(points[i].observed_at)} · {number(points[i])}{" "}
                {unit(points[i])}
              </title>
            </circle>
          ))}
        </svg>
        <div className="axis">
          {[points[0], points.at(-1)!].map((p) => (
            <span key={p.id}>{format(p.observed_at)}</span>
          ))}
        </div>
      </div>
    </div>
  );
}

function Detail({
  id,
  close,
  expired,
}: {
  id: string;
  close: () => void;
  expired: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [record, setRecord] = useState<Reading>();
  const [error, setError] = useState("");
  useEffect(() => {
    dialog.current?.showModal();
    let active = true;
    api<Reading>("/measurements/" + encodeURIComponent(id))
      .then((r) => {
        if (active) setRecord(r);
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof ApiError && err.status === 401) expired();
        else setError("This measurement is unavailable.");
      });
    return () => {
      active = false;
    };
  }, [id, expired]);
  return (
    <dialog ref={dialog} onCancel={close} aria-labelledby="detail-title">
      <div className="spread">
        <h2 id="detail-title">Measurement details</h2>
        <button aria-label="Close details" className="plain" onClick={close}>
          ✕
        </button>
      </div>
      {error ? (
        <p role="alert">{error}</p>
      ) : !record ? (
        <p role="status">Loading measurement…</p>
      ) : (
        <>
          <div className="highlight">
            <strong>{record.label}</strong>
            <h2>
              {number(record)} {unit(record)}
            </h2>
          </div>
          <dl>
            {[
              ["Observed", format(record.observed_at, true)],
              ...(record.period_start
                ? [["Period start", format(record.period_start, true)]]
                : []),
              ["Status", record.status],
              ["Clinical code", record.code],
              ["Coding system", record.system],
              ["Original unit", record.unit],
            ].map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
          <h3>Source & provenance</h3>
          <dl>
            {[
              ["Source", record.source_system],
              ["Source ID", record.source_record_id],
              ["Method", record.provenance.method],
              [
                "Origin",
                record.provenance.fixture + " v" + record.provenance.version,
              ],
              ["Recorded", format(record.created_at, true)],
            ].map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
        </>
      )}
    </dialog>
  );
}

function expired() {
  location.replace("/login?expired");
}

function Dashboard({ user }: { user: Profile }) {
  const [rows, setRows] = useState<Reading[]>([]);
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);
  const [selected, select] = useState("");
  const [filter, setFilter] = useState("");
  const [limit, setLimit] = useState(6);
  const [logoutError, setLogoutError] = useState(false);
  const [detail, setDetail] = useState(
    location.pathname.match(/^\/measurements\/([^/]+)$/)?.[1],
  );
  useEffect(() => {
    const timer = window.setTimeout(
      expired,
      Math.max(0, Date.parse(user.expires_at) - Date.now()),
    );
    let active = true;
    api<Page>("/measurements?limit=50")
      .then((p) => {
        if (active) setRows(p.items);
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof ApiError && err.status === 401) expired();
        else setFailed(true);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [user]);
  async function logout() {
    try {
      await api<void>("/auth/logout", {
        method: "POST",
        headers: { "X-CSRF-Token": user.csrf },
      });
    } catch (err) {
      if (!(err instanceof ApiError && err.status === 401)) {
        setLogoutError(true);
        return;
      }
    }
    sessionChanged();
    location.replace("/login");
  }
  const types = [...new Set(rows.map(keyOf))];
  const active = selected || types[0];
  const series = rows.filter((r) => keyOf(r) === active);
  const history = rows.filter((r) => !filter || keyOf(r) === filter);
  const open = (id?: string) => {
    window.history.replaceState(null, "", id ? "/measurements/" + id : "/");
    setDetail(id);
  };
  return (
    <>
      <header className="top">
        <div className="frame spread">
          <Brand />
          <div className="account">
            <span className="tag">Synthetic demo</span>
            <span className="avatar">
              {user.display_name
                .split(" ")
                .map((word) => word[0])
                .join("")}
            </span>
            <button className="plain" onClick={logout}>
              Sign out
            </button>
          </div>
        </div>
      </header>
      <main className="frame dashboard">
        {logoutError && (
          <p role="alert" className="error">
            Sign-out failed. Please try again.
          </p>
        )}
        <p className="eyebrow">My health</p>
        <h1>Welcome, {user.display_name.split(" ")[0]}</h1>
        {loading ? (
          <p role="status">Loading your measurements…</p>
        ) : failed ? (
          <p role="alert">
            Unable to load your measurements.{" "}
            <button className="plain" onClick={() => location.reload()}>
              Retry
            </button>
          </p>
        ) : !rows.length ? (
          <p>No measurements yet.</p>
        ) : (
          <>
            <div className="cards">
              {types.map((key) => {
                const r = rows.find((item) => keyOf(item) === key)!;
                return (
                  <button
                    key={key}
                    className="card"
                    aria-pressed={active === key}
                    onClick={() => select(key)}
                  >
                    <span className="pair">
                      <Icon kind={r.category} />
                      {r.label}
                    </span>
                    <span className="value">
                      {number(r)} <small>{unit(r)}</small>
                    </span>
                    <span className="muted">{format(r.observed_at)}</span>
                  </button>
                );
              })}
            </div>
            <section className="panel">
              <div className="spread">
                <h2>{series[0].label} trend</h2>
                <span className="muted">
                  {series[0].source_system} · {unit(series[0])}
                </span>
              </div>
              <Trend rows={series} />
            </section>
            <section className="panel history">
              <div className="spread">
                <h2>Measurement history</h2>
                <select
                  aria-label="Filter measurements"
                  value={filter}
                  onChange={(e) => {
                    setFilter(e.target.value);
                    setLimit(6);
                  }}
                >
                  <option value="">All measurements</option>
                  {types.map((key) => (
                    <option key={key} value={key}>
                      {rows.find((r) => keyOf(r) === key)!.label}
                    </option>
                  ))}
                </select>
              </div>
              <ul>
                {history.slice(0, limit).map((r) => (
                  <li key={r.id}>
                    <button
                      className="reading"
                      aria-label={`Open ${r.label}, ${format(r.observed_at)}, ${r.source_system}, ${number(r)} ${unit(r)}`}
                      onClick={() => open(r.id)}
                    >
                      <span className="pair">
                        <Icon kind={r.category} />
                        <span>
                          {r.label}
                          <small>{format(r.observed_at)}</small>
                        </span>
                      </span>
                      <span className="source">{r.source_system}</span>
                      <strong>
                        {number(r)} {unit(r)}
                      </strong>
                      <span aria-hidden="true">›</span>
                    </button>
                  </li>
                ))}
              </ul>
              {history.length > limit && (
                <button
                  className="plain more"
                  onClick={() => setLimit((n) => n + 6)}
                >
                  Show more
                </button>
              )}
            </section>
          </>
        )}
        <footer>
          Fictional measurements for demonstration only.{" "}
          <a href="/status">System status</a>
        </footer>
      </main>
      {detail && <Detail id={detail} close={() => open()} expired={expired} />}
    </>
  );
}

export function Workspace() {
  const [profile, setProfile] = useState<Profile | null>();
  const [error, setError] = useState(false);
  useEffect(() => {
    const channel =
      "BroadcastChannel" in window
        ? new BroadcastChannel("healthbridge-session")
        : null;
    if (channel) channel.onmessage = () => location.replace("/");
    const restored = (e: PageTransitionEvent) => {
      if (e.persisted) location.reload();
    };
    window.addEventListener("pageshow", restored);
    api<Profile>("/me")
      .then(setProfile)
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) {
          if (location.pathname !== "/login")
            window.history.replaceState(null, "", "/login");
          setProfile(null);
        } else setError(true);
      });
    return () => {
      channel?.close();
      window.removeEventListener("pageshow", restored);
    };
  }, []);
  if (error)
    return (
      <main className="notice" role="alert">
        Service unavailable.{" "}
        <button className="plain" onClick={() => location.reload()}>
          Retry
        </button>
      </main>
    );
  if (profile === undefined)
    return (
      <main className="notice" role="status">
        Opening HealthBridge…
      </main>
    );
  return profile ? (
    <Dashboard user={profile} />
  ) : (
    <Login expired={location.search === "?expired"} />
  );
}
