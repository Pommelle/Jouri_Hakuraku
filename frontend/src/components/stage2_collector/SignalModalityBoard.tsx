import { useState } from 'react';
import type { Evidence, Modality } from '../../types/osint';

const MODALITY_COLUMNS: Array<{
  key: Modality;
  label: string;
  shortCode: string;
  tone: 'amber' | 'red' | 'emerald' | 'slate';
}> = [
  { key: 'HARD_STOCK_SHOW', label: '前置筹备', shortCode: 'STOCK', tone: 'amber' },
  { key: 'HARD_CONSUMABLE_TRIGGER', label: '临界触发', shortCode: 'TRIGGER', tone: 'red' },
  { key: 'PEACE_HARD_BRAKE', label: '刚性阻断', shortCode: 'BLOCKER', tone: 'emerald' },
  { key: 'NARRATIVE_SOFT', label: '舆论表态', shortCode: 'NARRATIVE', tone: 'slate' },
];

const RELIABILITY_NAMES: Record<string, string> = {
  A: '完全可靠 (A)',
  B: '通常可靠 (B)',
  C: '较为可靠 (C)',
  D: '不常可靠 (D)',
  E: '不可靠 (E)',
  F: '无法判断 (F)',
};

const ACCURACY_NAMES: Record<number, string> = {
  1: '多源证实 (1)',
  2: '极可能真 (2)',
  3: '可能为真 (3)',
  4: '真实存疑 (4)',
  5: '不大可能 (5)',
  6: '无法判断 (6)',
};

export default function SignalModalityBoard({
  items,
  selectedCell = null,
  onClearCell,
}: {
  items: Evidence[];
  selectedCell?: string | null;
  onClearCell?: () => void;
}) {
  const [activeFilter, setActiveFilter] = useState<'ALL' | Modality>('ALL');
  const [selectedEvidence, setSelectedEvidence] = useState<Evidence | null>(items[0] || null);

  const filteredItems = items.filter((item) => {
    const code = `${(item.reliability || 'C').toUpperCase()}${item.accuracy || 3}`;
    if (selectedCell && code !== selectedCell) return false;
    if (activeFilter !== 'ALL' && item.modality !== activeFilter) return false;
    return true;
  });

  const activeInspector =
    (selectedEvidence && items.find((i) => i.id === selectedEvidence.id)) ||
    filteredItems[0] ||
    null;

  return (
    <section className="card modality-board-card">
      <div className="card-title">
        <div>
          <div className="card-kicker">02 // EVIDENCE POOL</div>
          <h2>证据列表</h2>
        </div>
        <div className="board-controls">
          {selectedCell && (
            <button type="button" className="filter-pill active" onClick={onClearCell}>
              评级: {selectedCell} ×
            </button>
          )}
        </div>
      </div>

      <div className="modality-tabs">
        <button
          type="button"
          className={`modality-tab ${activeFilter === 'ALL' ? 'active' : ''}`}
          onClick={() => setActiveFilter('ALL')}
        >
          <span>全部</span>
          <b>{items.length}</b>
        </button>
        {MODALITY_COLUMNS.map((col) => {
          const count = items.filter((i) => i.modality === col.key).length;
          return (
            <button
              key={col.key}
              type="button"
              className={`modality-tab tone-${col.tone} ${
                activeFilter === col.key ? 'active' : ''
              }`}
              onClick={() => setActiveFilter(col.key)}
            >
              <i className={`modality-dot dot-${col.tone}`} />
              <span>{col.label}</span>
              <b>{count}</b>
            </button>
          );
        })}
      </div>

      <div className="collector-split-layout">
        <div className="evidence-grid">
          {filteredItems.length === 0 ? (
            <div className="empty-filter-state">
              <span>无匹配证据</span>
            </div>
          ) : (
            filteredItems.map((e) => {
              const code = `${(e.reliability || 'C').toUpperCase()}${e.accuracy || 3}`;
              const isSelected = activeInspector?.id === e.id;
              const colMeta = MODALITY_COLUMNS.find((m) => m.key === e.modality);
              return (
                <article
                  className={`evidence-card ${e.silence_flip ? 'warning' : ''} ${
                    isSelected ? 'selected' : ''
                  }`}
                  key={e.id}
                  onClick={() => setSelectedEvidence(e)}
                >
                  <div className="evidence-top">
                    <div className="evidence-id-group">
                      <b className="evidence-id">{e.id}</b>
                      <span className={`modality-tag tone-${colMeta?.tone || 'slate'}`}>
                        {colMeta?.label || e.modality}
                      </span>
                    </div>
                    <div className="evidence-badges">
                      {e.silence_flip && <em className="silence-badge">SILENCE FLIP</em>}
                      <span className="admiralty-chip" title="Admiralty Rating">
                        {code}
                      </span>
                    </div>
                  </div>

                  <h3>{e.title}</h3>
                  <p>{e.excerpt}</p>

                  <div className="evidence-foot">
                    <small className="source-label">{e.source}</small>
                    <small className="duration-label">{e.days_active}d</small>
                  </div>
                </article>
              );
            })
          )}
        </div>

        {activeInspector && (
          <aside className="evidence-inspector">
            <div className="inspector-head">
              <span className="card-kicker">DETAIL</span>
              <code className="inspector-id">{activeInspector.id}</code>
            </div>

            <h4>{activeInspector.title}</h4>
            <p className="inspector-excerpt">{activeInspector.excerpt}</p>

            {activeInspector.silence_flip && (
              <div className="inspector-alert">
                <strong>⚠ 反常静默 (Silence Flip)</strong>
              </div>
            )}

            <dl className="inspector-meta-list">
              <div>
                <dt>指标 ID</dt>
                <dd>{activeInspector.indicator_id}</dd>
              </div>
              <div>
                <dt>来源</dt>
                <dd>{activeInspector.source}</dd>
              </div>
              <div>
                <dt>可靠度</dt>
                <dd>
                  {RELIABILITY_NAMES[(activeInspector.reliability || 'C').toUpperCase()] ||
                    activeInspector.reliability}
                </dd>
              </div>
              <div>
                <dt>准确度</dt>
                <dd>
                  {ACCURACY_NAMES[Number(activeInspector.accuracy) || 3] ||
                    activeInspector.accuracy}
                </dd>
              </div>
              <div>
                <dt>持续天数</dt>
                <dd>{activeInspector.days_active} 天</dd>
              </div>
              <div>
                <dt>时间 (UTC)</dt>
                <dd>
                  {activeInspector.captured_at
                    ? new Date(activeInspector.captured_at).toISOString().replace('T', ' ').slice(0, 19)
                    : '—'}
                </dd>
              </div>
            </dl>
          </aside>
        )}
      </div>
    </section>
  );
}
