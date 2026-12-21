import type { Evidence } from '../../types/osint';

export default function MaskirovkaAlertBox({
  evidence = [],
  sayDoGap = 41,
  fatigue = false,
}: {
  evidence?: Evidence[];
  sayDoGap?: number;
  fatigue?: boolean;
}) {
  const softNarratives = evidence.filter((e) => e.modality === 'NARRATIVE_SOFT');
  const silenceFlips = evidence.filter((e) => e.silence_flip);

  return (
    <aside className="mask-box">
      <div className="mask-head">
        <div className="card-kicker">NARRATIVE AUDIT</div>
        <span className="mask-index">GAP {sayDoGap}</span>
      </div>

      <div className="mask-sublist" style={{ borderTop: 0, paddingTop: 10 }}>
        <div className="mask-item">
          <small>已降权舆论表态</small>
          <b>
            {softNarratives.length > 0
              ? softNarratives.map((s) => `${s.id} (${s.title})`).join('、')
              : '0'}
          </b>
        </div>
        <div className="mask-item">
          <small>反常静默信号</small>
          <b>
            {silenceFlips.length > 0
              ? silenceFlips.map((s) => `${s.id} (${s.title})`).join('、')
              : '无'}
          </b>
        </div>
        <div className="mask-item">
          <small>常态化脱敏 (≥21d)</small>
          <b>{fatigue ? '已触发' : '未触发'}</b>
        </div>
      </div>
    </aside>
  );
}
