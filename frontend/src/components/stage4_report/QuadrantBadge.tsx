import type { Report } from '../../types/osint';

export const VERDICT_LABELS: Record<Report['verdict'], string> = {
  IMMINENT_STRIKE: '临界触发 · 即将落地',
  COERCIVE_STACKING: '条件蓄势 · 悬而未决',
  ROUTINE_FRICTION: '常态波动 · 条件未满',
};

const VERDICT_META: Record<
  Report['verdict'],
  {
    title: string;
    rule: string;
    formula: string;
    tone: 'imminent_strike' | 'coercive_stacking' | 'routine_friction';
  }
> = {
  IMMINENT_STRIKE: {
    title: VERDICT_LABELS.IMMINENT_STRIKE,
    rule: 'RULE A',
    formula: 'R_stock ≥ 60%  ∧  I_trigger ≥ 2  ∧  B_blocker = 0',
    tone: 'imminent_strike',
  },
  COERCIVE_STACKING: {
    title: VERDICT_LABELS.COERCIVE_STACKING,
    rule: 'RULE B',
    formula: 'R_stock ≥ 60%  ∧  I_trigger = 0  ∧  B_blocker = 0',
    tone: 'coercive_stacking',
  },
  ROUTINE_FRICTION: {
    title: VERDICT_LABELS.ROUTINE_FRICTION,
    rule: 'RULE C',
    formula: 'R_stock < 60%  ∨  B_blocker ≥ 1',
    tone: 'routine_friction',
  },
};

export default function QuadrantBadge({ verdict }: { verdict: Report['verdict'] }) {
  const meta = VERDICT_META[verdict];
  return (
    <div className={`verdict-banner ${meta.tone}`}>
      <div className="verdict-banner-top">
        <span className={`verdict-badge ${meta.tone}`}>
          <i className="verdict-dot" />
          {meta.title}
        </span>
        <code className="verdict-rule-code">{meta.rule}</code>
        <code className="verdict-formula">{meta.formula}</code>
      </div>
    </div>
  );
}
