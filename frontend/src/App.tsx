import { useState } from 'react';
import InvestigationWorkspace, { type WorkspaceView } from './pages/InvestigationWorkspace';
import { useEngineStore } from './store/useEngineStore';

const NAV_ITEMS: Array<{
  key: WorkspaceView;
  index: string;
  label: string;
}> = [
  { key: 'home', index: '⌂', label: '开始分析' },
  { key: 'planner', index: '01', label: '拆解指标' },
  { key: 'collector', index: '02', label: '收集证据' },
  { key: 'debate', index: '03', label: '红蓝辩论' },
  { key: 'report', index: '04', label: '最终结论' },
];

function JouriEmblem() {
  return (
    <svg
      className="brand-emblem"
      viewBox="0 0 32 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      {/* Left Red Triangle */}
      <path d="M2 6.5L10.5 12L2 17.5V6.5Z" fill="#EF4444" />
      {/* Center Purple Diamond */}
      <path d="M16 2.5L21.5 12L16 21.5L10.5 12L16 2.5Z" fill="#8B5CF6" />
      {/* Right Blue Triangle */}
      <path d="M30 6.5L21.5 12L30 17.5V6.5Z" fill="#3B82F6" />
    </svg>
  );
}

export default function App() {
  const [view, setView] = useState<WorkspaceView>('home');
  const [collapsed, setCollapsed] = useState(false);
  const { stage, tree, evidence, debate, report, providers, sources } = useEngineStore();

  const getBadge = (key: WorkspaceView) => {
    if (key === 'planner' && tree) {
      const selected = tree.indicators.filter((i) => i.selected).length;
      return `${selected}/${tree.indicators.length}`;
    }
    if (key === 'collector' && evidence.length > 0) {
      return String(evidence.length).padStart(2, '0');
    }
    if (key === 'debate' && debate.length > 0) {
      return `${debate.length}`;
    }
    if (key === 'report' && report) {
      return '已出';
    }
    return null;
  };

  const isStageActive = (key: WorkspaceView) => {
    if (key === 'planner' && (stage === 'planner' || stage === 'hitl')) return true;
    if (key === 'collector' && stage === 'collector') return true;
    if (key === 'debate' && stage === 'debate') return true;
    if (key === 'report' && stage === 'report') return true;
    return false;
  };

  return (
    <div className={`app-shell ${collapsed ? 'sidebar-collapsed' : ''}`}>
      <aside className="sidebar">
        <div className="sidebar-top">
          <button
            className="brand-lockup"
            onClick={() => setView('home')}
            aria-label="返回主页"
          >
            <JouriEmblem />
            <div className="brand-text">
              <span className="brand-title">常理剥落</span>
              <small className="brand-subtitle">JOURI HAKURAKU</small>
            </div>
          </button>
          <button
            className="sidebar-toggle"
            onClick={() => setCollapsed(!collapsed)}
            aria-label={collapsed ? '展开侧栏' : '收起侧栏'}
            title={collapsed ? '展开侧栏' : '收起侧栏'}
          >
            {collapsed ? '›' : '‹'}
          </button>
        </div>

        <div className="sidebar-section-label">分析流程</div>
        <nav className="sidebar-nav" aria-label="主工作流导航">
          {NAV_ITEMS.map(({ key, index, label }) => {
            const badge = getBadge(key);
            const liveStage = isStageActive(key);
            return (
              <button
                className={`nav-step ${view === key ? 'active' : ''} ${liveStage ? 'stage-current' : ''}`}
                key={key}
                onClick={() => setView(key)}
                title={collapsed ? label : undefined}
              >
                <b className="nav-index">{index}</b>
                <span className="nav-label">{label}</span>
                {badge ? (
                  <i className={`nav-badge ${key === 'report' ? 'badge-emerald' : ''}`}>
                    {badge}
                  </i>
                ) : liveStage ? (
                  <i className="nav-dot" />
                ) : null}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-telemetry">
            <div className="telemetry-row">
              <span>当前进度</span>
              <strong>{stage.toUpperCase()}</strong>
            </div>
            <div className="telemetry-row">
              <span>模型 / 数据源</span>
              <strong>
                {providers.length > 0 ? `${providers.length} 节点` : '默认'} · {sources.length} 源
              </strong>
            </div>
          </div>

          <button
            className={`settings-link ${view === 'settings' ? 'active' : ''}`}
            onClick={() => setView('settings')}
            title={collapsed ? '模型与数据源' : undefined}
          >
            <b>⌘</b>
            <span>模型与数据源</span>
          </button>

          <div className="sidebar-foot">
            <span>常理剥落 · 情报研判台</span>
            <small>v0.3 · OBSIDIAN</small>
          </div>
        </div>
      </aside>

      <InvestigationWorkspace view={view} onNavigate={setView} />
    </div>
  );
}
