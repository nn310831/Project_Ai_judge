import {
  cloneElement,
  useEffect,
  useId,
  useRef,
  useState,
  type ButtonHTMLAttributes,
  type ReactNode,
  type ReactElement,
} from "react";
import { Link } from "react-router-dom";
import { errorText } from "../api/client";
import { stageNames, statusNames } from "../api/types";

export function Icon({
  name,
}: {
  name:
    | "home"
    | "plus"
    | "history"
    | "settings"
    | "arrow"
    | "check"
    | "refresh"
    | "menu"
    | "close"
    | "shield";
}) {
  const paths = {
    home: "M3 10 12 3l9 7v11h-6v-7H9v7H3Z",
    plus: "M12 5v14M5 12h14",
    history: "M3 11a9 9 0 1 1 2 7M3 3v8h8M12 7v5l4 2",
    settings:
      "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2",
    arrow: "M4 12h16m-6-6 6 6-6 6",
    check: "m5 12 4 4L19 6",
    refresh: "M20 7a9 9 0 1 0 1 8M20 2v6h-6",
    menu: "M4 6h16M4 12h16M4 18h16",
    close: "M6 6l12 12M18 6 6 18",
    shield: "M12 2 3 6v6c0 5 9 10 9 10s9-5 9-10V6ZM8 12l3 3 5-6",
  };
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={paths[name]} />
    </svg>
  );
}
export function Button({
  children,
  variant = "secondary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "quiet";
}) {
  return (
    <button
      type="button"
      className={`button ${variant} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
export function PageTitle({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <header className="page-title">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1 tabIndex={-1}>{title}</h1>
        <p>{description}</p>
      </div>
      {action}
    </header>
  );
}
export function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: ReactNode;
}) {
  const id = useId();
  return (
    <div className="field">
      <label className="field-label" htmlFor={id}>
        {label}
      </label>
      {cloneElement(
        children as ReactElement<{ id: string; "aria-describedby"?: string }>,
        { id, "aria-describedby": hint ? `${id}-hint` : undefined },
      )}
      {hint && (
        <span id={`${id}-hint`} className="hint">
          {hint}
        </span>
      )}
    </div>
  );
}
export function Badge({ status }: { status: string }) {
  const tone = ["succeeded", "ready", "ok"].includes(status)
    ? "success"
    : ["failed", "interrupted", "error"].includes(status)
      ? "danger"
      : ["running", "partial", "pending_aggregation"].includes(status)
        ? "attention"
        : "neutral";
  return (
    <span className={`badge ${tone}`}>
      <span aria-hidden="true" className="status-dot" />
      {statusNames[status] || status}
    </span>
  );
}
export function ErrorState({
  error,
  retry,
}: {
  error: unknown;
  retry?: () => void;
}) {
  return (
    <div className="notice danger" role="alert">
      <div>
        <strong>需要處理</strong>
        <p>{errorText(error)}</p>
      </div>
      {retry && <Button onClick={retry}>重新查詢</Button>}
    </div>
  );
}
export function EmptyState({
  title,
  children,
  action,
}: {
  title: string;
  children: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="empty">
      <div className="empty-symbol">
        <Icon name="history" />
      </div>
      <h3>{title}</h3>
      <p>{children}</p>
      {action}
    </div>
  );
}
export function Loading() {
  return (
    <div className="skeleton" role="status" aria-label="載入資料中">
      <span />
      <span />
      <span />
      <span className="sr-only">載入資料中</span>
    </div>
  );
}
export function AuthNotice() {
  return (
    <EmptyState
      title="先連接你的本地工作區"
      action={
        <Link to="/settings" className="button primary">
          前往連線設定 <Icon name="arrow" />
        </Link>
      }
    >
      輸入本機管理 token 後，即可讀取環境狀態、設定模型與啟動評測。
    </EmptyState>
  );
}
export function Pagination({
  offset,
  count,
  size = 20,
  change,
}: {
  offset: number;
  count: number;
  size?: number;
  change: (offset: number) => void;
}) {
  return (
    <div className="pagination">
      <span>
        第 {Math.floor(offset / size) + 1} 頁 · 本頁 {count} 筆
      </span>
      <div className="actions">
        <Button
          disabled={offset === 0}
          onClick={() => change(Math.max(0, offset - size))}
        >
          上一頁
        </Button>
        <Button disabled={count < size} onClick={() => change(offset + size)}>
          下一頁
        </Button>
      </div>
    </div>
  );
}
export function Dialog({
  open,
  title,
  children,
  onClose,
  className = "",
  canClose = true,
}: {
  open: boolean;
  title: string;
  children: ReactNode;
  onClose: () => void;
  className?: string;
  canClose?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  useEffect(() => {
    if (!open) return;
    const previouslyFocused = document.activeElement as HTMLElement | null;
    const dialog = ref.current;
    dialog?.showModal();
    return () => {
      dialog?.close();
      previouslyFocused?.focus();
    };
  }, [open]);
  return (
    <dialog
      ref={ref}
      className={className}
      aria-labelledby={id}
      onCancel={(event) => {
        event.preventDefault();
        if (canClose) onClose();
      }}
    >
      <div className="dialog-header">
        <h2 id={id}>{title}</h2>
        {canClose && (
          <Button variant="quiet" aria-label="關閉對話框" onClick={onClose}>
            <Icon name="close" />
          </Button>
        )}
      </div>
      {children}
    </dialog>
  );
}
export function CopyId({ value }: { value: string }) {
  const [message, setMessage] = useState("");
  return (
    <div className="copy-id">
      <code>{value}</code>
      <Button
        title="複製任務 ID"
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(value);
            setMessage("已複製");
          } catch {
            setMessage("無法自動複製，請選取 ID");
          }
        }}
      >
        複製
      </Button>
      <span role="status">{message}</span>
    </div>
  );
}
export function Progress({
  total,
  completed,
}: {
  total: number | null;
  completed: number;
}) {
  return (
    <div className="progress-block">
      <div>
        <strong>
          {total === null
            ? "正在準備案例"
            : `${completed} / ${total} 案例已處理`}
        </strong>
        <span>
          {total ? `${Math.round((completed / total) * 100)}%` : "總量待確認"}
        </span>
      </div>
      <progress
        aria-label="已處理案例進度"
        max={total || undefined}
        value={total ? completed : undefined}
      />
    </div>
  );
}
export const dateTime = (value: string) =>
  Number.isNaN(Date.parse(value))
    ? "—"
    : new Date(value).toLocaleString("zh-TW", { hour12: false });
export const stageText = (value: string) => stageNames[value] || value;
