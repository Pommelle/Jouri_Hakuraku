import { useState } from 'react';

const SUGGESTED_CHANNELS = [
  'market_l2_feed',
  'regulatory_filings',
  'social_osint_feed',
  'gis_spatial_sensor',
  'supply_chain_tracker',
  'public_disclosure',
];

export default function SourceBinderModal({
  indicatorTitle,
  currentSources = [],
  availableSources = [],
  onClose,
  onSave,
}: {
  indicatorTitle: string;
  currentSources?: string[];
  availableSources?: string[];
  onClose: () => void;
  onSave: (sourceIds: string[]) => void;
}) {
  const [selected, setSelected] = useState<string[]>(currentSources);
  const [customInput, setCustomInput] = useState('');

  const allCandidates = Array.from(new Set([...availableSources, ...SUGGESTED_CHANNELS]));

  const toggleSource = (id: string) => {
    setSelected((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const addCustom = () => {
    const parsed = customInput
      .split(',')
      .map((v) => v.trim())
      .filter(Boolean);
    if (!parsed.length) return;
    setSelected((prev) => Array.from(new Set([...prev, ...parsed])));
    setCustomInput('');
  };

  const handleConfirm = () => {
    const extra = customInput
      .split(',')
      .map((v) => v.trim())
      .filter(Boolean);
    onSave(Array.from(new Set([...selected, ...extra])));
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <div>
            <div className="card-kicker">SOURCE BINDING</div>
            <h2>为「{indicatorTitle}」关联数据源</h2>
          </div>
          <button type="button" className="icon-close" onClick={onClose} aria-label="关闭">
            ×
          </button>
        </div>

        <div className="binder-candidates" style={{ marginTop: 14 }}>
          {allCandidates.map((src) => {
            const active = selected.includes(src);
            return (
              <button
                key={src}
                type="button"
                className={`source-chip-toggle ${active ? 'active' : ''}`}
                onClick={() => toggleSource(src)}
              >
                <span>{active ? '✓' : '+'}</span>
                <code>{src}</code>
              </button>
            );
          })}
        </div>

        <div className="binder-custom-row">
          <input
            autoFocus
            value={customInput}
            onChange={(e) => setCustomInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault();
                addCustom();
              }
            }}
            placeholder="输入自定义 source ID 或域名，逗号分隔…"
          />
          <button type="button" className="ghost-button" onClick={addCustom}>
            添加
          </button>
        </div>

        {selected.length > 0 && (
          <div className="binder-selected-summary">
            <small>已选 ({selected.length})：</small>
            <div className="chip-list">
              {selected.map((id) => (
                <span key={id} className="bound-chip">
                  {id}
                  <button type="button" onClick={() => toggleSource(id)} aria-label={`移除 ${id}`}>
                    ×
                  </button>
                </span>
              ))}
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button type="button" className="ghost-button" onClick={onClose}>
            取消
          </button>
          <button type="button" className="solid-button" onClick={handleConfirm}>
            保存 ({selected.length})
          </button>
        </div>
      </div>
    </div>
  );
}
