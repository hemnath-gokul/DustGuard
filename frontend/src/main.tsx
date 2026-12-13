import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import "@fontsource-variable/inter/index.css";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "./style.css";
import { Public } from "./Public";
import { Workspace } from "./Workspace";
import { api, read, type Status, type User } from "./service";

const client = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false } },
});
function App() {
  const [user, setUser] = useState<User | null | undefined>(),
    [page, setPage] = useState(location.hash.slice(1) || "home");
  const status = read<Status>("health", true, 20000);
  useEffect(() => {
    const navigate = () => {
      const next = location.hash.slice(1) || "home";
      setPage(next);
      requestAnimationFrame(() => {
        const section = document.getElementById(next);
        if (section) section.scrollIntoView();
        else window.scrollTo(0, 0);
      });
    };
    const end = () => {
      setUser(null);
      client.clear();
      location.hash = "login";
    };
    addEventListener("hashchange", navigate);
    addEventListener("session-ended", end);
    if (document.cookie.includes("dg_csrf="))
      api<User>("auth/me")
        .then(setUser)
        .catch(() => setUser(null));
    else setUser(null);
    return () => {
      removeEventListener("hashchange", navigate);
      removeEventListener("session-ended", end);
    };
  }, []);
  if (user === undefined || status.isPending)
    return <main className="center">Connecting to DustGuard…</main>;
  if (!status.data)
    return (
      <main className="center">
        <p role="alert">API connection unavailable.</p>
        <button className="btn" onClick={() => status.refetch()}>
          Retry
        </button>
      </main>
    );
  return user ? (
    <Workspace key={user.id} user={user} page={page} status={status.data} />
  ) : (
    <Public
      key={page}
      page={page}
      mode={status.data.mode}
      done={(u) => {
        setUser(u);
        location.hash = "overview";
      }}
    />
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <App />
  </QueryClientProvider>,
);
