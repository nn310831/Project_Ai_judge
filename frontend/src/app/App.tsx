import { lazy, Suspense, useEffect, useState } from "react";
import {
  HashRouter,
  Link,
  NavLink,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";
import { useSession } from "./session";
import { useQuery } from "../api/useQuery";
import { Button, EmptyState, Icon, Loading } from "../components/ui";
import { Overview } from "../features/Overview";
import { Settings } from "../features/Settings";
import { NewEvaluation } from "../features/NewEvaluation";
import { History, RunPage } from "../features/Runs";

const ResultsWorkbench = lazy(() =>
  import("../features/results/Workbench").then((module) => ({
    default: module.ResultsWorkbench,
  })),
);

function AppShell() {
  const { api, connected, desktop } = useSession();
  const location = useLocation();
  const [menu, setMenu] = useState(false);
  const health = useQuery(
    `health:${api.sessionId}:${location.pathname}`,
    (signal) =>
      api.request<{ status: string }>("/health/ready", {
        signal,
        public: true,
      }),
  );
  useEffect(() => {
    setMenu(false);
    document.querySelector<HTMLElement>("h1")?.focus();
    window.scrollTo(0, 0);
  }, [location.pathname]);
  useEffect(() => {
    if (!menu) return;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setMenu(false);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [menu]);
  return (
    <div className="app-shell">
      <a
        className="skip-link"
        href="#main"
        onClick={(event) => {
          event.preventDefault();
          document.getElementById("main")?.focus();
        }}
      >
        跳至主要內容
      </a>
      <aside id="workspace-navigation" className={`sidebar ${menu ? "is-open" : ""}`}>
        <div className="sidebar-heading">
          <Link to="/" className="brand">
            <span className="brand-mark">
              <Icon name="shield" />
            </span>
            <div>
              AI Judge<small>Safety Research Console</small>
            </div>
          </Link>
          <Button
            className="menu-close"
            aria-label="關閉導覽"
            onClick={() => setMenu(false)}
          >
            <Icon name="close" />
          </Button>
        </div>
        <span className="nav-caption">工作區</span>
        <nav aria-label="主要導覽">
          {(
            [
              { to: "/", label: "總覽", icon: "home" },
              { to: "/new", label: "新建評測", icon: "plus" },
              { to: "/runs", label: "評測紀錄", icon: "history" },
              { to: "/settings", label: "設定與環境", icon: "settings" },
            ] as const
          ).map((item) => (
            <NavLink end={item.to === "/"} key={item.to} to={item.to}>
              <Icon name={item.icon} />
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-note">
          <Icon name="shield" />
          <strong>本地研究工作區</strong>
          <p>評測紀錄保存於本地資料庫。外部 Judge 依所選設定呼叫。</p>
          <small>{desktop ? "E2E · 桌面預覽版" : "E2E · 前端開發版"}</small>
        </div>
      </aside>
      {menu && (
        <button
          type="button"
          className="menu-backdrop"
          aria-label="關閉導覽"
          onClick={() => setMenu(false)}
        />
      )}
      <div className="workspace">
        <header className="topbar">
          <div className="actions">
            <Button
              className="menu-toggle"
              aria-label={menu ? "收合導覽" : "展開導覽"}
              aria-expanded={menu}
              aria-controls="workspace-navigation"
              onClick={() => setMenu(!menu)}
            >
              <Icon name="menu" />
            </Button>
            <span className="workspace-label">
              本地工作區 <span>/</span> AI Judge
            </span>
          </div>
          <div className="connection">
            <span className={`status-dot ${health.data ? "online" : ""}`} />
            <span>
              {health.loading
                ? "檢查 API…"
                : health.error
                  ? "API 尚未就緒"
                  : "API 已就緒"}
            </span>
            <span className="connection-divider">·</span>
            <Link to="/settings">{connected ? "已授權" : "尚未授權"}</Link>
          </div>
        </header>
        <main id="main" tabIndex={-1}>
          <Routes key={api.sessionId}>
            <Route path="/" element={<Overview />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="/new" element={<NewEvaluation />} />
            <Route path="/runs" element={<History />} />
            <Route path="/runs/:id" element={<RunPage />} />
            <Route
              path="/runs/:id/results"
              element={
                <Suspense fallback={<Loading />}>
                  <ResultsWorkbench />
                </Suspense>
              }
            />
            <Route
              path="*"
              element={
                <EmptyState
                  title="找不到這個頁面"
                  action={<Link to="/">返回總覽</Link>}
                >
                  請從側邊導覽選擇頁面。
                </EmptyState>
              }
            />
          </Routes>
        </main>
        <footer className="workspace-footer">
          AI Judge <span>可追溯的模型安全評測</span>
        </footer>
      </div>
    </div>
  );
}
export function App() {
  return (
    <HashRouter>
      <AppShell />
    </HashRouter>
  );
}
