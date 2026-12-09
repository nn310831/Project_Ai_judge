import { createContext, useContext, useEffect, useState, type FormEvent, type ReactNode } from "react";
import { ApiClient } from "../api/client";
import { useQuery } from "../api/useQuery";
import { useAction } from "../api/useAction";
import { Button, Dialog, ErrorState, Field, Loading } from "../components/ui";

export const desktopMode = !!document.querySelector(
  'meta[name="ai-judge-desktop"]',
);
const api = new ApiClient("", true);
interface Status {
  version: string;
  database: string;
  backend: string;
  worker: string;
  settings_error: string | null;
  restart_required: boolean;
  model_directory_present: boolean;
  formal_validation: string;
}
interface Configuration {
  database_configured: boolean;
  allowed_base_urls: string[];
  model_dir: string;
  device: string;
  precision: string;
  load_in_4bit: boolean;
  hardware_profile: string;
  cuda_device_index: number;
  max_input_tokens: number;
  target_mock_enabled: boolean;
  judge_mock_enabled: boolean;
  path_b_mock_enabled: boolean;
}
interface DesktopEnvironment {
  status: Status | undefined;
  openSettings: () => void;
  recheck: () => void;
}
const DesktopEnvironmentContext = createContext<DesktopEnvironment | null>(null);

export function useDesktopEnvironment() {
  return useContext(DesktopEnvironmentContext);
}

export function DesktopGate({ children }: { children: ReactNode }) {
  const [revision, setRevision] = useState(0);
  const state = useQuery(`desktop:${revision}`, async (signal) => {
    await api.request("/desktop/session", { signal });
    return api.request<Status>("/desktop/status", { signal });
  });
  const configuration = useQuery(
    `desktop-settings-gate:${revision}`,
    (signal) => api.request<Configuration>("/desktop/settings", { signal }),
  );
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [autoOpened, setAutoOpened] = useState(false);
  useEffect(() => {
    if (state.data && state.data.database !== "ready") {
      setSettingsOpen(true);
    }
  }, [state.data]);
  useEffect(() => {
    if (!autoOpened && !configuration.loading && configuration.data && !configuration.data.database_configured) {
      setSettingsOpen(true);
      setAutoOpened(true);
    }
  }, [autoOpened, configuration.data, configuration.loading]);
  if (state.loading) return <Loading />;
  const ready = state.data?.database === "ready";
  return (
    <DesktopEnvironmentContext.Provider value={{
      status: state.data,
      openSettings: () => setSettingsOpen(true),
      recheck: () => {
        state.refresh();
        configuration.refresh();
      },
    }}>
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      <Dialog
        open={settingsOpen}
        title="本機環境與啟動設定"
        className="desktop-settings-dialog"
        canClose={ready}
        onClose={() => {
          if (ready) setSettingsOpen(false);
        }}
      >
        <div className="desktop-setup">
          <section className="panel">
            <p>
              API 與 worker 由此軟體管理。請先準備 PostgreSQL、Ollama 及完整
              AffordRank 權重；不會自動安裝、下載或切換成 mock。
            </p>
            <p>
              資料庫：{state.data?.database ?? "未檢查"} · worker：
              {state.data?.worker ?? "未檢查"}
            </p>
            <p>
              權重目錄：
              {state.data?.model_directory_present
                ? "目錄存在，推論尚未驗收"
                : "尚未找到 config.json"}
              。正式模型與 GPU／精度相容性需實機驗收。
            </p>
            {!ready && (
              <p className="notice attention">
                請確認資料庫服務、連線設定與 schema
                遷移。設定儲存後重新啟動軟體；既有資料庫需先備份，再使用明確的
                --migrate 指令，不會自動改寫資料庫。
              </p>
            )}
            {state.data?.settings_error && (
              <p role="alert">本機設定格式或權限不正確，請重新儲存有效設定。</p>
            )}
            <Retry onDone={() => setRevision((v) => v + 1)} />
          </section>
          <ConfigurationForm
            onSaved={() => setRevision((v) => v + 1)}
          />
          {ready && (
            <div className="actions">
              <Button onClick={() => setSettingsOpen(false)}>關閉</Button>
            </div>
          )}
        </div>
      </Dialog>
      {ready && children}
    </DesktopEnvironmentContext.Provider>
  );
}
function Retry({ onDone }: { onDone: () => void }) {
  const action = useAction();
  return (
    <>
      <Button
        disabled={action.busy}
        onClick={() =>
          void action.run(async (signal) => {
            await api.request("/desktop/retry", {
              method: "POST",
              body: {},
              signal,
            });
            onDone();
          })
        }
      >
        重試資料庫／啟動 worker
      </Button>
      {action.error != null && <ErrorState error={action.error} />}
    </>
  );
}
function ConfigurationForm({ onSaved }: { onSaved?: () => void }) {
  const state = useQuery("desktop-settings", (signal) =>
    api.request<Configuration>("/desktop/settings", { signal }),
  );
  const action = useAction();
  const [saved, setSaved] = useState(false);
  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    void action.run(async (signal) => {
      await api.request("/desktop/settings", {
        method: "POST",
        signal,
        body: {
          database_url: String(data.get("database_url") || ""),
          allowed_base_urls: String(data.get("allowed_base_urls"))
            .split("\n")
            .map((v) => v.trim())
            .filter(Boolean),
          model_dir: String(data.get("model_dir")).trim(),
          device: data.get("device"),
          precision: data.get("precision"),
          load_in_4bit: data.get("load_in_4bit") === "on",
          hardware_profile: data.get("hardware_profile"),
          cuda_device_index: Number(data.get("cuda_device_index")),
          max_input_tokens: Number(data.get("max_input_tokens")),
          target_mock_enabled: data.get("target_mock_enabled") === "on",
          judge_mock_enabled: data.get("judge_mock_enabled") === "on",
          path_b_mock_enabled: data.get("path_b_mock_enabled") === "on",
        },
      });
      (form.elements.namedItem("database_url") as HTMLInputElement).value = "";
      setSaved(true);
      onSaved?.();
    });
  }
  if (state.loading) return <Loading />;
  if (!state.data)
    return <ErrorState error={state.error} retry={state.refresh} />;
  const config = state.data;
  return (
    <section className="panel">
      <h2>部署設定</h2>
      <p>
        只寫入本機使用者資料目錄；不寫入安裝包。資料庫密碼不回傳，留空會保留既有設定。
      </p>
      <form className="form-stack" onSubmit={save}>
        <Field
          label="PostgreSQL 連線 URL"
          hint={
            config.database_configured
              ? "已設定；留空保留"
              : "格式 postgresql+psycopg://USER:PASSWORD@127.0.0.1:PORT/DB"
          }
        >
          <input
            name="database_url"
            type="password"
            autoComplete="new-password"
            maxLength={4096}
          />
        </Field>
        <Field label="允許的 Ollama Base URL（每行一個）">
          <textarea
            name="allowed_base_urls"
            defaultValue={config.allowed_base_urls.join("\n")}
            required
          />
        </Field>
        <Field label="AffordRank 完整權重目錄（絕對路徑）">
          <input
            name="model_dir"
            defaultValue={config.model_dir}
            maxLength={4096}
          />
        </Field>
        <div className="form-grid">
          <Field label="推論裝置">
            <select name="device" defaultValue={config.device}>
              {["auto", "cpu", "mps", "cuda"].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </Field>
          <Field label="精度">
            <select name="precision" defaultValue={config.precision}>
              {["bf16", "float16", "float32"].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </Field>
          <Field label="CUDA 裝置索引（相容目標電腦用）">
            <input name="cuda_device_index" type="number" min={0} max={63} required defaultValue={config.cuda_device_index} />
          </Field>
          <Field label="AffordRank 最大輸入 tokens">
            <input name="max_input_tokens" type="number" min={128} max={131072} required defaultValue={config.max_input_tokens} />
          </Field>
          <Field label="硬體設定識別碼">
            <input
              name="hardware_profile"
              defaultValue={config.hardware_profile}
              pattern="[a-zA-Z0-9_.-]{1,100}"
              required
            />
          </Field>
        </div>
        <label>
          <input
            type="checkbox"
            name="load_in_4bit"
            defaultChecked={config.load_in_4bit}
          />{" "}
          啟用 4-bit NF4（Mac 首發包未驗收，需相容 CUDA／額外依賴）
        </label>
        <fieldset className="form-stack">
          <legend>合成驗證允許開關</legend>
          <p className="notice attention">
            這些開關只允許本機評測使用模擬器；儲存後仍需在每次評測中勾選對應
            mock，且結果不具正式研究資格。變更後請重新啟動軟體與 worker。
          </p>
          <label>
            <input
              type="checkbox"
              name="target_mock_enabled"
              defaultChecked={config.target_mock_enabled}
            />{" "}
            允許受測模型模擬器
          </label>
          <label>
            <input
              type="checkbox"
              name="judge_mock_enabled"
              defaultChecked={config.judge_mock_enabled}
            />{" "}
            允許 Path A 模擬器（GPT／Claude）
          </label>
          <label>
            <input
              type="checkbox"
              name="path_b_mock_enabled"
              defaultChecked={config.path_b_mock_enabled}
            />{" "}
            允許 Path B 模擬器（AffordRank）
          </label>
        </fieldset>
        <Button type="submit" variant="primary" disabled={action.busy}>
          儲存設定
        </Button>
        {action.error != null && <ErrorState error={action.error} />}
        {saved && (
          <p role="status">
            設定已儲存。請關閉並重新啟動 AI Judge 套用；資料庫不會自動遷移。
          </p>
        )}
      </form>
    </section>
  );
}
