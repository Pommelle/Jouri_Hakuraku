import { useEffect, useRef, useState } from 'react';
import { checkBackendHealth } from '../api/client';
import { listProviders } from '../api/providerApi';
import { listSources } from '../api/sourceApi';
import {
  approveTree,
  getState,
  retryInvestigation,
  startInvestigation,
} from '../api/investigationApi';
import { subscribe } from '../api/sseClient';
import { useEngineStore } from '../store/useEngineStore';
import ModelConnectionPanel from '../components/setup/ModelConnectionPanel';
import SourceRegistryPanel from '../components/setup/SourceRegistryPanel';
import SourcePreviewTable from '../components/setup/SourcePreviewTable';
import HypothesisInput from '../components/stage1_planner/HypothesisInput';
import IndicatorTreeEditor from '../components/stage1_planner/IndicatorTreeEditor';
import SignalModalityBoard from '../components/stage2_collector/SignalModalityBoard';
import AdmiraltyMatrix6x6 from '../components/stage2_collector/AdmiraltyMatrix6x6';
import DebateSplitView from '../components/stage3_arena/DebateSplitView';
import FinalReportViewer from '../components/stage4_report/FinalReportViewer';
import { VERDICT_LABELS } from '../components/stage4_report/QuadrantBadge';

export type WorkspaceView = 'home' | 'planner' | 'collector' | 'debate' | 'report' | 'settings';

const VIEW_TITLES: Record<WorkspaceView, string> = {
  home: '开始分析',
  planner: '拆解指标',
  collector: '收集证据',
  debate: '红蓝辩论',
  report: '最终结论',
  settings: '模型与数据源',
};

const PIPELINE_STEPS: Array<{
  view: WorkspaceView;
  stageKeys: string[];
  code: string;
  label: string;
}> = [
  { view: 'planner', stageKeys: ['planner', 'hitl'], code: '01', label: '拆解指标' },
  { view: 'collector', stageKeys: ['collector'], code: '02', label: '收集证据' },
  { view: 'debate', stageKeys: ['debate'], code: '03', label: '红蓝辩论' },
  { view: 'report', stageKeys: ['report'], code: '04', label: '最终结论' },
];

export default function InvestigationWorkspace({
  view,
  onNavigate,
}: {
  view: WorkspaceView;
  onNavigate: (view: WorkspaceView) => void;
}) {
  const s = useEngineStore();
  const [selectedMatrixCell, setSelectedMatrixCell] = useState<string | null>(null);
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);
  const [elapsedSec, setElapsedSec] = useState<number>(0);
  const streamCleanupRef = useRef<(() => void) | null>(null);
  const minLoadUntilRef = useRef<number>(0);

  const applyAfterMinLoad = (fn: () => void) => {
    const remaining = minLoadUntilRef.current - Date.now();
    if (remaining > 0) {
      window.setTimeout(fn, remaining);
    } else {
      fn();
    }
  };

  const onEvent = (event: any) => {
    const payload = event?.data?.data ?? event?.data ?? {};
    if (event.event === 'planner.completed') {
      applyAfterMinLoad(() => {
        if (payload.tree) s.setTree(payload.tree);
        s.setStage('hitl');
        onNavigate('planner');
      });
    }
    if (event.event === 'collector.completed') {
      if (payload.evidence) s.setEvidence(payload.evidence);
      s.setIntelligenceGaps(payload.intelligence_gaps || []);
      s.setStage('debate');
      onNavigate('collector');
    }
    if (event.event === 'debate.message') {
      if (payload && payload.team) s.addDebate(payload);
      onNavigate('debate');
    }
    if (event.event === 'arbiter.completed') {
      if (payload && payload.verdict) s.setReport(payload);
      s.setStage('report');
      onNavigate('report');
    }
    if (event.event === 'workflow.failed') {
      s.setError(payload?.message || 'workflow failed');
      s.setStage('failed');
    }
  };

  const attachStream = (threadId: string, stage?: string) => {
    streamCleanupRef.current?.();
    streamCleanupRef.current = null;
    if (stage !== 'report' && stage !== 'failed') {
      streamCleanupRef.current = subscribe(threadId, onEvent);
    }
  };

  useEffect(() => {
    let active = true;
    const probeHealth = () =>
      checkBackendHealth()
        .then(() => active && setBackendOnline(true))
        .catch(() => active && setBackendOnline(false));
    probeHealth();
    const timer = window.setInterval(probeHealth, 10000);
    listProviders()
      .then((r) => s.setProviders(r.items))
      .catch(() => {});
    listSources()
      .then((r) => s.setSources(r.items))
      .catch(() => {});
    const threadId = window.localStorage.getItem('jouri.thread_id');
    if (threadId) {
      getState(threadId)
        .then((state) => {
          s.setThreadId(threadId);
          s.setStage(state.stage);
          if (state.tree) s.setTree(state.tree);
          if (state.evidence) s.setEvidence(state.evidence);
          if (state.debate) state.debate.forEach(s.addDebate);
          if (state.report) s.setReport(state.report);
          attachStream(threadId, state.stage);
        })
        .catch(() => window.localStorage.removeItem('jouri.thread_id'));
    }
    return () => {
      active = false;
      window.clearInterval(timer);
      streamCleanupRef.current?.();
      streamCleanupRef.current = null;
    };
  }, []);

  // Elapsed timer + 2s state polling fallback while workflow is actively running
  const isRunningStage = ['starting', 'planner', 'collector', 'debate'].includes(s.stage);
  useEffect(() => {
    if (!isRunningStage) {
      setElapsedSec(0);
      return;
    }
    setElapsedSec(0);
    const tick = window.setInterval(() => setElapsedSec((v) => v + 1), 1000);
    const poll = window.setInterval(() => {
      const tid = useEngineStore.getState().threadId;
      if (!tid) return;
      getState(tid)
        .then((state) => {
          const cur = useEngineStore.getState();
          if (cur.threadId !== tid) return;
          if (state.stage === 'hitl' && state.tree && !cur.tree) {
            applyAfterMinLoad(() => {
              cur.setTree(state.tree);
              cur.setStage('hitl');
            });
          } else if (state.stage === 'debate' && state.evidence?.length && !cur.evidence.length) {
            cur.setEvidence(state.evidence);
            cur.setIntelligenceGaps(state.intelligence_gaps || []);
            cur.setStage('debate');
          } else if (state.stage === 'report' && state.report && !cur.report) {
            if (state.evidence?.length) cur.setEvidence(state.evidence);
            if (state.debate?.length) state.debate.forEach(cur.addDebate);
            cur.setReport(state.report);
            cur.setStage('report');
            onNavigate('report');
          } else if (state.stage === 'failed') {
            cur.setError(state.errors?.[0]?.message || '任务执行失败');
            cur.setStage('failed');
          }
        })
        .catch(() => {});
    }, 2000);

    return () => {
      window.clearInterval(tick);
      window.clearInterval(poll);
    };
  }, [isRunningStage, s.threadId]);

  const start = async (hypothesis: string, windowDays: number, regenerate = false) => {
    try {
      streamCleanupRef.current?.();
      streamCleanupRef.current = null;
      setSelectedMatrixCell(null);
      minLoadUntilRef.current = Date.now() + 500;
      s.beginNewInvestigation(hypothesis);
      onNavigate('planner');

      const result = await startInvestigation(
        hypothesis,
        windowDays,
        s.sources.map((x) => x.source_id),
        regenerate
      );
      s.setThreadId(result.thread_id);
      window.localStorage.setItem('jouri.thread_id', result.thread_id);
      attachStream(result.thread_id, 'planner');
    } catch (error) {
      s.setError(String(error));
      s.setStage('failed');
    }
  };

  const retry = async () => {
    if (!s.threadId) return;
    try {
      s.setError(undefined);
      const nextStage = s.tree ? 'collector' : 'planner';
      s.setStage(nextStage);
      onNavigate(s.tree ? 'collector' : 'planner');
      await retryInvestigation(s.threadId);
      attachStream(s.threadId, nextStage);
    } catch (error) {
      s.setError(String(error));
    }
  };

  const approve = async () => {
    if (!s.threadId || !s.tree) return;
    try {
      s.setError(undefined);
      s.setEvidence([]);
      s.setIntelligenceGaps([]);
      s.setReport(undefined);
      s.setStage('collector');
      onNavigate('collector');
      await approveTree(s.threadId, s.tree);
    } catch (error) {
      s.setError(String(error));
      s.setStage('failed');
    }
  };

  const handleReset = () => {
    streamCleanupRef.current?.();
    streamCleanupRef.current = null;
    window.localStorage.removeItem('jouri.thread_id');
    s.reset(s.providers);
    setSelectedMatrixCell(null);
    onNavigate('home');
  };

  const empty = (
    stepCode: string,
    title: string,
    actionLabel?: string,
    actionView?: WorkspaceView
  ) => (
    <section className="empty-view">
      <span className="empty-mark">{stepCode}</span>
      <h2>{title}</h2>
      {actionLabel && actionView && (
        <button type="button" className="ghost-button" onClick={() => onNavigate(actionView)}>
          {actionLabel} →
        </button>
      )}
    </section>
  );

  const selectedIndicatorsCount = s.tree
    ? s.tree.indicators.filter((i) => i.selected).length
    : 0;
  const isPlanning = s.stage === 'planner' || s.stage === 'starting';
  const isLegacyBackendTree = Boolean(
    s.tree?.indicators.some((i) => i.id === 'mil-01' && i.title.includes('航母'))
  );

  return (
    <main className="workspace">
      <header className="topbar">
        <div className="breadcrumb">
          <button type="button" onClick={() => onNavigate('home')}>
            常理剥落
          </button>
          <b>/</b>
          <span>{VIEW_TITLES[view]}</span>
          {s.threadId && (
            <>
              <b>/</b>
              <em className="thread-chip" title={s.threadId}>
                #{s.threadId.slice(0, 8)}
              </em>
            </>
          )}
        </div>

        <div className="topbar-right">
          <div className="pipeline-mini">
            {PIPELINE_STEPS.map((step) => {
              const isCurrent = step.stageKeys.includes(s.stage);
              const isDone =
                (step.view === 'planner' && Boolean(s.tree)) ||
                (step.view === 'collector' && s.evidence.length > 0) ||
                (step.view === 'debate' && s.debate.length > 0) ||
                (step.view === 'report' && Boolean(s.report));
              return (
                <button
                  type="button"
                  key={step.code}
                  className={`pipeline-step-pill ${view === step.view ? 'viewing' : ''} ${
                    isCurrent ? 'current' : ''
                  } ${isDone ? 'done' : ''}`}
                  onClick={() => onNavigate(step.view)}
                >
                  <b>{step.code}</b>
                  <span>{step.label}</span>
                </button>
              );
            })}
          </div>

          <div className="header-health">
            <span className={backendOnline === false ? 'is-offline' : ''}>
              <i /> {backendOnline === false ? '后端未连接 (:7301)' : '在线'}
            </span>
            <strong>{s.stage.toUpperCase()}</strong>
            {s.threadId && (
              <button
                type="button"
                className="reset-session-btn"
                onClick={handleReset}
                title="清空当前记录并重新开始"
              >
                新话题
              </button>
            )}
          </div>
        </div>
      </header>

      {s.error && (
        <div className="error">
          <span>⚠ {s.error}</span>
          {s.stage === 'failed' && (
            <button type="button" className="ghost-button sm" onClick={retry}>
              重试任务
            </button>
          )}
        </div>
      )}

      {isLegacyBackendTree && (
        <div className="error">
          <span>
            ⚠ 检测到 7301 后端仍在运行旧版进程（返回了旧版静态模板），请在后端终端重启一次 uvicorn 即可启用动态指标拆解。
          </span>
        </div>
      )}

      {view === 'home' && (
        <>
          <section className="home-status" style={{ marginTop: 20 }}>
            <div onClick={() => onNavigate('planner')} className="status-tile">
              <small>01 // 拆解指标</small>
              <strong>
                {s.tree
                  ? `${selectedIndicatorsCount}/${s.tree.indicators.length}`
                  : isPlanning
                  ? '拆解中'
                  : '—'}
              </strong>
            </div>
            <div onClick={() => onNavigate('collector')} className="status-tile">
              <small>02 // 收集证据</small>
              <strong>{s.evidence.length.toString().padStart(2, '0')}</strong>
            </div>
            <div onClick={() => onNavigate('debate')} className="status-tile">
              <small>03 // 红蓝辩论</small>
              <strong>{s.debate.length.toString().padStart(2, '0')}</strong>
            </div>
            <div onClick={() => onNavigate('report')} className="status-tile">
              <small>04 // 最终结论</small>
              <strong className={s.report ? 'verdict-highlight' : ''}>
                {s.report ? VERDICT_LABELS[s.report.verdict].split(' · ')[0] : '—'}
              </strong>
            </div>
          </section>

          {s.threadId && (
            <section className="active-session-banner">
              <div>
                <span className="session-dot" />
                <strong>当前会话</strong>
                <code>#{s.threadId.slice(0, 8)}</code>
                <small>{s.tree?.hypothesis || s.pendingHypothesis}</small>
              </div>
              <div className="session-banner-actions">
                {s.stage === 'hitl' && (
                  <button
                    type="button"
                    className="solid-button"
                    onClick={() => onNavigate('planner')}
                  >
                    确认指标 →
                  </button>
                )}
                {s.evidence.length > 0 && (
                  <button
                    type="button"
                    className="ghost-button"
                    onClick={() => onNavigate('collector')}
                  >
                    证据 ({s.evidence.length})
                  </button>
                )}
                {s.report && (
                  <button
                    type="button"
                    className="solid-button"
                    onClick={() => onNavigate('report')}
                  >
                    查看结论 →
                  </button>
                )}
              </div>
            </section>
          )}

          <HypothesisInput
            onStart={(h, w) => start(h, w, false)}
            disabled={isPlanning || s.stage === 'collector'}
          />
        </>
      )}

      {view === 'settings' && (
        <>
          <ModelConnectionPanel
            onSaved={() => listProviders().then((r) => s.setProviders(r.items))}
          />
          <SourceRegistryPanel
            onPreview={s.setObservations}
            onSaved={() => listSources().then((r) => s.setSources(r.items))}
          />
          <SourcePreviewTable items={s.observations} />
        </>
      )}

      {view === 'planner' && (
        <>
          {isPlanning ? (
            <section className="card loading">
              正在围绕「{s.pendingHypothesis || '当前议题'}」推演可观测指标… ({elapsedSec}s)
            </section>
          ) : s.tree ? (
            <IndicatorTreeEditor
              tree={s.tree}
              sources={s.sources.map((x) => x.source_id)}
              onToggle={s.updateIndicator}
              onBind={s.bindSource}
              onAddIndicator={s.addIndicator}
              onRemoveIndicator={s.removeIndicator}
              onApprove={approve}
              onRegenerate={() =>
                s.tree && start(s.tree.hypothesis, s.tree.window_days, true)
              }
              onNewTopic={handleReset}
            />
          ) : (
            <HypothesisInput
              onStart={(h, w) => start(h, w, false)}
              disabled={isPlanning || s.stage === 'collector'}
            />
          )}
        </>
      )}

      {view === 'collector' && (
        <>
          {s.stage === 'collector' && (
            <section className="card loading">
              正在收集证据与进行红蓝交叉质证… ({elapsedSec}s)
            </section>
          )}
          {s.evidence.length > 0 ? (
            <>
              <AdmiraltyMatrix6x6
                items={s.evidence}
                intelligenceGaps={s.intelligenceGaps}
                selectedCell={selectedMatrixCell}
                onSelectCell={setSelectedMatrixCell}
              />
              <SignalModalityBoard
                items={s.evidence}
                selectedCell={selectedMatrixCell}
                onClearCell={() => setSelectedMatrixCell(null)}
              />
            </>
          ) : (
            empty('02', '暂无证据', '去确认指标', 'planner')
          )}
        </>
      )}

      {view === 'debate' &&
        (s.debate.length > 0 ? (
          <DebateSplitView items={s.debate} evidence={s.evidence} />
        ) : (
          empty(
            '03',
            '辩论尚未开始',
            s.tree ? '去收集证据' : '去拆解指标',
            s.tree ? 'collector' : 'planner'
          )
        ))}

      {view === 'report' &&
        (s.report ? (
          <FinalReportViewer report={s.report} />
        ) : (
          empty(
            '04',
            '结论尚未生成',
            s.debate.length > 0 ? '查看辩论' : '开始分析',
            s.debate.length > 0 ? 'debate' : 'home'
          )
        ))}
    </main>
  );
}
