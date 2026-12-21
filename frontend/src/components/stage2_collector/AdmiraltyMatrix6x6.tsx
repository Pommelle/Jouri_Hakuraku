import type { Evidence } from '../../types/osint';

const ROWS = [
  { key: 'A', label: 'A · 完全可靠' },
  { key: 'B', label: 'B · 通常可靠' },
  { key: 'C', label: 'C · 较为可靠' },
  { key: 'D', label: 'D · 不常可靠' },
  { key: 'E', label: 'E · 不可靠' },
  { key: 'F', label: 'F · 无法判断' },
];

const COLS = ['1', '2', '3', '4', '5', '6'];

const COL_LABELS: Record<string, string> = {
  '1': '1 · 多源证实',
  '2': '2 · 极可能真',
  '3': '3 · 可能为真',
  '4': '4 · 真实存疑',
  '5': '5 · 不大可能',
  '6': '6 · 无法判断',
};

export default function AdmiraltyMatrix6x6({
  items = [],
  intelligenceGaps = [],
  selectedCell = null,
  onSelectCell,
}: {
  items?: Evidence[];
  intelligenceGaps?: string[];
  selectedCell?: string | null;
  onSelectCell?: (cell: string | null) => void;
}) {
  const counts: Record<string, number> = {};
  for (const item of items) {
    const code = `${(item.reliability || 'C').toUpperCase()}${item.accuracy || 3}`;
    counts[code] = (counts[code] || 0) + 1;
  }

  const highGradeCount = items.filter(
    (e) => ['A', 'B'].includes((e.reliability || '').toUpperCase()) && [1, 2].includes(Number(e.accuracy))
  ).length;
  const silenceFlipCount = items.filter((e) => e.silence_flip).length;

  return (
    <section className="card admiralty-panel">
      <div className="admiralty-layout">
        <div className="admiralty-left">
          <div className="admiralty-head">
            <div>
              <div className="card-kicker">02 // ADMIRALTY 6×6</div>
              <h2>证据评级分布</h2>
            </div>
            {selectedCell && onSelectCell && (
              <button
                type="button"
                className="ghost-button sm"
                onClick={() => onSelectCell(null)}
              >
                清除 [{selectedCell}] ×
              </button>
            )}
          </div>

          <div className="matrix-table-wrap">
            <div className="matrix-col-headers">
              <span className="matrix-corner">REL \ ACC</span>
              {COLS.map((c) => (
                <span key={c} className="matrix-col-head" title={COL_LABELS[c]}>
                  {c}
                </span>
              ))}
            </div>

            {ROWS.map((row) => (
              <div className="matrix-row" key={row.key}>
                <span className="matrix-row-head" title={row.label}>
                  <b>{row.key}</b>
                  <small>{row.label.split(' · ')[1]}</small>
                </span>
                {COLS.map((col) => {
                  const code = `${row.key}${col}`;
                  const count = counts[code] || 0;
                  const isSelected = selectedCell === code;
                  const isHighGrade = ['A', 'B'].includes(row.key) && ['1', '2'].includes(col);
                  return (
                    <button
                      type="button"
                      key={code}
                      onClick={() => onSelectCell && onSelectCell(isSelected ? null : code)}
                      className={`matrix-cell ${count > 0 ? 'hit' : ''} ${
                        isHighGrade && count > 0 ? 'high-grade' : ''
                      } ${isSelected ? 'selected' : ''}`}
                      title={`${row.label} / ${COL_LABELS[col]} (${count})`}
                    >
                      <small className="cell-code">{code}</small>
                      <strong className="cell-count">{count > 0 ? count : '·'}</strong>
                    </button>
                  );
                })}
              </div>
            ))}
          </div>
        </div>

        <div className="admiralty-right">
          <div className="card-kicker">SUMMARY</div>
          <div className="admiralty-stats-grid" style={{ marginTop: 12 }}>
            <div className="stat-box">
              <small>证据总数</small>
              <strong>{String(items.length).padStart(2, '0')}</strong>
            </div>
            <div className="stat-box highlight-emerald">
              <small>高可信 (A-B/1-2)</small>
              <strong>{String(highGradeCount).padStart(2, '0')}</strong>
            </div>
            <div className={`stat-box ${silenceFlipCount > 0 ? 'highlight-red' : ''}`}>
              <small>反常静默</small>
              <strong>{String(silenceFlipCount).padStart(2, '0')}</strong>
            </div>
            <div className={`stat-box ${intelligenceGaps.length > 0 ? 'highlight-amber' : ''}`}>
              <small>无响应源</small>
              <strong>{String(intelligenceGaps.length).padStart(2, '0')}</strong>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
