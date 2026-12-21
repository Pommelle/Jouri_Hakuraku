import { useState } from 'react';
import type { DebateMessage, Evidence } from '../../types/osint';
import EvidenceCitationTag from './EvidenceCitationTag';

export default function DebateSplitView({
  items,
  evidence = [],
}: {
  items: DebateMessage[];
  evidence?: Evidence[];
}) {
  const [roundFilter, setRoundFilter] = useState<'ALL' | 1 | 2>('ALL');
  const [citedId, setCitedId] = useState<string | null>(null);

  const rounds = Array.from(new Set(items.map((m) => m.round))).sort();
  const citedEvidence = citedId ? evidence.find((e) => e.id === citedId) : null;

  return (
    <section className="card arena-card">
      <div className="card-title">
        <div>
          <div className="card-kicker">03 // DEBATE</div>
          <h2>红蓝辩论</h2>
        </div>

        <div className="arena-controls">
          <div className="round-pills">
            <button
              type="button"
              className={`window-pill ${roundFilter === 'ALL' ? 'active' : ''}`}
              onClick={() => setRoundFilter('ALL')}
            >
              全部 ({items.length})
            </button>
            {rounds.map((r) => (
              <button
                key={r}
                type="button"
                className={`window-pill ${roundFilter === r ? 'active' : ''}`}
                onClick={() => setRoundFilter(r as 1 | 2)}
              >
                R{r}
              </button>
            ))}
          </div>
        </div>
      </div>

      {citedId && (
        <div className="cited-evidence-drawer">
          <div className="cited-drawer-head">
            <div>
              <span className="card-kicker">EVIDENCE</span>
              <strong>
                [{citedId}] {citedEvidence ? citedEvidence.title : '引用证据'}
              </strong>
            </div>
            <button type="button" className="ghost-button sm" onClick={() => setCitedId(null)}>
              ×
            </button>
          </div>
          {citedEvidence ? (
            <div className="cited-drawer-body">
              <p>{citedEvidence.excerpt}</p>
              <div className="cited-meta">
                <span>
                  评级: <b>{citedEvidence.reliability}{citedEvidence.accuracy}</b>
                </span>
                <span>
                  来源: <b>{citedEvidence.source}</b>
                </span>
                <span>
                  持续: <b>{citedEvidence.days_active}d</b>
                </span>
                {citedEvidence.silence_flip && <em className="silence-badge">SILENCE FLIP</em>}
              </div>
            </div>
          ) : (
            <p className="cited-drawer-empty">
              <code>{citedId}</code>
            </p>
          )}
        </div>
      )}

      <div className="debate-grid">
        {(['RED', 'BLUE'] as const).map((team) => {
          const teamMessages = items.filter(
            (m) => m.team === team && (roundFilter === 'ALL' || m.round === roundFilter)
          );
          const isRed = team === 'RED';
          return (
            <div className={`team-column ${isRed ? 'red' : 'blue'}`} key={team}>
              <div className="team-header">
                <div className="team-identity">
                  <span className={`team-vector ${isRed ? 'vector-red' : 'vector-blue'}`} />
                  <div>
                    <h3>{isRed ? '红方' : '蓝方'}</h3>
                  </div>
                </div>
                <span className="team-count">{teamMessages.length}</span>
              </div>

              <div className="team-messages">
                {teamMessages.map((m, i) => (
                  <article className="debate-message-card" key={`${m.round}-${i}`}>
                    <div className="message-meta">
                      <span className="round-tag">ROUND 0{m.round}</span>
                    </div>
                    <p className="message-body">{m.text}</p>
                    {m.evidence_ids.length > 0 && (
                      <div className="message-citations">
                        {m.evidence_ids.map((id) => (
                          <EvidenceCitationTag
                            key={id}
                            id={id}
                            active={citedId === id}
                            onClick={() => setCitedId(citedId === id ? null : id)}
                          />
                        ))}
                      </div>
                    )}
                  </article>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
