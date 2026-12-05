import { useState } from "react";
import { useSession } from "../app/session";
import { useAction } from "../api/useAction";
import { useQuery } from "../api/useQuery";
import { type LoadChoice } from "../api/types";
import {
  Badge,
  Button,
  Dialog,
  ErrorState,
  Loading,
  dateTime,
} from "../components/ui";

export function LoadManager({
  open,
  revision,
  onClose,
  onChanged,
}: {
  open: boolean;
  revision: number;
  onClose: () => void;
  onChanged: () => void;
}) {
  const { api } = useSession();
  const action = useAction();
  const [selected, setSelected] = useState<string[]>([]);
  const [pending, setPending] = useState<{ ids: string[]; action: "release" | "delete" } | null>(null);
  const state = useQuery(
    `${api.sessionId}:load-manager:${open}:${revision}`,
    (signal) =>
      open
        ? api.request<LoadChoice[]>("/api/v1/target-models/load/ollama", { signal })
        : Promise.resolve([] as LoadChoice[]),
  );
  const records = state.data ?? [];
  const active = records.filter((record) => record.status === "active");
  const released = records.filter((record) => record.status === "released");
  const selectedActive = selected.filter((id) =>
    active.some((record) => record.load_id === id),
  );
  const selectedReleased = selected.filter((id) =>
    released.some((record) => record.load_id === id),
  );

  function requestAction(ids: string[], nextAction: "release" | "delete") {
    setPending({ ids, action: nextAction });
  }

  function confirmAction() {
    if (!pending) return;
    const current = pending;
    void action.run(async (signal) => {
      const results = await Promise.allSettled(
        current.ids.map((id) =>
          api.request(
            `/api/v1/target-models/load/ollama/${id}${current.action === "release" ? "/release" : ""}`,
            { method: current.action === "release" ? "POST" : "DELETE", signal },
          ),
        ),
      );
      const succeeded = current.ids.filter(
        (_id, index) => results[index].status === "fulfilled",
      );
      const failed = current.ids.filter(
        (_id, index) => results[index].status === "rejected",
      );
      if (succeeded.length) {
        setSelected((values) => values.filter((id) => !succeeded.includes(id)));
        onChanged();
      }
      setPending(failed.length ? { ids: failed, action: current.action } : null);
      if (failed.length) {
        const firstFailure = results[current.ids.indexOf(failed[0])];
        if (firstFailure.status === "rejected") throw firstFailure.reason;
      }
    });
  }

  return (
    <Dialog open={open} title="管理受測模型 Load" className="load-management-dialog" onClose={onClose}>
      <p className="hint">
        active load 可先釋放；釋放會保留歷史快照但不能再啟動新的測試。永久刪除只允許沒有任何歷史 target run 引用的 released load。
      </p>
      {state.loading && <Loading />}
      {state.error != null && <ErrorState error={state.error} retry={state.refresh} />}
      {pending && (
        <div className="notice danger" role="alert">
          <div>
            <strong>{pending.action === "release" ? "確認釋放 Load？" : "確認永久刪除 Load？"}</strong>
            <p>
              {pending.action === "release"
                ? `將釋放 ${pending.ids.length} 筆 load；等待執行或評測中的測試會被拒絕。`
                : `將永久刪除 ${pending.ids.length} 筆 load；歷史引用存在時後端會拒絕。`}
            </p>
          </div>
          <div className="actions">
            <Button onClick={() => setPending(null)}>取消</Button>
            <Button variant="primary" disabled={action.busy} onClick={confirmAction}>
              {action.busy ? "處理中…" : "確認"}
            </Button>
          </div>
        </div>
      )}
      {action.error != null && <ErrorState error={action.error} />}
      {!state.loading && records.length === 0 && <p className="hint">目前沒有保存的 load。</p>}
      {records.length > 0 && (
        <>
          <div className="actions judge-management-actions">
            <Button onClick={() => setSelected(active.map((record) => record.load_id))}>
              釋放全選
            </Button>
            <Button onClick={() => setSelected(released.map((record) => record.load_id))}>
              刪除全選
            </Button>
            <Button onClick={() => setSelected([])}>清除選取</Button>
            <Button
              variant="primary"
              disabled={!selectedActive.length || action.busy}
              onClick={() => requestAction(selectedActive, "release")}
            >
              釋放選取（{selectedActive.length}）
            </Button>
            <Button
              variant="primary"
              disabled={!selectedReleased.length || action.busy}
              onClick={() => requestAction(selectedReleased, "delete")}
            >
              永久刪除選取（{selectedReleased.length}）
            </Button>
          </div>
          <div className="table-scroll">
            <table className="judge-config-table">
              <thead>
                <tr>
                  <th scope="col">選取</th>
                  <th scope="col">模型</th>
                  <th scope="col">案例數</th>
                  <th scope="col">抽樣／Load ID</th>
                  <th scope="col">狀態</th>
                  <th scope="col">建立時間</th>
                  <th scope="col">操作</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => {
                  return (
                    <tr key={record.load_id}>
                      <td>
                        <input
                          type="checkbox"
                          checked={selected.includes(record.load_id)}
                          aria-label={`選取 load ${record.load_id}`}
                          onChange={(event) =>
                            setSelected((values) =>
                              event.target.checked
                                ? [...values, record.load_id]
                                : values.filter((id) => id !== record.load_id),
                            )
                          }
                        />
                      </td>
                      <td>
                        <strong>{record.configuration.model || "—"}</strong>
                        <small>{record.model_config_id ? record.model_config_id.slice(0, 8) : "設定已刪除"}</small>
                      </td>
                      <td>{record.case_count}</td>
                      <td>
                        <small>抽樣 {record.sampling_job_id?.slice(0, 8) || "—"}</small>
                        <small>Load {record.load_id.slice(0, 8)}</small>
                      </td>
                      <td><Badge status={record.status} /></td>
                      <td className="nowrap">{dateTime(record.created_at)}</td>
                      <td>
                        <div className="actions">
                          {record.status === "active" && (
                            <Button disabled={action.busy} onClick={() => requestAction([record.load_id], "release")}>
                              釋放
                            </Button>
                          )}
                          {record.status === "released" && (
                            <Button disabled={action.busy} onClick={() => requestAction([record.load_id], "delete")}>
                              永久刪除
                            </Button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
      <div className="actions judge-management-footer">
        <Button onClick={onClose}>關閉</Button>
      </div>
    </Dialog>
  );
}
