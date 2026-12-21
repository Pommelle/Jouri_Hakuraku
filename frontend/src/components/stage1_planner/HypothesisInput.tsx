import { useState } from 'react';

const WINDOW_OPTIONS = [7, 14, 30, 60];

export default function HypothesisInput({
  onStart,
  disabled,
}: {
  onStart: (h: string, w: number) => void;
  disabled?: boolean;
  sourceCount?: number;
}) {
  const [h, setH] = useState('');
  const [w, setW] = useState(30);

  return (
    <section className="card hypothesis-card">
      <div className="card-header-bar">
        <div>
          <div className="card-kicker">01 // HYPOTHESIS</div>
          <h2>分析议题</h2>
        </div>
      </div>

      <div className="textarea-wrap">
        <textarea
          value={h}
          onChange={(e) => setH(e.target.value)}
          placeholder="输入待研判的议题或假设…"
          rows={3}
        />
      </div>

      <div className="hypothesis-foot">
        <div className="window-selector">
          <span className="field-caption">时间窗口</span>
          <div className="window-pills">
            {WINDOW_OPTIONS.map((days) => (
              <button
                key={days}
                type="button"
                className={`window-pill ${w === days ? 'active' : ''}`}
                onClick={() => setW(days)}
              >
                {days}天
              </button>
            ))}
          </div>
          <label className="window-custom">
            <input
              type="number"
              min={1}
              max={365}
              value={w}
              onChange={(e) => setW(Math.max(1, +e.target.value || 1))}
            />
            <span>天</span>
          </label>
        </div>

        <button
          className="primary-cta"
          disabled={disabled || h.trim().length < 5}
          onClick={() => onStart(h.trim(), w)}
        >
          <span>{disabled ? '拆解中…' : '生成指标'}</span>
          <i aria-hidden="true">→</i>
        </button>
      </div>
    </section>
  );
}
