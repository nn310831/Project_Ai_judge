import { useState } from "react";
import { Link } from "react-router-dom";
import { useSession } from "../app/session";
import { useAction } from "../api/useAction";
import { useQuery } from "../api/useQuery";
import { type Page, type RunView } from "../api/types";
import {
  Badge,
  Button,
  Dialog,
  ErrorState,
  Loading,
  Pagination,
  dateTime,
  stageText,
} from "../components/ui";

const emptyRunRecords: RunView[] = [];

export function EvaluationManager({
  open,
  revision,
  onClose,
  onChanged,
}: {
  open: boolean;
  revision: number;
  onClose: () => void;
  onChanged: (deleted: string[]) => void;
}) {
  const { api } = useSession();
  const action = useAction();
  const [offset, setOffset] = useState(0);
  const [selected, setSelected] = useState<string[]>([]);
  const [pendingDelete, setPendingDelete] = useState<RunView[]>([]);
  const state = useQuery(
    `${api.sessionId}:evaluation-manager:${open}:${revision}:${offset}`,
    (signal) =>
      open
        ? api.request<Page<RunView>>(
            `/api/v1/evaluations?limit=20&offset=${offset}`,
            { signal },
          )
        : Promise.resolve({ items: [], limit: 20, offset: 0 }),
  );
  const records = state.data?.items ?? emptyRunRecords;
  const deletable = (run: RunView) =>
    !["queued", "running"].includes(run.status);

  function requestDelete(recordsToDelete: RunView[]) {
    setPendingDelete(recordsToDelete.filter(deletable));
  }

  function confirmDelete() {
    const recordsToDelete = pendingDelete;
    if (!recordsToDelete.length) return;
    void action.run(async (signal) => {
      const results = await Promise.allSettled(
        recordsToDelete.map((record) =>
          api.request(`/api/v1/evaluations/${record.run_id}`, {
            method: "DELETE",
            signal,
          }),
        ),
      );
      const deleted = recordsToDelete.filter(
        (_record, index) => results[index].status === "fulfilled",
      );
      const failed = recordsToDelete.filter(
        (_record, index) => results[index].status === "rejected",
      );
      if (deleted.length) {
        const deletedIds = deleted.map((record) => record.run_id);
        setSelected((current) =>
          current.filter((id) => !deletedIds.includes(id)),
        );
        setOffset(0);
        onChanged(deletedIds);
      }
      setPendingDelete(failed);
      if (failed.length) {
        const firstFailure = results[recordsToDelete.indexOf(failed[0])];
        if (firstFailure.status === "rejected") throw firstFailure.reason;
      }
    });
  }

  return (
    <Dialog
      open={open}
      title="管理評測紀錄"
      className="evaluation-management-dialog"
      onClose={onClose}
    >
      <p className="hint">
        評測中與等待執行的任務不可刪除；其他終止狀態可刪除。刪除會移除該評測的保存結果與工作台資料，模型設定及抽樣來源不受影響。
      </p>
      {state.loading && <Loading />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      {pendingDelete.length > 0 && (
        <div className="notice danger" role="alert">
          <div>
            <strong>確認刪除評測紀錄？</strong>
            <p>
              將刪除 {pendingDelete.length} 筆評測及其保存結果，這個動作無法復原。
            </p>
          </div>
          <div className="actions">
            <Button onClick={() => setPendingDelete([])}>取消</Button>
            <Button
              variant="primary"
              disabled={action.busy}
              onClick={confirmDelete}
            >
              {action.busy ? "刪除中…" : "確認刪除"}
            </Button>
          </div>
        </div>
      )}
      {action.error != null && <ErrorState error={action.error} />}
      {!state.loading && records.length === 0 && (
        <p className="hint">目前沒有評測紀錄。</p>
      )}
      {records.length > 0 && (
        <>
          <div className="actions judge-management-actions">
            <Button
              onClick={() =>
                setSelected(
                  records.filter(deletable).map((record) => record.run_id),
                )
              }
            >
              全選可刪除
            </Button>
            <Button onClick={() => setSelected([])}>清除選取</Button>
            <Button
              variant="primary"
              disabled={!selected.length || action.busy}
              onClick={() =>
                requestDelete(
                  records.filter((record) => selected.includes(record.run_id)),
                )
              }
            >
              刪除選取（{selected.length}）
            </Button>
          </div>
          <div className="table-scroll">
            <table className="judge-config-table">
              <thead>
                <tr>
                  <th scope="col">選取</th>
                  <th scope="col">模型／ID</th>
                  <th scope="col">狀態</th>
                  <th scope="col">階段／進度</th>
                  <th scope="col">更新時間</th>
                  <th scope="col">操作</th>
                </tr>
              </thead>
              <tbody>
                {records.map((run) => {
                  const canDelete = deletable(run);
                  return (
                    <tr key={run.run_id}>
                      <td>
                        <input
                          type="checkbox"
                          checked={selected.includes(run.run_id)}
                          disabled={!canDelete}
                          aria-label={`選取評測 ${run.run_id}`}
                          title={
                            canDelete
                              ? "選取刪除"
                              : "評測中或等待執行不可刪除"
                          }
                          onChange={(event) =>
                            setSelected((current) =>
                              event.target.checked
                                ? [...current, run.run_id]
                                : current.filter((value) => value !== run.run_id),
                            )
                          }
                        />
                      </td>
                      <td>
                        <strong>{run.configuration.target.model}</strong>
                        <small>
                          <code>{run.run_id.slice(0, 8)}</code>
                        </small>
                      </td>
                      <td>
                        <Badge status={run.status} />
                      </td>
                      <td>
                        {stageText(run.stage)}
                        <small>
                          {run.completed_cases} / {run.total_cases ?? "—"} 案例
                        </small>
                      </td>
                      <td className="nowrap">{dateTime(run.updated_at)}</td>
                      <td>
                        <div className="actions">
                          <Link
                            className="button"
                            to={`/runs/${run.run_id}`}
                            onClick={onClose}
                          >
                            查看
                          </Link>
                          <Button
                            disabled={!canDelete || action.busy}
                            onClick={() => requestDelete([run])}
                          >
                            刪除
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {state.data && (
            <Pagination
              offset={offset}
              count={records.length}
              change={setOffset}
            />
          )}
        </>
      )}
      <div className="actions judge-management-footer">
        <Button onClick={onClose}>關閉</Button>
      </div>
    </Dialog>
  );
}
