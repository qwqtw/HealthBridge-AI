import { useState, type FormEvent } from "react";
import { ApiError, sessionChanged, signIn } from "./api";

export function Brand() {
  return (
    <span className="brand">
      <svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true">
        <rect width="36" height="36" rx="11" fill="#087567" />
        <path
          d="M7 26V10m22 0v16M7 16q11-10 22 0M7 22h6l3-5 4 9 3-4h6"
          fill="none"
          stroke="white"
          strokeWidth="2.3"
          strokeLinejoin="round"
          strokeLinecap="round"
        />
      </svg>
      HealthBridge <b>AI</b>
    </span>
  );
}

export function Login({ expired }: { expired: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setBusy(true);
    const form = new FormData(e.currentTarget);
    try {
      await signIn(
        String(form.get("username")).trim().toLowerCase(),
        String(form.get("password")),
      );
      sessionChanged();
      location.replace("/");
    } catch (err) {
      setError(
        err instanceof ApiError && [401, 422].includes(err.status)
          ? "Check your username and password."
          : err instanceof ApiError && err.status === 429
            ? "Too many attempts. Try again in a minute."
            : "Sign-in unavailable. Please try again.",
      );
      setBusy(false);
    }
  }
  return (
    <main className="welcome">
      <div className="scene">
        <div className="brandbox">
          <Brand />
        </div>
        <div className="pitch">
          <span className="eyebrow">Personal health workspace</span>
          <h1>
            Your health data,
            <br />
            in one place.
          </h1>
          <p>
            See your measurements over time and follow each reading back to its
            source.
          </p>
        </div>
        <svg
          className="land"
          viewBox="0 0 680 340"
          preserveAspectRatio="xMidYMax slice"
          aria-hidden="true"
        >
          <circle cx="480" cy="111" r="79" fill="#ffd596" />
          <path
            fill="#80c5ae"
            d="M0 109Q85 26 184 113T352 134T522 155T680 89V340H0Z"
          />
          <path
            fill="#359886"
            d="M0 189Q171 74 277 178T465 180T680 151V340H0Z"
          />
          <path
            fill="#0b685e"
            d="M0 165Q91 166 225 228L473 245Q565 170 680 161V340H0Z"
          />
          <path fill="#5cad9e" d="M0 259Q165 232 347 239T680 253V340H0Z" />
          <g stroke="#e7f7df" fill="none">
            <path strokeWidth="7" d="M-10 193H700M140 214V65M516 214V65" />
            <path
              strokeWidth="3"
              d="M0 144Q104 124 140 76Q330 269 516 76Q560 128 680 155"
            />
            {Array.from({ length: 11 }, (_, i) => (
              <path
                strokeWidth="2"
                key={i}
                d={`M${140 + i * 37.6} ${76 + 3.86 * i * (10 - i)}V193`}
              />
            ))}
          </g>
          <path
            fill="#114c48"
            d="M0 237Q108 220 175 254T289 340H0ZM680 221Q531 242 412 340H680Z"
          />
          <path
            stroke="#d1e9cb"
            strokeWidth="3"
            d="M238 258h114m22 14h69m-150 16h78m-55 22h105"
          />
        </svg>
      </div>
      <div className="credentials">
        <form onSubmit={submit}>
          <span className="tag">Synthetic demo</span>
          <h2>Sign in</h2>
          <p>Use your local demo account to continue.</p>
          {expired && <p role="status">Your session ended. Sign in again.</p>}
          <label>
            Username
            <input
              name="username"
              autoComplete="username"
              autoCapitalize="none"
              required
              maxLength={64}
            />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete="current-password"
              required
              maxLength={256}
            />
          </label>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          <button className="primary" disabled={busy}>
            {busy ? "Signing in…" : "Sign in"} <span aria-hidden="true">→</span>
          </button>
          <p className="fine">
            This private workspace uses fictional records. Do not enter personal
            health information.
          </p>
        </form>
      </div>
    </main>
  );
}
