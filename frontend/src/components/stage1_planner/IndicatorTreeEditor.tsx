import { useState } from 'react';
import type { Indicator, IndicatorTree, Modality } from '../../types/osint';
import SourceBinderModal from './SourceBinderModal';

const MODALITY_META: Record<
  Modality,
  {
    label: string;
    code: string;
    desc: string;
    tone: 'amber' | 'red' | 'emerald' | 'slate';
  }
> = {
  HARD_STOCK_SHOW: {
    label: '前置筹备（存量）',
    code: 'STOCK',
    desc: '已投入的资源、资金、产能或制度铺垫 · 未撤回则势能持续有效',
    tone: 'amber',
  },
  HARD_CONSUMABLE_TRIGGER: {
    label: '临界触发（异动）',
    code: 'TRIGGER',
    desc: '短期高成本不可逆动作，或日常惯例信号的反常中断（静默反转）',
    tone: 'red',
  },
  PEACE_HARD_BRAKE: {
    label: '刚性阻断（否决）',
    code: 'BLOCKER',
    desc: '法律、财务、技术或物理上的硬性门槛 · 激活即一票否决短期落地',
    tone: 'emerald',
  },
  NARRATIVE_SOFT: {
    label: '舆论表态（叙事）',
    code: 'NARRATIVE',
    desc: '低成本官方声明、辟谣或市场放风 · 仅测算言行背离度，不抵消硬信号',
    tone: 'slate',
  },
};

export default function IndicatorTreeEditor({
  tree,
  onToggle,
  onBind,
  onAddIndicator,
  onRemoveIndicator,
  onApprove,
  onRegenerate,
  onNewTopic,
  sources,
}: {
  tree: IndicatorTree;
  onToggle: (id: string, v: boolean) => void;
  onBind: (id: string, sourceIds: string[]) => void;
  onAddIndicator?: (indicator: Indicator) => void;
  onRemoveIndicator?: (id: string) => void;
  onApprove: () => void;
  onRegenerate?: () => void;
  onNewTopic?: () => void;
  sources: string[];
}) {
  const [bindingIndicator, setBindingIndicator] = useState<Indicator | null>(null);
  const [showAddForm, setShowAddForm] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [newDimension, setNewDimension] = useState('市场');
  const [newModality, setNewModality] = useState<Modality>('HARD_CONSUMABLE_TRIGGER');
  const [newDays, setNewDays] = useState(0);

  const selectedCount = tree.indicators.filter((i) => i.selected).length;
  const groups = Object.entries(MODALITY_META) as Array<[Modality, (typeof MODALITY_META)[Modality]]>;

  const handleCreateIndicator = () => {
    if (!newTitle.trim() || !onAddIndicator) return;
    const customId = `cus-${Date.now().toString().slice(-4)}`;
    onAddIndicator({
      id: customId,
      title: newTitle.trim(),
      description: newDesc.trim() || '自定义观测指标',
      dimension: newDimension,
      modality: newModality,
      selected: true,
      days_active: newDays,
      source_ids: [],
    });
    setNewTitle('');
    setNewDesc('');
    setShowAddForm(false);
  };

  return (
    <section className="card tree-card">
      <div className="card-title tree-header">
        <div>
          <div className="card-kicker">01 // INDICATORS</div>
          <h2>{tree.hypothesis}</h2>
          <p className="hypothesis-summary">
            <em className="window-tag">{tree.window_days} 天窗口</em>
          </p>
        </div>

        <div className="tree-header-actions">
          <span className="selection-counter">
            <strong>{selectedCount}</strong> / {tree.indicators.length}
          </span>
          {onNewTopic && (
            <button type="button" className="ghost-button" onClick={onNewTopic}>
              更换议题
            </button>
          )}
          {onRegenerate && (
            <button type="button" className="ghost-button" onClick={onRegenerate}>
              重新拆解
            </button>
          )}
          {onAddIndicator && (
            <button
              type="button"
              className="ghost-button"
              onClick={() => setShowAddForm(!showAddForm)}
            >
              {showAddForm ? '收起' : '+ 添加指标'}
            </button>
          )}
          <button
            type="button"
            className="primary-cta"
            disabled={selectedCount === 0}
            onClick={onApprove}
          >
            <span>确认并收集证据</span>
            <i aria-hidden="true">→</i>
          </button>
        </div>
      </div>

      {showAddForm && (
        <div className="custom-indicator-form">
          <div className="custom-form-grid">
            <label>
              <span>指标名称</span>
              <input
                className="osint-input"
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="指标名称"
              />
            </label>
            <label>
              <span>信号类型</span>
              <select
                className="osint-input"
                value={newModality}
                onChange={(e) => setNewModality(e.target.value as Modality)}
              >
                {groups.map(([mod, meta]) => (
                  <option key={mod} value={mod}>
                    {meta.label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>领域</span>
              <select
                className="osint-input"
                value={newDimension}
                onChange={(e) => setNewDimension(e.target.value)}
              >
                <option value="资金">资金</option>
                <option value="市场">市场</option>
                <option value="运营">运营</option>
                <option value="供应链">供应链</option>
                <option value="监管">监管</option>
                <option value="技术">技术</option>
                <option value="治理">治理</option>
                <option value="舆情">舆情</option>
                <option value="地缘">地缘</option>
              </select>
            </label>
            <label>
              <span>已持续天数</span>
              <input
                type="number"
                min={0}
                className="osint-input mono-input"
                value={newDays}
                onChange={(e) => setNewDays(Math.max(0, +e.target.value || 0))}
              />
            </label>
            <label className="wide">
              <span>说明</span>
              <input
                className="osint-input"
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
                placeholder="观测说明（可选）"
              />
            </label>
          </div>
          <div className="custom-form-foot">
            <button type="button" className="ghost-button" onClick={() => setShowAddForm(false)}>
              取消
            </button>
            <button
              type="button"
              className="solid-button"
              disabled={!newTitle.trim()}
              onClick={handleCreateIndicator}
            >
              添加
            </button>
          </div>
        </div>
      )}

      <div className="tree-grid">
        {groups.map(([mod, meta]) => {
          const groupItems = tree.indicators.filter((i) => i.modality === mod);
          const groupSelected = groupItems.filter((i) => i.selected).length;
          return (
            <div className={`indicator-group tone-${meta.tone}`} key={mod}>
              <div className="group-head">
                <div className="group-title-row">
                  <span className={`modality-dot dot-${meta.tone}`} />
                  <strong>{meta.label}</strong>
                  <code className="group-code">{meta.code}</code>
                  <b className="group-count">
                    {groupSelected}/{groupItems.length}
                  </b>
                </div>
                <p className="group-desc">{meta.desc}</p>
              </div>

              <div className="indicator-list">
                {groupItems.map((i) => (
                  <div
                    className={`indicator-row ${i.selected ? 'is-selected' : 'is-muted'}`}
                    key={i.id}
                  >
                    <label className="indicator-check-wrap">
                      <input
                        type="checkbox"
                        checked={i.selected}
                        onChange={(e) => onToggle(i.id, e.target.checked)}
                      />
                    </label>

                    <div className="indicator-main">
                      <div className="indicator-title-line">
                        <code className="indicator-id">{i.id}</code>
                        <span className="dimension-pill">{i.dimension}</span>
                        <strong>{i.title}</strong>
                      </div>
                      <small className="indicator-desc">{i.description}</small>

                      <div className="indicator-sources-bar">
                        {i.source_ids.map((src) => (
                          <span key={src} className="bound-source-tag">
                            {src}
                          </span>
                        ))}
                        <button
                          type="button"
                          className="bind-trigger-btn"
                          onClick={() => setBindingIndicator(i)}
                        >
                          + 数据源
                        </button>
                        {i.id.startsWith('cus-') && onRemoveIndicator && (
                          <button
                            type="button"
                            className="remove-indicator-btn"
                            onClick={() => onRemoveIndicator(i.id)}
                          >
                            删除
                          </button>
                        )}
                      </div>
                    </div>

                    <div className="indicator-meta-right">
                      <em className={`days-badge ${i.days_active >= 21 ? 'fatigue-warn' : ''}`}>
                        {i.days_active}d
                      </em>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      {bindingIndicator && (
        <SourceBinderModal
          indicatorTitle={bindingIndicator.title}
          currentSources={bindingIndicator.source_ids}
          availableSources={sources}
          onClose={() => setBindingIndicator(null)}
          onSave={(nextSources) => {
            onBind(bindingIndicator.id, nextSources);
            setBindingIndicator(null);
          }}
        />
      )}
    </section>
  );
}
