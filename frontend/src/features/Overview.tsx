import { Link } from "react-router-dom";
import { useSession } from "../app/session";
import { ResourcesPanel } from "../components/ResourcesPanel";
import { AuthNotice, Icon, PageTitle } from "../components/ui";
import { RunList } from "./Runs";
export function Overview() {
  const { connected } = useSession();
  return (
    <>
      <PageTitle
        eyebrow="WORKSPACE / OVERVIEW"
        title="模型評測工作台"
        description="從攻擊抽樣到雙軌評判，讓每一次評測都有跡可循。"
      />
      <section className="welcome">
        <div>
          <span className="eyebrow">一次設定，完整評測</span>
          <h2>開始你的下一次安全評測</h2>
          <p>
            選擇受測模型與攻擊資料，交由背景任務依序完成。你可以隨時回來追蹤進度。
          </p>
          <div className="actions">
            <Link
              className="button primary"
              to={connected ? "/new" : "/settings"}
            >
              {connected ? "新建評測" : "連接工作區"} <Icon name="arrow" />
            </Link>
            <Link className="text-link" to="/settings">
              檢查環境與設定
            </Link>
          </div>
        </div>
        <ol className="flow">
          <li>
            <span>01</span>
            <div>
              <strong>準備評測</strong>
              <small>模型設定 · K-DPP 抽樣</small>
            </div>
          </li>
          <li>
            <span>02</span>
            <div>
              <strong>執行與評判</strong>
              <small>多輪對話 · 雙軌 Judge</small>
            </div>
          </li>
          <li>
            <span>03</span>
            <div>
              <strong>保存成果</strong>
              <small>可追溯結果 · 統計與報告</small>
            </div>
          </li>
        </ol>
      </section>
      {connected ? (
        <>
          <ResourcesPanel />
          <RunList compact />
        </>
      ) : (
        <AuthNotice />
      )}
    </>
  );
}
