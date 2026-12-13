import {
  useState,
  useEffect,
  useRef,
  type FormEvent,
  type ReactNode,
} from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  LayoutDashboard,
  WalletCards,
  ArrowLeftRight,
  ShieldCheck,
  Bell,
  ChartSpline,
  Network,
  Radio,
  BookOpen,
  Settings2,
  LogOut,
  Menu,
  Plus,
  X,
  ArrowUpRight,
  FileKey,
  CircleAlert,
  ScanLine,
  LockKeyhole,
  SlidersHorizontal,
  ShieldAlert,
  type LucideIcon,
} from "lucide-react";
import { Brand, Lessons } from "./Public";
import {
  api,
  read,
  sats,
  date,
  short,
  type User,
  type Status,
  type Stats,
  type Output,
  type Watch,
  type Notice,
  type Report,
  type Indicator,
  type Draft,
  type Audit,
} from "./service";

const nav: [string, string, LucideIcon][] = [
  ["overview", "Overview", LayoutDashboard],
  ["wallets", "Wallets", WalletCards],
  ["transactions", "Transactions", ArrowLeftRight],
  ["quarantine", "Quarantine", ShieldCheck],
  ["builder", "Unsigned builder", FileKey],
  ["analytics", "Analytics", ChartSpline],
  ["graph", "Output graph", Network],
  ["alerts", "Alerts", Bell],
  ["threats", "Threat reports", Radio],
  ["learn", "Learn", BookOpen],
  ["settings", "Settings", Settings2],
  ["admin", "Administration", SlidersHorizontal],
];
const writable = ["confirmed", "unconfirmed"];
const empty = (s: string) => <p className="empty">{s}</p>;
function Dialog({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog ref={ref} aria-label={title} onCancel={close}>
      <div className="row">
        <h2>{title}</h2>
        <button className="icon" aria-label="Close" onClick={close}>
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}

function Metrics({ stats }: { stats: Stats }) {
  return (
    <div className="metrics">
      {[
        ["Watched balance", sats(stats.balance), WalletCards],
        ["Unspent outputs", stats.count, ScanLine],
        ["Review suggested", stats.flagged, CircleAlert],
        ["Quarantined", sats(stats.held), LockKeyhole],
      ].map(([label, n, Icon]) => (
        <article className="panel" key={String(label)}>
          <div className="row">
            <span>{String(label)}</span>
            {typeof Icon !== "number" && typeof Icon !== "string" && (
              <Icon size={19} />
            )}
          </div>
          <strong>{String(n)}</strong>
        </article>
      ))}
    </div>
  );
}

function Chart({
  outputs,
  threshold,
}: {
  outputs: Output[];
  threshold: number;
}) {
  const recent = outputs.slice(0, 22).reverse();
  return (
    <section className="panel">
      <div className="row">
        <h2>Risk by output</h2>
        <small>Oldest to newest · 0–100</small>
      </div>
      <div className="bars">
        {recent.map((o) => (
          <div key={o.key}>
            <span>{o.risk.score}</span>
            <i
              className={o.risk.score >= threshold ? "review" : ""}
              style={{ height: Math.max(2, o.risk.score) + "%" }}
              title={short(o.txid) + " · " + o.risk.score}
            />
          </div>
        ))}
      </div>
      <small>
        Showing {recent.length} receipts on this page. Amber indicates a score
        of {threshold} or more.
      </small>
    </section>
  );
}

export function Workspace({
  user,
  page,
  status,
}: {
  user: User;
  page: string;
  status: Status;
}) {
  const client = useQueryClient(),
    staff = user.role !== "user",
    admin = user.role === "admin";
  const menu = nav.filter(([key]) => key !== "admin" || admin);
  const [active, title] = menu.find(([key]) => key === page) ?? menu[0];
  const [chosen, choose] = useState(0),
    [mobile, toggle] = useState(false),
    [offset, paginate] = useState(0);
  const [modal, show] = useState(""),
    [detail, inspect] = useState<Output>(),
    [draft, setDraft] = useState<Draft>();
  const [busy, setBusy] = useState(false),
    [err, setErr] = useState(""),
    [stream, setStream] = useState(false);
  const [reportId, setReportId] = useState("");
  const watches = read<Watch[]>("wallets", true, 6000),
    overview = read<Stats>("analytics/overview", true, 6000);
  const wallet =
      watches.data?.find((w) => w.id === chosen) ?? watches.data?.[0],
    stats = overview.data;
  const history = read<Output[]>(
    "wallets/" + wallet?.id + "/transactions?limit=101&offset=" + offset,
    !!wallet?.synced,
    10000,
  );
  const notices = read<Notice[]>("notifications", true, 20000);
  const reports = read<Report[]>("threat-reports", active === "threats");
  const indicators = read<Indicator[]>("threats", active === "threats");
  const audit = read<Audit[]>("admin/audit", active === "admin" && admin);
  const all = history.data?.slice(0, 100) ?? [],
    threshold = stats?.threshold ?? 50;
  const outputs =
    active === "quarantine"
      ? all.filter((o) => o.quarantine)
      : active === "overview"
        ? all.slice(0, 5)
        : all;
  const failed = [
    watches,
    overview,
    history,
    notices,
    indicators,
    reports,
    audit,
  ].find((q) => q.isError);
  useEffect(() => {
    toggle(false);
    paginate(0);
    show("");
    setDraft(undefined);
    setErr("");
  }, [active, chosen]);
  useEffect(() => {
    let timer: number | undefined;
    let source: EventSource;
    const connect = () => {
      source?.close();
      source = new EventSource("/api/v1/events");
      source.onopen = () => setStream(true);
      source.onerror = () => setStream(false);
      source.onmessage = () => {
        if (!timer)
          timer = window.setTimeout(() => {
            timer = undefined;
            void client.invalidateQueries();
          }, 150);
      };
    };
    connect();
    window.addEventListener("session-renewed", connect);
    const tick = window.setInterval(() => {
      api<User>("auth/me").catch(() => {});
    }, 60000);
    return () => {
      window.removeEventListener("session-renewed", connect);
      source.close();
      clearInterval(tick);
      clearTimeout(timer);
    };
  }, [client]);
  function close() {
    show("");
    setErr("");
  }
  function submit<T = unknown>(
    path: string,
    data: unknown,
    method = "POST",
    after?: (result: T) => void,
  ) {
    if (busy) return;
    setBusy(true);
    setErr("");
    api<T>(path, method, data)
      .then((r) => {
        close();
        after?.(r);
        void client.invalidateQueries();
      })
      .catch((e) => setErr(e.message))
      .finally(() => setBusy(false));
  }
  function form(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    return Object.fromEntries(new FormData(e.currentTarget));
  }
  function add() {
    setErr("");
    show("add");
  }
  function review(o: Output) {
    inspect(o);
    setErr("");
    show("detail");
  }
  function hold(o: Output) {
    if (o.quarantine) submit("quarantine/" + o.quarantine + "/release", {});
    else submit("quarantine", { wallet: wallet?.id, output: o.key });
  }
  const error = err && <p role="alert">{err}</p>;
  const addButton = (
    <button onClick={add} className="btn primary">
      <Plus size={18} />
      Add wallet
    </button>
  );
  const synced = stats?.fresh && wallet?.synced;
  const picker = wallet && (
    <select
      aria-label="Current wallet"
      value={wallet.id}
      onChange={(e) => choose(Number(e.target.value))}
    >
      {watches.data?.map((w) => (
        <option key={w.id} value={w.id}>
          {w.label}
        </option>
      ))}
    </select>
  );
  const more = offset > 0 || (history.data?.length ?? 0) > 100;
  const pages = more && active !== "overview" && (
    <div className="row">
      <button
        className="btn"
        disabled={!offset}
        onClick={() => paginate(offset - 100)}
      >
        Previous
      </button>
      <small>Page {offset / 100 + 1}</small>
      <button
        className="btn"
        disabled={(history.data?.length ?? 0) <= 100}
        onClick={() => paginate(offset + 100)}
      >
        Next
      </button>
    </div>
  );
  const table = (
    <section className="panel table">
      <div className="row">
        <h2>
          {active === "quarantine"
            ? "Excluded outputs"
            : active === "overview"
              ? "Recent transactions"
              : "Transaction outputs"}
        </h2>
        {active === "overview" && <a href="#transactions">View all ↗</a>}
      </div>
      {outputs.length ? (
        <div className="txs">
          <div className="tx headings">
            <span>Transaction</span>
            <span>Amount</span>
            <span>Score</span>
            <span>Status</span>
            <span>Details</span>
          </div>
          {outputs.map((o) => (
            <button
              type="button"
              className="tx"
              key={o.key}
              onClick={() => review(o)}
            >
              <span>
                <code>
                  {short(o.txid)}:{o.vout}
                </code>
                <small>{date(o.seen)}</small>
              </span>
              <strong>{sats(o.sats)}</strong>
              <span className={o.risk.score >= threshold ? "amber" : "cyan"}>
                {o.risk.score}/100
              </span>
              <span>{o.quarantine ? "Quarantined" : o.state}</span>
              <ArrowUpRight size={16} />
            </button>
          ))}
        </div>
      ) : (
        empty(
          history.isPending
            ? "Loading outputs…"
            : active === "quarantine"
              ? "No exclusions on this page. Select a transaction to quarantine an output."
              : "No receipts to display.",
        )
      )}
    </section>
  );
  return (
    <div className="shell">
      <aside className={mobile ? "open" : ""}>
        <div className="row">
          <Brand />
          <button
            aria-label="Close navigation"
            className="icon mobile"
            onClick={() => toggle(false)}
          >
            <X />
          </button>
        </div>
        <nav>
          {menu.map(([key, label, Icon]) => (
            <a
              key={key}
              onClick={() => toggle(false)}
              href={"#" + key}
              aria-current={active === key ? "page" : undefined}
            >
              <Icon size={18} />
              {label}
            </a>
          ))}
        </nav>
        <div className="profile">
          <small>{user.email}</small>
          <button
            className="link"
            onClick={() =>
              submit("auth/logout", {}, "POST", () =>
                window.dispatchEvent(new Event("session-ended")),
              )
            }
          >
            <LogOut size={16} />
            Sign out
          </button>
        </div>
      </aside>
      {mobile && (
        <button
          className="scrim"
          aria-label="Dismiss navigation"
          onClick={() => toggle(false)}
        />
      )}
      <div className="desk">
        <header className="top">
          <button
            aria-label="Open navigation"
            className="icon mobile"
            onClick={() => toggle(true)}
          >
            <Menu />
          </button>
          <span className="tag">
            {status.mode === "demo"
              ? "Demo · Synthetic data"
              : "Bitcoin · Regtest"}
          </span>
          <small className={stats?.fresh ? "cyan" : "amber"}>
            {stats?.fresh ? "Synced · #" + stats.height : "Provider stale"}
          </small>
          <a className="icon" aria-label="Open alerts" href="#alerts">
            <Bell size={19} />
          </a>
        </header>
        <main>
          <div className="row page-title">
            <h1>{title}</h1>
            <div className="actions">
              {[
                "overview",
                "transactions",
                "builder",
                "graph",
                "analytics",
                "quarantine",
              ].includes(active) && picker}
              {["wallets", "overview"].includes(active) && addButton}
            </div>
          </div>
          {failed && (
            <div role="alert">
              Could not load data.{" "}
              <button
                className="link"
                onClick={() => client.invalidateQueries()}
              >
                Retry
              </button>
            </div>
          )}
          {!modal && error}
          {stats && !stats.fresh && (
            <p className="warning">
              Synchronization unavailable. Last good snapshot{" "}
              {stats.updated ? date(stats.updated) : "pending"}. Building is
              disabled.
            </p>
          )}
          {["analytics", "overview"].includes(active) && stats && (
            <>
              <small>
                Across all watches · Unspent amounts include unconfirmed and
                immature receipts
              </small>
              <Metrics stats={stats} />
            </>
          )}
          {[
            "overview",
            "wallets",
            "transactions",
            "quarantine",
            "analytics",
            "graph",
            "builder",
          ].includes(active) &&
            !wallet && (
              <section className="panel welcome">
                <ScanLine size={36} />
                <h2>
                  {watches.isPending
                    ? "Loading watches…"
                    : "Watch your first address"}
                </h2>
                <p>
                  Add a public P2WPKH address from your isolated regtest
                  environment. Never enter a seed phrase or private key.
                </p>
                {!watches.isPending && (
                  <button className="btn" onClick={add}>
                    Add a watch
                  </button>
                )}
              </section>
            )}
          {active === "wallets" &&
            watches.data?.map((w) => (
              <section key={w.id} className="panel">
                <div className="row">
                  <h2>{w.label}</h2>
                  <span className="tag">
                    {w.synced ? "Tracked" : "Sync pending"}
                  </span>
                </div>
                <code>{w.address}</code>
                <div className="actions">
                  <a
                    href="#transactions"
                    className="btn"
                    onClick={() => choose(w.id)}
                  >
                    View outputs
                  </a>
                  <button
                    className="link"
                    onClick={() => {
                      setErr("");
                      show("remove" + w.id);
                    }}
                  >
                    Remove watch
                  </button>
                </div>
              </section>
            ))}
          {wallet &&
            [
              "overview",
              "transactions",
              "quarantine",
              "analytics",
              "graph",
              "builder",
            ].includes(active) && (
              <>
                <div className="row">
                  <h2>{wallet.label}</h2>
                  <code>{short(wallet.address)}</code>
                </div>
                {!wallet.synced ? (
                  <p role="status">Awaiting the first provider snapshot…</p>
                ) : (
                  <>
                    {["overview", "analytics"].includes(active) &&
                      all.length > 0 && (
                        <Chart outputs={all} threshold={threshold} />
                      )}
                    {active === "quarantine" && (
                      <p>
                        Exclusions apply only to plans built here. They persist
                        until released or the watch is removed.
                      </p>
                    )}
                    {[
                      "overview",
                      "transactions",
                      "quarantine",
                      "analytics",
                    ].includes(active) && table}
                    {active === "graph" && (
                      <section className="panel graph">
                        <h2>Receipts to this address</h2>
                        <p>
                          Each line links a transaction output to the selected
                          watch. No sender identity is inferred.
                        </p>
                        {!all.length && empty("No receipts on this page.")}
                        {all.map((o) => (
                          <button key={o.key} onClick={() => review(o)}>
                            <code>
                              {short(o.txid)}:{o.vout}
                            </code>
                            <span>{sats(o.sats)}</span>
                            <b>{wallet.label}</b>
                          </button>
                        ))}
                      </section>
                    )}
                    {active === "builder" && (
                      <section className="panel">
                        <h2>Prepare an unsigned PSBT</h2>
                        <p>
                          Only mature confirmed outputs outside quarantine are
                          eligible. Change returns to this watch, which can link
                          receipts. The plan is unsigned and does not reserve
                          inputs.
                        </p>
                        <form
                          className="form"
                          onChange={() => setDraft(undefined)}
                          onSubmit={(e) => {
                            const d = form(e);
                            setDraft(undefined);
                            submit(
                              "transactions/unsigned",
                              {
                                wallet: wallet.id,
                                destination: d.destination,
                                amount: Number(d.amount),
                                fee: Number(d.fee),
                              },
                              "POST",
                              setDraft,
                            );
                          }}
                        >
                          <label>
                            Destination address
                            <input
                              name="destination"
                              required
                              defaultValue={status.target ?? ""}
                              placeholder="bcrt1q…"
                            />
                          </label>
                          <label>
                            Amount in satoshis
                            <input
                              name="amount"
                              required
                              type="number"
                              min="294"
                              step="1"
                            />
                          </label>
                          <label>
                            Absolute fee in satoshis
                            <input
                              name="fee"
                              required
                              type="number"
                              min="1"
                              max="100000"
                              step="1"
                            />
                          </label>
                          {!synced && (
                            <small>Wait for fresh data to build.</small>
                          )}
                          <button
                            className="btn primary"
                            disabled={busy || !synced}
                          >
                            Build unsigned plan
                          </button>
                        </form>
                        {draft && (
                          <div className="form">
                            <h3>
                              Unsigned plan · {draft.inputs.length} inputs
                            </h3>
                            <p>
                              {sats(draft.amount)} to destination ·{" "}
                              {sats(draft.fee)} fee · {sats(draft.change)}{" "}
                              change
                            </p>
                            {draft.inputs.map((k) => (
                              <code key={k}>{k}</code>
                            ))}
                            <label>
                              Unsigned PSBT
                              <textarea readOnly value={draft.psbt} />
                            </label>
                          </div>
                        )}
                      </section>
                    )}
                    {active !== "builder" && pages}
                  </>
                )}
              </>
            )}
          {active === "alerts" && (
            <section className="panel">
              <div className="row">
                <h2>Event history</h2>
                <small>
                  {stream
                    ? "Stream connected"
                    : "Reconnecting · polling enabled"}
                </small>
              </div>
              {notices.data?.map((n) => (
                <article className="list" key={n.id}>
                  <strong>{n.message}</strong>
                  <code>{short(n.output)}</code>
                  <small>{date(n.created)}</small>
                </article>
              ))}
              {!notices.data?.length && empty("No alerts yet.")}
            </section>
          )}
          {active === "learn" && <Lessons />}
          {active === "settings" && (
            <section className="panel">
              <h2>Account</h2>
              <p>
                {user.email} · {user.role} · Account #{user.id}
              </p>
              <p>
                Watch-only · {status.mode} · Rule threshold {threshold}/100
              </p>
              <p>
                Removing a watch deletes its exclusions and alerts. Reports are
                retained separately. Local audit events expire after 90 days.
              </p>
              <a href="#wallets">Manage watches →</a>
            </section>
          )}
          {active === "threats" && (
            <>
              <section className="panel">
                <h2>Submit for review</h2>
                <p>
                  Evidence is visible to reviewers. Omit identities, secrets and
                  private wallet information.
                </p>
                <form
                  className="form"
                  onSubmit={(e) =>
                    submit("threat-reports", form(e), "POST", () =>
                      setReportId(""),
                    )
                  }
                >
                  <label>
                    Transaction ID
                    <input
                      required
                      name="txid"
                      pattern="[0-9a-f]{64}"
                      value={reportId}
                      onChange={(e) => setReportId(e.target.value)}
                    />
                  </label>
                  <label>
                    Evidence
                    <textarea
                      required
                      minLength={12}
                      maxLength={1500}
                      name="evidence"
                    />
                  </label>
                  <button className="btn primary" disabled={busy}>
                    Submit report
                  </button>
                </form>
              </section>
              <section className="panel">
                <h2>{staff ? "Moderation queue" : "My reports"}</h2>
                {reports.data?.map((r) => (
                  <article className="list" key={r.id}>
                    <code>{r.txid}</code>
                    <strong>{r.status}</strong>
                    <p>{r.evidence}</p>
                    {staff && !r.own && (
                      <div className="actions">
                        {(r.status === "pending"
                          ? ["published", "rejected"]
                          : r.status === "published"
                            ? ["withdrawn"]
                            : []
                        ).map((s) => (
                          <button
                            className="btn"
                            key={s}
                            disabled={busy}
                            onClick={() =>
                              submit(
                                "admin/threat-reports/" + r.id,
                                { status: s },
                                "PATCH",
                              )
                            }
                          >
                            {s === "published"
                              ? "Publish indicator"
                              : s === "rejected"
                                ? "Reject"
                                : "Withdraw"}
                          </button>
                        ))}
                      </div>
                    )}
                  </article>
                ))}
                {!reports.data?.length && empty("No reports yet.")}
              </section>
              <section className="panel">
                <h2>Reviewed indicators</h2>
                <p>
                  These transactions warrant review. A match does not prove
                  malicious intent.
                </p>
                {indicators.data?.map((r) => (
                  <article className="list" key={r.txid}>
                    <code>{r.txid}</code>
                    <small>{date(r.reviewed)}</small>
                  </article>
                ))}
                {!indicators.data?.length && empty("No published indicators.")}
              </section>
            </>
          )}
          {active === "admin" && admin && (
            <>
              <section className="panel">
                <form
                  className="form"
                  onSubmit={(e) =>
                    submit(
                      "admin/policy",
                      { threshold: Number(form(e).threshold) },
                      "PATCH",
                    )
                  }
                >
                  <label>
                    Review threshold
                    <input
                      type="number"
                      name="threshold"
                      min="30"
                      max="100"
                      required
                      key={threshold}
                      defaultValue={threshold}
                    />
                  </label>
                  <button className="btn">Update policy</button>
                </form>
              </section>
              <section className="panel">
                <h2>Audit log</h2>
                {audit.data?.map((a) => (
                  <article key={a.id} className="list">
                    {a.action} · {a.resource}
                    <small>{date(a.created)}</small>
                  </article>
                ))}
              </section>
            </>
          )}
        </main>
      </div>
      {modal === "add" && (
        <Dialog title="Add wallet" close={close}>
          <p>
            Watch only public regtest addresses you are authorized to monitor.
          </p>
          <form
            className="form"
            onSubmit={(e) =>
              submit("wallets", form(e), "POST", (w: Watch) => choose(w.id))
            }
          >
            <label>
              Wallet name
              <input
                name="label"
                required
                maxLength={60}
                placeholder="Research wallet"
              />
            </label>
            <label>
              Public address
              <input
                name="address"
                required
                maxLength={90}
                defaultValue={status.fixture ?? ""}
                placeholder="bcrt1q…"
              />
            </label>
            {status.fixture && (
              <small>Synthetic demo address provided. No real funds.</small>
            )}
            {error}
            <button className="btn primary" disabled={busy}>
              Start watching
            </button>
          </form>
        </Dialog>
      )}
      {modal.startsWith("remove") && (
        <Dialog title="Remove this watch?" close={close}>
          <p>
            Alerts and local quarantine choices for{" "}
            {watches.data?.find((w) => w.id === Number(modal.slice(6)))?.label}{" "}
            will be deleted.
          </p>
          {error}
          <button
            className="btn"
            disabled={busy}
            onClick={() =>
              submit("wallets/" + modal.slice(6), undefined, "DELETE")
            }
          >
            Confirm removal
          </button>
        </Dialog>
      )}
      {modal === "detail" && detail && (
        <Dialog title="Output details" close={close}>
          <code>
            {detail.txid}:{detail.vout}
          </code>
          <div className="row">
            <h3>{sats(detail.sats)}</h3>
            <span>
              {detail.state} ·{" "}
              {detail.height ? "#" + detail.height : "No block"}
            </span>
          </div>
          <h3 className="cyan">Rule score {detail.risk.score}/100</h3>
          <ul>
            {detail.risk.reasons.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
          <small>{detail.risk.version} · Score is not a probability.</small>
          <p>
            Quarantine only affects the DustGuard builder. It cannot prevent
            spending in external wallets.
          </p>
          {error}
          <div className="actions">
            {(detail.quarantine || writable.includes(detail.state)) && (
              <button
                className="btn primary"
                disabled={busy}
                onClick={() => hold(detail)}
              >
                <ShieldAlert size={17} />
                {detail.quarantine ? "Release" : "Quarantine output"}
              </button>
            )}
            <a
              href="#threats"
              onClick={() => {
                setReportId(detail.txid);
                close();
              }}
            >
              Report
            </a>
          </div>
        </Dialog>
      )}
    </div>
  );
}
