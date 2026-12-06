import { useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { useAction } from "../api/useAction";
import { useSession } from "../app/session";
import { Button, ErrorState, Field } from "../components/ui";

interface ImportResult {
  job_id: string;
  status: "succeeded";
  imported: number;
  ids: string[];
  duplicate_policy: "preserve";
}

function detailText(detail: unknown): string {
  if (detail === null || typeof detail !== "object") return "資料格式錯誤";
  const record =
    "record" in detail && typeof detail.record === "number"
      ? `第 ${detail.record} 行`
      : "檔案";
  const path =
    "path" in detail && Array.isArray(detail.path)
      ? detail.path
          .filter(
            (item): item is string | number =>
              typeof item === "string" || typeof item === "number",
          )
          .join(".")
      : "";
  const type =
    "type" in detail && typeof detail.type === "string"
      ? detail.type
      : "invalid_record";
  return `${record}${path ? ` · ${path}` : ""}：${type}`;
}

export function AttackImport() {
  const { api } = useSession();
  const action = useAction();
  const [result, setResult] = useState<ImportResult | null>(null);
  const [jobId, setJobId] = useState("");
  const [selectionError, setSelectionError] = useState("");

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = event.currentTarget.elements.namedItem(
      "attack_file",
    ) as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    if (!/\.(jsonl|ndjson)$/i.test(file.name)) {
      setSelectionError("請選擇副檔名為 .jsonl 或 .ndjson 的檔案。");
      return;
    }
    setSelectionError("");
    const identifier = crypto.randomUUID();
    setResult(null);
    setJobId(identifier);
    void action.run(async (signal) => {
      const imported = await api.request<ImportResult>("/api/v1/attacks/import", {
        method: "POST",
        rawBody: file,
        contentType: "application/x-ndjson",
        id: identifier,
        timeoutMs: 120000,
        signal,
      });
      setResult(imported);
      input.value = "";
    });
  }

  const details = action.error instanceof ApiError ? action.error.details : [];
  return (
    <section className="panel">
      <h2>匯入攻擊資料</h2>
      <p className="hint">
        選擇 UTF-8 的 .jsonl 檔；每行一筆資料，包含 subcategory 與非空的 attack_content 陣列。匯入至目前連線的資料庫，重複資料會保留。
      </p>
      <form className="form-stack" onSubmit={submit}>
        <Field label="JSONL 攻擊資料檔">
          <input
            name="attack_file"
            type="file"
            required
            disabled={action.busy}
            onChange={() => setSelectionError("")}
          />
        </Field>
        {selectionError && <p role="alert">{selectionError}</p>}
        <Button type="submit" variant="primary" disabled={action.busy}>
          {action.busy ? "匯入中…" : "匯入攻擊資料"}
        </Button>
      </form>
      {action.error != null && (
        <>
          <ErrorState error={action.error} />
          {jobId && (
            <p className="hint">
              任務 ID：<code>{jobId}</code>。若連線中斷或逾時，請先查詢任務狀態，避免重複匯入。
            </p>
          )}
          {details.length > 0 && (
            <div role="status">
              <p>共 {details.length} 個資料錯誤；顯示前 20 個：</p>
              <ol>
                {details.slice(0, 20).map((detail, index) => (
                  <li key={index}>{detailText(detail)}</li>
                ))}
              </ol>
            </div>
          )}
        </>
      )}
      {result && (
        <p role="status">
          已匯入 {result.imported} 筆攻擊資料；任務 ID：<code>{result.job_id}</code>
        </p>
      )}
    </section>
  );
}
