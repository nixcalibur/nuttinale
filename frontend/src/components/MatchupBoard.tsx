import React from 'react';
import type { DraftRelationships } from '../types';

interface MatchupBoardProps {
  relationships: DraftRelationships;
}

export const MatchupBoard: React.FC<MatchupBoardProps> = ({ relationships }) => {
  const lane_matchups = relationships.lane_matchups ?? [];

  if (lane_matchups.length === 0) {
    return null;
  }

  return (
    <details
      style={{
        marginTop: '14px',
        paddingTop: '12px',
        borderTop: '1px solid var(--color-rule)',
      }}
    >
      <summary
        style={{
          cursor: 'pointer',
          fontSize: '0.82rem',
          fontWeight: 700,
          color: 'var(--color-ink-2)',
          letterSpacing: '0.03em',
          userSelect: 'none',
        }}
      >
        Lane matchups
      </summary>

      <div className="matchup-lanes-pane" style={{ marginTop: '16px' }}>
        <div className="lanes-grid">
          {lane_matchups.map((lane) => {
            const isJg = lane.role === 'JG';
            return (
              <div key={lane.role} className="lane-matchup-card">
                <div className="lane-card-header">
                  <span className="lane-role-badge">{lane.role} MATCHUP</span>
                  {lane.empirical_record && (
                    <span className="empirical-badge">{lane.empirical_record}</span>
                  )}
                </div>

                <div className="lane-clash-header">
                  <div className="lane-side blue-side">
                    {lane.blue_icon && (
                      <img src={lane.blue_icon} alt={lane.blue_champion} className="lane-champ-avatar" />
                    )}
                    <div className="lane-champ-info">
                      <span className="champ-side-tag blue-tag">BLUE</span>
                      <span className="champ-name">{lane.blue_champion}</span>
                      {isJg && lane.blue_clear_time && (
                        <span className="clear-speed-tag">Clear: {lane.blue_clear_time}</span>
                      )}
                    </div>
                  </div>

                  <div className="lane-versus-divider">
                    <span className="vs-label">VS</span>
                  </div>

                  <div className="lane-side red-side">
                    <div className="lane-champ-info red-align">
                      <span className="champ-side-tag red-tag">RED</span>
                      <span className="champ-name">{lane.red_champion}</span>
                      {isJg && lane.red_clear_time && (
                        <span className="clear-speed-tag">Clear: {lane.red_clear_time}</span>
                      )}
                    </div>
                    {lane.red_icon && (
                      <img src={lane.red_icon} alt={lane.red_champion} className="lane-champ-avatar" />
                    )}
                  </div>
                </div>

                <div className="lane-metrics-body">
                  <div className="lane-metric-row">
                    <div className="metric-label-row">
                      <span className="metric-name">EARLY WAVE TEMPO & PRIORITY</span>
                      <span className={`metric-winner-tag winner-${lane.lane_prio_winner.toLowerCase()}`}>
                        {lane.lane_prio_winner === 'Even' ? 'EVEN PRIO' : `${lane.lane_prio_winner.toUpperCase()} LEADS`}
                      </span>
                    </div>
                    <p className="metric-desc">{lane.lane_prio_desc}</p>
                  </div>

                  <div className="lane-metric-row">
                    <div className="metric-label-row">
                      <span className="metric-name">0–15M TRADE POTENCY</span>
                      <span className={`metric-winner-tag winner-${lane.early_winner.toLowerCase()}`}>
                        {lane.early_winner === 'Even' ? 'EVEN TRADES' : `${lane.early_winner.toUpperCase()} LEADS`}
                      </span>
                    </div>
                    <p className="metric-desc">{lane.early_desc}</p>
                  </div>

                  {isJg && lane.clear_winner && (
                    <div className="lane-metric-row jg-specific-row">
                      <div className="metric-label-row">
                        <span className="metric-name">JUNGLE CLEAR SPEED BENCHMARK</span>
                        <span className={`metric-winner-tag winner-${lane.clear_winner.toLowerCase()}`}>
                          {lane.clear_winner === 'Even' ? 'SYNCED CLEARS' : `${lane.clear_winner.toUpperCase()} FASTER`}
                        </span>
                      </div>
                      <p className="metric-desc">{lane.clear_desc}</p>
                      {lane.jg_prio_desc && <p className="metric-sub-desc">{lane.jg_prio_desc}</p>}
                    </div>
                  )}

                  <div className="lane-metric-row">
                    <div className="metric-label-row">
                      <span className="metric-name">MID & LATE-GAME TRANSITION</span>
                    </div>
                    <p className="metric-desc">{lane.mid_late_desc}</p>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </details>
  );
};
