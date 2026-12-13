import { useState, type FormEvent } from "react";
import {
  ArrowRight,
  ChartNoAxesCombined,
  ShieldCheck,
  ScanLine,
  ChevronLeft,
  Eye,
  EyeOff,
} from "lucide-react";
import { api, type User } from "./service";
import { Orbit } from "./Orbit";

export function Brand() {
  return (
    <a className="brand" href="#home">
      <img src="/mark.svg" alt="" width="33" />
      DustGuard
    </a>
  );
}

export const lessons = [
  [
    "What is Bitcoin dust?",
    "Very small outputs may cost more to spend than they’re worth. Legitimate change, donations and test payments can also be small. A tiny amount alone cannot establish intent.",
  ],
  [
    "How can spending affect privacy?",
    "Combining inputs may suggest an association between previously separate addresses. These patterns are uncertain. DustGuard does not identify the people behind addresses.",
  ],
  [
    "What does quarantine do?",
    "Quarantine keeps a selected output out of the unsigned plans built here. It does not move coins or restrict spending in external wallets. Review the inputs again in any external tool.",
  ],
  [
    "How do I interpret the score?",
    "Rule points reflect output size, fan-out, repeated small payments and reviewed indicators. They are signals for review, not probabilities. No automated finding publishes a threat label.",
  ],
];
export function Lessons() {
  return (
    <div className="lessons">
      {lessons.map(([q, a]) => (
        <details key={q}>
          <summary>{q}</summary>
          <p>{a}</p>
        </details>
      ))}
    </div>
  );
}

export function Public({
  page,
  done,
  mode,
}: {
  page: string;
  done: (u: User) => void;
  mode?: string;
}) {
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [show, setShow] = useState(false);
  const login = page === "login",
    register = page === "register";
  async function sign(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setBusy(true);
    const body = Object.fromEntries(new FormData(e.currentTarget));
    try {
      done(
        await api<User>(login ? "auth/login" : "auth/register", "POST", body),
      );
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  if (login || register)
    return (
      <main className="auth">
        <Brand />
        <form onSubmit={sign} className="panel form">
          <a className="back" href="#home">
            <ChevronLeft size={16} /> Back to home
          </a>
          <h1>{login ? "Welcome back" : "Create your account"}</h1>
          <p>
            {mode === "demo"
              ? "Demo workspace · Synthetic data only"
              : "Private workspace · Bitcoin regtest only"}
          </p>
          <label>
            Email address
            <input
              required
              name="email"
              type="email"
              autoComplete="email"
              placeholder="you@example.com"
            />
          </label>
          <label>
            Password
            <span className="password">
              <input
                required
                name="password"
                type={show ? "text" : "password"}
                minLength={12}
                maxLength={128}
                autoComplete={login ? "current-password" : "new-password"}
                placeholder="At least 12 characters"
              />
              <button
                type="button"
                className="icon"
                aria-label={show ? "Hide password" : "Show password"}
                onClick={() => setShow(!show)}
              >
                {show ? <EyeOff /> : <Eye />}
              </button>
            </span>
          </label>
          {error && <p role="alert">{error}</p>}
          <button disabled={busy} className="btn primary">
            {busy ? "Please wait…" : login ? "Sign in" : "Create account"}
            <ArrowRight size={18} />
          </button>
          <p>
            {login ? "New to DustGuard?" : "Already registered?"}{" "}
            <a href={login ? "#register" : "#login"}>
              {login ? "Create an account" : "Sign in"}
            </a>
          </p>
        </form>
      </main>
    );
  return (
    <div className="landing">
      <header className="publicbar">
        <Brand />
        <nav>
          <a href="#features">Features</a>
          <a href="#learn">Learn</a>
        </nav>
        <div className="actions">
          <a href="#login">Sign in</a>
          <a className="btn primary" href="#register">
            Get started <ArrowRight size={16} />
          </a>
        </div>
      </header>
      <main>
        <section className="hero">
          <div className="hero-copy">
            <div className="eyebrow">
              <span className="pulse" /> BITCOIN PRIVACY MONITOR
            </div>
            <h1>
              Spot the dust.
              <br />
              <em>
                Guard your
                <br className="break" /> privacy.
              </em>
            </h1>
            <p>
              Track Bitcoin receipts, review suspicious outputs, and exclude
              them from your next plan.
            </p>
            <div className="actions">
              <a className="btn primary" href="#register">
                Start monitoring <ArrowRight size={19} />
              </a>
              <a className="btn" href="#learn">
                How it works
              </a>
            </div>
            <small>
              <ShieldCheck size={16} />
              Watch-only · No private keys ·{" "}
              {mode === "demo"
                ? "Synthetic demo"
                : mode
                  ? "Regtest only"
                  : "Checking provider"}
            </small>
          </div>
          <Orbit />
        </section>
        <section id="features" className="features">
          {[
            [
              ScanLine,
              "Monitor outputs",
              "Follow receipts, confirmation status and changes to watched addresses.",
            ],
            [
              ChartNoAxesCombined,
              "Understand risk",
              "See the signals behind each score before you decide what to do.",
            ],
            [
              ShieldCheck,
              "Quarantine dust",
              "Exclude selected outputs from unsigned plans you create in DustGuard.",
            ],
          ].map(([Icon, title, text]) => (
            <article key={String(title)}>
              <Icon size={26} />
              <h2>{String(title)}</h2>
              <p>{String(text)}</p>
            </article>
          ))}
        </section>
        <section id="learn" className="learn">
          <div>
            <span className="eyebrow">FIELD GUIDE</span>
            <h2>Bitcoin dust, explained.</h2>
          </div>
          <Lessons />
        </section>
      </main>
      <footer>
        <Brand />
        <small>Local watch-only workspace</small>
      </footer>
    </div>
  );
}
