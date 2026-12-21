import type { Report } from '../../types/osint';

export default function DualGaugeHeader({ report }: { report: Report }) {
  const stockPct = Math.round(report.stock_ratio * 100);
  const stockOverThreshold = stockPct >= 60;
  const triggerOverThreshold = report.trigger_count >= 2;
  const brakeActive = report.brake_count >= 1;

  return (
    <div className="report-metrics-grid">
      {/* Gauge 1: R_stock */}
      <div className={`metric-gauge-card ${stockOverThreshold ? 'tone-amber' : ''}`}>
        <div className="gauge-top">
          <span className="gauge-code">R_STOCK // 前置存量就绪度</span>
          <em className="gauge-threshold">阈值 ≥ 60%</em>
        </div>
        <div className="gauge-value-row">
          <strong>{stockPct}%</strong>
          <small>{stockOverThreshold ? '达到临界规模' : '低于阈值'}</small>
        </div>
        <div className="gauge-track">
          <div
            className={`gauge-fill ${stockOverThreshold ? 'fill-amber' : 'fill-neutral'}`}
            style={{ width: `${Math.min(100, stockPct)}%` }}
          />
          <i className="gauge-marker" style={{ left: '60%' }} title="60% 阈值线" />
        </div>
      </div>

      {/* Gauge 2: I_trigger */}
      <div className={`metric-gauge-card ${triggerOverThreshold ? 'tone-red' : ''}`}>
        <div className="gauge-top">
          <span className="gauge-code">I_TRIGGER // 临界触发信号</span>
          <em className="gauge-threshold">触发阈值 ≥ 2</em>
        </div>
        <div className="gauge-value-row">
          <strong>{String(report.trigger_count).padStart(2, '0')}</strong>
          <small>{triggerOverThreshold ? '触发条件满足' : '待观察新增异动'}</small>
        </div>
        <div className="trigger-pips">
          {[1, 2, 3].map((pip) => (
            <span
              key={pip}
              className={`trigger-pip ${
                report.trigger_count >= pip
                  ? triggerOverThreshold
                    ? 'pip-red'
                    : 'pip-amber'
                  : ''
              }`}
            />
          ))}
        </div>
      </div>

      {/* Gauge 3: B_blocker */}
      <div className={`metric-gauge-card ${brakeActive ? 'tone-emerald' : ''}`}>
        <div className="gauge-top">
          <span className="gauge-code">B_BLOCKER // 刚性阻断约束</span>
          <em className="gauge-threshold">一票否决 ≥ 1</em>
        </div>
        <div className="gauge-value-row">
          <strong>{String(report.brake_count).padStart(2, '0')}</strong>
          <small>{brakeActive ? '硬性阻断生效' : '无刚性阻断'}</small>
        </div>
        <div className="gauge-track">
          <div
            className={`gauge-fill ${brakeActive ? 'fill-emerald' : 'fill-neutral'}`}
            style={{ width: brakeActive ? '100%' : '8%' }}
          />
        </div>
      </div>

      {/* Gauge 4: Say-Do Gap & Desensitization */}
      <div className="metric-gauge-card">
        <div className="gauge-top">
          <span className="gauge-code">SAY–DO GAP // 言行背离度</span>
          <em className={`fatigue-pill ${report.fatigue ? 'is-fatigued' : ''}`}>
            {report.fatigue ? '⚠ 常态化脱敏 (≥21d)' : '状态正常'}
          </em>
        </div>
        <div className="gauge-value-row">
          <strong>{report.say_do_gap}</strong>
          <small>公开口径与实质动作偏离度</small>
        </div>
        <div className="gauge-track">
          <div
            className="gauge-fill fill-purple"
            style={{ width: `${Math.min(100, report.say_do_gap)}%` }}
          />
        </div>
      </div>
    </div>
  );
}
