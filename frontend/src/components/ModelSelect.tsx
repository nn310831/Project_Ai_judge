import { useState } from "react";
import { useSession } from "../app/session";
import type { ModelChoice, Page } from "../api/types";
import { useQuery } from "../api/useQuery";
import { ErrorState, Field, Pagination } from "./ui";
export function ModelSelect({
  value,
  onChange,
  revision = 0,
}: {
  value: string;
  onChange: (value: string) => void;
  revision?: number;
}) {
  const { api } = useSession();
  const [offset, setOffset] = useState(0);
  const state = useQuery(`${api.sessionId}:models:${offset}:${revision}`, (signal) =>
    api.request<Page<ModelChoice>>(
      `/api/v1/evaluations/catalog/models?limit=20&offset=${offset}`,
      { signal },
    ),
  );
  return (
    <div>
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      <Field
        label="受測模型設定"
        hint="每個設定 ID 對應固定的模型與參數；可至設定頁建立。"
      >
        <select
          required
          value={value}
          onChange={(e) => onChange(e.target.value)}
          disabled={state.loading}
        >
          <option value="">
            {state.loading ? "載入模型設定…" : "請選擇模型"}
          </option>
          {value &&
            !state.data?.items.some(
              (item) => item.model_config_id === value,
            ) && <option value={value}>已選設定 · {value}</option>}
          {state.data?.items.map((item) => (
            <option key={item.model_config_id} value={item.model_config_id}>
              {item.configuration.model} · {item.model_config_id.slice(0, 8)}
            </option>
          ))}
        </select>
      </Field>
      {state.data && (offset > 0 || state.data.items.length === 20) && (
        <Pagination
          offset={offset}
          count={state.data.items.length}
          change={setOffset}
        />
      )}
    </div>
  );
}
