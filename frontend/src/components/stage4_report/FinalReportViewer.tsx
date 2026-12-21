import { useState } from 'react';
import type { Report } from '../../types/osint';
import DualGaugeHeader from './DualGaugeHeader';
import QuadrantBadge from './QuadrantBadge';
import MaskirovkaAlertBox from './MaskirovkaAlertBox';

export default function FinalReportViewer({ report }: { report: Report }) {
  const [copied, setCopied] = useState(false);

  const download = () => {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([report.markdown], { type: 'text/markdown' }));
    a.download = `jouri-report-${report.rule_version}.md`;
    a.click();
  };

  const copyMarkdown = async () => {
    try {
      await navigator.clipboard.writeText(report.markdown);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      // ignore clipboard errors
    }
  };

  return (
    <section className="card report-card">
      <div className="card-title report-header">
        <div>
          <div className="card-kicker">04 // FINAL ADJUDICATION</div>
          <h2>最终裁决与研判报告</h2>
          <p>
            规则版本 <code>{report.rule_version}</code> · 综合置信度{' '}
            <strong>{report.confidence}%</strong> · 证据 {report.evidence.length} 项
          </p>
        </div>

        <div className="report-actions">
          <button type="button" className="ghost-button" onClick={copyMarkdown}>
            {copied ? '✓ 已复制 Markdown' : '复制全文'}
          </button>
          <button type="button" className="solid-button" onClick={download}>
            ↓ 导出 Markdown
          </button>
        </div>
      </div>

      <QuadrantBadge verdict={report.verdict} />
      <DualGaugeHeader report={report} />

      <div className="report-columns">
        <div className="report-main-col">
          <div className="report-panel-block">
            <div className="card-kicker">48H WATCHLIST</div>
            <h3>未来 48 小时重点追踪项</h3>
            <ul className="watchlist-grid">
              {report.watchlist.map((w, idx) => (
                <li key={w} className="watchlist-item">
                  <span className="watchlist-idx">W-0{idx + 1}</span>
                  <strong>{w}</strong>
                  <small>状态变化将触发重算</small>
                </li>
              ))}
            </ul>
          </div>

          <div className="report-panel-block">
            <div className="card-kicker">MARKDOWN BRIEF</div>
            <h3>结构化简报</h3>
            <pre className="markdown-preview">{report.markdown}</pre>
          </div>
        </div>

        <MaskirovkaAlertBox
          evidence={report.evidence}
          sayDoGap={report.say_do_gap}
          fatigue={report.fatigue}
        />
      </div>
    </section>
  );
}
