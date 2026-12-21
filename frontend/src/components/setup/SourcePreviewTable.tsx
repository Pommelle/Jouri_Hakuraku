import type { RawObservation } from '../../types/osint';

export default function SourcePreviewTable({ items }: { items: RawObservation[] }) {
  if (!items.length) return null;
  return (
    <section className="card preview-card">
      <div className="card-kicker">03 // NORMALIZED OBSERVATION PREVIEW</div>
      <div className="preview-head">
        <h2>解析结果预览</h2>
        <span>共 {items.length} 条记录 · 已自动推算可靠度评级与静默标记</span>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>自动生成标题</th>
              <th>核心事实摘要</th>
              <th>通道类型</th>
              <th>自动评级</th>
              <th>关联指标</th>
              <th>解析置信度</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            {items.map((i) => {
              const pct = Math.round(i.parse_confidence * 100);
              const meta = i.metadata || {};
              const rating =
                meta.reliability && meta.accuracy
                  ? `${meta.reliability}${meta.accuracy}`
                  : 'C3';
              const silenceFlip = Boolean(meta.silence_flip);
              const indicatorId = meta.indicator_id || '未指定(按绑定)';
              return (
                <tr key={i.observation_id}>
                  <td className="td-title">
                    {i.title || '—'}
                    {silenceFlip && (
                      <em className="silence-badge" style={{ marginLeft: 8 }}>
                        SILENCE FLIP
                      </em>
                    )}
                  </td>
                  <td className="td-excerpt">{(i.content || '').slice(0, 96)}</td>
                  <td>
                    <code className="table-code">
                      {meta.adapter || i.source_kind || i.content_type}
                    </code>
                  </td>
                  <td>
                    <span className="admiralty-chip">{rating}</span>
                  </td>
                  <td>
                    <code className="table-code">{indicatorId}</code>
                  </td>
                  <td>
                    <div className="confidence-cell">
                      <span>{pct}%</span>
                      <div className="mini-bar">
                        <i style={{ width: `${pct}%` }} />
                      </div>
                    </div>
                  </td>
                  <td>
                    <span className={`status-tag ${i.needs_review ? 'warn' : 'ok'}`}>
                      {i.needs_review ? '建议人工复核' : '可直接入库'}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
