import React, { useState, useMemo } from 'react';
import type { DraftRelationships } from '../types';

interface MatchupBoardProps {
  relationships: DraftRelationships;
  onSelectChampion?: (champion: string) => void;
}

type TabType = 'WEB' | 'LANES' | 'MATRIX';
type FilterType = 'ALL' | 'COUNTERS' | 'SYNERGIES';

export const MatchupBoard: React.FC<MatchupBoardProps> = ({
  relationships,
  onSelectChampion,
}) => {
  const [activeTab, setActiveTab] = useState<TabType>('WEB');
  const [edgeFilter, setEdgeFilter] = useState<FilterType>('ALL');
  const [hoveredChamp, setHoveredChamp] = useState<string | null>(null);
  const [selectedChamp, setSelectedChamp] = useState<string | null>(null);

  const {
    blue_nodes = [],
    red_nodes = [],
    counter_edges = [],
    synergy_edges = [],
    lane_matchups = [],
    dimensions = [],
    damage_breakdown = {
      blue: { AD: 0, AP: 0, Tank: 0 },
      red: { AD: 0, AP: 0, Tank: 0 },
    },
  } = relationships;

  // Compute node positions on 960 x 500 SVG canvas
  const nodePositions = useMemo(() => {
    const map: Record<string, { x: number; y: number; side: 'Blue' | 'Red'; role: string }> = {};
    const yOffsets = [60, 150, 240, 330, 420];

    blue_nodes.forEach((n, idx) => {
      map[n.champion] = {
        x: 130,
        y: yOffsets[idx] ?? 60 + idx * 90,
        side: 'Blue',
        role: n.role,
      };
    });

    red_nodes.forEach((n, idx) => {
      map[n.champion] = {
        x: 830,
        y: yOffsets[idx] ?? 60 + idx * 90,
        side: 'Red',
        role: n.role,
      };
    });

    return map;
  }, [blue_nodes, red_nodes]);

  const activeFocusChamp = hoveredChamp || selectedChamp;

  // Filter edges based on filter button and active champion isolation
  const visibleCounters = useMemo(() => {
    if (edgeFilter === 'SYNERGIES') return [];
    return counter_edges;
  }, [counter_edges, edgeFilter]);

  const visibleSynergies = useMemo(() => {
    if (edgeFilter === 'COUNTERS') return [];
    return synergy_edges;
  }, [synergy_edges, edgeFilter]);

  const isEdgeHighlighted = (source: string, target: string) => {
    if (!activeFocusChamp) return true;
    return source === activeFocusChamp || target === activeFocusChamp;
  };

  const isNodeHighlighted = (champ: string) => {
    if (!activeFocusChamp) return true;
    if (champ === activeFocusChamp) return true;
    const connectedCounter = counter_edges.some(
      (e) =>
        (e.source === activeFocusChamp && e.target === champ) ||
        (e.target === activeFocusChamp && e.source === champ)
    );
    const connectedSynergy = synergy_edges.some(
      (s) =>
        (s.champ_a === activeFocusChamp && s.champ_b === champ) ||
        (s.champ_b === activeFocusChamp && s.champ_a === champ)
    );
    return connectedCounter || connectedSynergy;
  };

  const activeRelationshipsForFocus = useMemo(() => {
    if (!activeFocusChamp) return null;
    const countersAgainst = counter_edges.filter((e) => e.target === activeFocusChamp);
    const countersAdvantage = counter_edges.filter((e) => e.source === activeFocusChamp);
    const synergies = synergy_edges.filter(
      (s) => s.champ_a === activeFocusChamp || s.champ_b === activeFocusChamp
    );
    return { countersAgainst, countersAdvantage, synergies };
  }, [activeFocusChamp, counter_edges, synergy_edges]);

  const handleNodeClick = (champ: string) => {
    setSelectedChamp((prev) => (prev === champ ? null : champ));
    if (onSelectChampion) {
      onSelectChampion(champ);
    }
  };

  return (
    <div className="matchup-board">
      {/* Board Header & Tab Navigation */}
      <div className="matchup-board-header">
        <div className="matchup-board-title-group">
          <span className="matchup-board-tag">COMPOSITE TACTICAL BOARD</span>
          <h3 className="matchup-board-title">5v5 Matchup & Synergy Web</h3>
        </div>

        <div className="matchup-tabs">
          <button
            type="button"
            className={`matchup-tab ${activeTab === 'WEB' ? 'active' : ''}`}
            onClick={() => setActiveTab('WEB')}
          >
            INTERACTIVE WEB
          </button>
          <button
            type="button"
            className={`matchup-tab ${activeTab === 'LANES' ? 'active' : ''}`}
            onClick={() => setActiveTab('LANES')}
          >
            LANE MATCHUPS ({lane_matchups.length})
          </button>
          <button
            type="button"
            className={`matchup-tab ${activeTab === 'MATRIX' ? 'active' : ''}`}
            onClick={() => setActiveTab('MATRIX')}
          >
            TACTICAL MATRIX
          </button>
        </div>
      </div>

      {/* ── TAB 1: INTERACTIVE SVG WEB ────────────────────────────────────── */}
      {activeTab === 'WEB' && (
        <div className="matchup-web-pane">
          {/* Controls Bar */}
          <div className="matchup-web-toolbar">
            <div className="matchup-filter-group">
              <span className="filter-label">FILTER EDGES:</span>
              <button
                type="button"
                className={`subtab-btn ${edgeFilter === 'ALL' ? 'active' : ''}`}
                onClick={() => setEdgeFilter('ALL')}
              >
                ALL ({counter_edges.length + synergy_edges.length})
              </button>
              <button
                type="button"
                className={`subtab-btn ${edgeFilter === 'COUNTERS' ? 'active' : ''}`}
                onClick={() => setEdgeFilter('COUNTERS')}
              >
                COUNTERS ({counter_edges.length})
              </button>
              <button
                type="button"
                className={`subtab-btn ${edgeFilter === 'SYNERGIES' ? 'active' : ''}`}
                onClick={() => setEdgeFilter('SYNERGIES')}
              >
                SYNERGIES ({synergy_edges.length})
              </button>
            </div>

            <div className="matchup-web-legend">
              <span className="legend-item legend-counter">
                <span className="legend-line counter-line" />
                COUNTER ADVANTAGE
              </span>
              <span className="legend-item legend-synergy">
                <span className="legend-line synergy-line" />
                TEAM SYNERGY
              </span>
              {activeFocusChamp && (
                <button
                  type="button"
                  className="reset-focus-btn"
                  onClick={() => {
                    setHoveredChamp(null);
                    setSelectedChamp(null);
                  }}
                >
                  RESET ISOLATION ({activeFocusChamp})
                </button>
              )}
            </div>
          </div>

          {/* SVG Canvas */}
          <div className="svg-canvas-container">
            <svg
              viewBox="0 0 960 500"
              className="matchup-canvas"
              preserveAspectRatio="xMidYMid meet"
            >
              <defs>
                {/* Glow & Shadow Filters */}
                <filter id="node-glow" x="-20%" y="-20%" width="140%" height="140%">
                  <feGaussianBlur stdDeviation="3" result="blur" />
                  <feComposite in="SourceGraphic" in2="blur" operator="over" />
                </filter>
                <linearGradient id="counter-grad-blue-red" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#ef4444" stopOpacity="0.85" />
                  <stop offset="100%" stopColor="#f87171" stopOpacity="0.85" />
                </linearGradient>
                <linearGradient id="counter-grad-red-blue" x1="100%" y1="0%" x2="0%" y2="0%">
                  <stop offset="0%" stopColor="#ef4444" stopOpacity="0.85" />
                  <stop offset="100%" stopColor="#f87171" stopOpacity="0.85" />
                </linearGradient>
                <linearGradient id="synergy-grad" x1="0%" y1="0%" x2="0%" y2="100%">
                  <stop offset="0%" stopColor="#eab308" stopOpacity="0.8" />
                  <stop offset="100%" stopColor="#ca8a04" stopOpacity="0.8" />
                </linearGradient>
              </defs>

              {/* Background Grid Lines & Center Axis */}
              <line
                x1="480"
                y1="30"
                x2="480"
                y2="470"
                stroke="var(--color-border)"
                strokeDasharray="4 6"
                strokeOpacity="0.4"
              />
              <text
                x="480"
                y="24"
                textAnchor="middle"
                className="canvas-center-label"
              >
                RIVER TACTICAL DIVIDE
              </text>

              {/* Counter Edges (Red Arcs) */}
              {visibleCounters.map((edge, idx) => {
                const p1 = nodePositions[edge.source];
                const p2 = nodePositions[edge.target];
                if (!p1 || !p2) return null;

                const highlighted = isEdgeHighlighted(edge.source, edge.target);
                const opacity = highlighted ? 0.9 : 0.12;
                const strokeWidth = highlighted ? 2.5 : 1.2;

                // Cubic Bezier curve crossing river
                const cx1 = p1.x + (p2.x - p1.x) * 0.45;
                const cy1 = p1.y;
                const cx2 = p1.x + (p2.x - p1.x) * 0.55;
                const cy2 = p2.y;
                const d = `M ${p1.x} ${p1.y} C ${cx1} ${cy1}, ${cx2} ${cy2}, ${p2.x} ${p2.y}`;

                const midX = (p1.x + p2.x) / 2;
                const midY = (p1.y + p2.y) / 2;

                return (
                  <g key={`cnt-${edge.source}-${edge.target}-${idx}`} className="edge-group">
                    <path
                      d={d}
                      fill="none"
                      stroke={edge.source_side === 'Blue' ? 'url(#counter-grad-blue-red)' : 'url(#counter-grad-red-blue)'}
                      strokeWidth={strokeWidth}
                      strokeOpacity={opacity}
                      strokeLinecap="round"
                      className="counter-path"
                    />
                    {highlighted && (
                      <g transform={`translate(${midX}, ${midY})`} className="edge-badge">
                        <rect
                          x="-42"
                          y="-10"
                          width="84"
                          height="20"
                          rx="4"
                          fill="#18181b"
                          stroke="#ef4444"
                          strokeWidth="1"
                        />
                        <text
                          x="0"
                          y="4"
                          textAnchor="middle"
                          fill="#fecaca"
                          fontSize="9"
                          fontWeight="700"
                          fontFamily="var(--font-mono)"
                        >
                          {edge.winrate ? `${Math.round(edge.winrate * 100)}% WR` : 'COUNTER'}
                        </text>
                      </g>
                    )}
                  </g>
                );
              })}

              {/* Synergy Edges (Gold Arcs) */}
              {visibleSynergies.map((edge, idx) => {
                const p1 = nodePositions[edge.champ_a];
                const p2 = nodePositions[edge.champ_b];
                if (!p1 || !p2) return null;

                const highlighted = isEdgeHighlighted(edge.champ_a, edge.champ_b);
                const opacity = highlighted ? 0.9 : 0.12;
                const strokeWidth = highlighted ? 2.5 : 1.2;

                // Arc bowing outward or inwards within team column
                const bowDelta = edge.side === 'Blue' ? -45 : 45;
                const ctrlX = p1.x + bowDelta;
                const ctrlY = (p1.y + p2.y) / 2;
                const d = `M ${p1.x} ${p1.y} Q ${ctrlX} ${ctrlY} ${p2.x} ${p2.y}`;

                return (
                  <g key={`syn-${edge.champ_a}-${edge.champ_b}-${idx}`} className="edge-group">
                    <path
                      d={d}
                      fill="none"
                      stroke="url(#synergy-grad)"
                      strokeWidth={strokeWidth}
                      strokeOpacity={opacity}
                      strokeLinecap="round"
                      strokeDasharray="5 3"
                      className="synergy-path"
                    />
                  </g>
                );
              })}

              {/* Blue Nodes (Left Column) */}
              {blue_nodes.map((node) => {
                const pos = nodePositions[node.champion];
                if (!pos) return null;
                const isSelected = selectedChamp === node.champion;
                const isHovered = hoveredChamp === node.champion;
                const highlighted = isNodeHighlighted(node.champion);
                const opacity = highlighted ? 1 : 0.25;

                return (
                  <g
                    key={`b-node-${node.champion}`}
                    transform={`translate(${pos.x}, ${pos.y})`}
                    className="canvas-node node-blue"
                    opacity={opacity}
                    style={{ cursor: 'pointer', transition: 'opacity 0.2s ease' }}
                    onMouseEnter={() => setHoveredChamp(node.champion)}
                    onMouseLeave={() => setHoveredChamp(null)}
                    onClick={() => handleNodeClick(node.champion)}
                  >
                    <circle
                      r="28"
                      fill="#0f172a"
                      stroke={isSelected ? '#38bdf8' : isHovered ? '#60a5fa' : '#1e3a8a'}
                      strokeWidth={isSelected ? 3 : 2}
                      filter={isSelected ? 'url(#node-glow)' : undefined}
                    />
                    <clipPath id={`clip-${node.champion}`}>
                      <circle r="25" />
                    </clipPath>
                    {node.icon_url && (
                      <image
                        href={node.icon_url}
                        x="-25"
                        y="-25"
                        width="50"
                        height="50"
                        clipPath={`url(#clip-${node.champion})`}
                        preserveAspectRatio="xMidYMid slice"
                      />
                    )}
                    {/* Role Pill */}
                    <rect
                      x="-18"
                      y="16"
                      width="36"
                      height="16"
                      rx="3"
                      fill="#0284c7"
                    />
                    <text
                      x="0"
                      y="28"
                      textAnchor="middle"
                      fill="#ffffff"
                      fontSize="9"
                      fontWeight="800"
                      fontFamily="var(--font-mono)"
                    >
                      {node.role}
                    </text>
                    {/* Champion Name Label */}
                    <text
                      x="-38"
                      y="4"
                      textAnchor="end"
                      fill="#e2e8f0"
                      fontSize="12"
                      fontWeight="700"
                      fontFamily="var(--font-sans)"
                    >
                      {node.champion}
                    </text>
                  </g>
                );
              })}

              {/* Red Nodes (Right Column) */}
              {red_nodes.map((node) => {
                const pos = nodePositions[node.champion];
                if (!pos) return null;
                const isSelected = selectedChamp === node.champion;
                const isHovered = hoveredChamp === node.champion;
                const highlighted = isNodeHighlighted(node.champion);
                const opacity = highlighted ? 1 : 0.25;

                return (
                  <g
                    key={`r-node-${node.champion}`}
                    transform={`translate(${pos.x}, ${pos.y})`}
                    className="canvas-node node-red"
                    opacity={opacity}
                    style={{ cursor: 'pointer', transition: 'opacity 0.2s ease' }}
                    onMouseEnter={() => setHoveredChamp(node.champion)}
                    onMouseLeave={() => setHoveredChamp(null)}
                    onClick={() => handleNodeClick(node.champion)}
                  >
                    <circle
                      r="28"
                      fill="#18181b"
                      stroke={isSelected ? '#f43f5e' : isHovered ? '#fb7185' : '#881337'}
                      strokeWidth={isSelected ? 3 : 2}
                      filter={isSelected ? 'url(#node-glow)' : undefined}
                    />
                    <clipPath id={`clip-${node.champion}`}>
                      <circle r="25" />
                    </clipPath>
                    {node.icon_url && (
                      <image
                        href={node.icon_url}
                        x="-25"
                        y="-25"
                        width="50"
                        height="50"
                        clipPath={`url(#clip-${node.champion})`}
                        preserveAspectRatio="xMidYMid slice"
                      />
                    )}
                    {/* Role Pill */}
                    <rect
                      x="-18"
                      y="16"
                      width="36"
                      height="16"
                      rx="3"
                      fill="#e11d48"
                    />
                    <text
                      x="0"
                      y="28"
                      textAnchor="middle"
                      fill="#ffffff"
                      fontSize="9"
                      fontWeight="800"
                      fontFamily="var(--font-mono)"
                    >
                      {node.role}
                    </text>
                    {/* Champion Name Label */}
                    <text
                      x="38"
                      y="4"
                      textAnchor="start"
                      fill="#e2e8f0"
                      fontSize="12"
                      fontWeight="700"
                      fontFamily="var(--font-sans)"
                    >
                      {node.champion}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>

          {/* Focused Champion Relationship Details Drawer */}
          {activeRelationshipsForFocus && activeFocusChamp && (
            <div className="focused-champ-inspector">
              <div className="inspector-header">
                <span className="inspector-badge">ISOLATED FOCUS</span>
                <span className="inspector-champ-name">{activeFocusChamp}</span>
                <span className="inspector-sub">Direct lane counters, team synergies, and cross-map interactions</span>
              </div>

              <div className="inspector-grid">
                {/* Advantages */}
                <div className="inspector-col advantage-col">
                  <span className="col-heading">COUNTER ADVANTAGES OVER OPPONENT</span>
                  {activeRelationshipsForFocus.countersAdvantage.length === 0 ? (
                    <p className="empty-subtext">No direct counter advantages registered.</p>
                  ) : (
                    activeRelationshipsForFocus.countersAdvantage.map((c, i) => (
                      <div key={i} className="inspector-card card-advantage">
                        <div className="card-top">
                          <span className="card-vs">VS {c.target} ({c.target_role})</span>
                          {c.winrate && <span className="card-stat">{Math.round(c.winrate * 100)}% WR</span>}
                          {c.gd15 !== undefined && c.gd15 !== 0 && (
                            <span className="card-stat-sec">+{Math.round(c.gd15)} GD15</span>
                          )}
                        </div>
                        <p className="card-reason">{c.reason}</p>
                      </div>
                    ))
                  )}
                </div>

                {/* Counters Against */}
                <div className="inspector-col threat-col">
                  <span className="col-heading">VULNERABILITIES & OPPOSING THREATS</span>
                  {activeRelationshipsForFocus.countersAgainst.length === 0 ? (
                    <p className="empty-subtext">No severe opposing counter threats detected.</p>
                  ) : (
                    activeRelationshipsForFocus.countersAgainst.map((c, i) => (
                      <div key={i} className="inspector-card card-threat">
                        <div className="card-top">
                          <span className="card-vs">THREAT: {c.source} ({c.source_role})</span>
                          {c.winrate && <span className="card-stat-threat">{Math.round(c.winrate * 100)}% Opp WR</span>}
                        </div>
                        <p className="card-reason">{c.reason}</p>
                      </div>
                    ))
                  )}
                </div>

                {/* Synergies */}
                <div className="inspector-col synergy-col">
                  <span className="col-heading">TEAMMATE SYNERGIES</span>
                  {activeRelationshipsForFocus.synergies.length === 0 ? (
                    <p className="empty-subtext">Standard team baseline; no heavy combo lift.</p>
                  ) : (
                    activeRelationshipsForFocus.synergies.map((s, i) => (
                      <div key={i} className="inspector-card card-synergy">
                        <div className="card-top">
                          <span className="card-vs">
                            COMBO WITH {s.champ_a === activeFocusChamp ? s.champ_b : s.champ_a}
                          </span>
                          <span className="card-badge-synergy">{s.label}</span>
                        </div>
                        <p className="card-reason">{s.reason}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ── TAB 2: LANE-BY-LANE BREAKDOWN ──────────────────────────────────── */}
      {activeTab === 'LANES' && (
        <div className="matchup-lanes-pane">
          <div className="lanes-grid">
            {lane_matchups.map((lane) => {
              const isJg = lane.role === 'JG';
              return (
                <div key={lane.role} className="lane-matchup-card">
                  {/* Card Header with Role & Versus Avatars */}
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

                  {/* Lane Breakdown Metrics */}
                  <div className="lane-metrics-body">
                    {/* Early Push Priority */}
                    <div className="lane-metric-row">
                      <div className="metric-label-row">
                        <span className="metric-name">EARLY WAVE TEMPO & PRIORITY</span>
                        <span className={`metric-winner-tag winner-${lane.lane_prio_winner.toLowerCase()}`}>
                          {lane.lane_prio_winner === 'Even' ? 'EVEN PRIO' : `${lane.lane_prio_winner.toUpperCase()} LEADS`}
                        </span>
                      </div>
                      <p className="metric-desc">{lane.lane_prio_desc}</p>
                    </div>

                    {/* 0-15m Trade Potency */}
                    <div className="lane-metric-row">
                      <div className="metric-label-row">
                        <span className="metric-name">0–15M TRADE POTENCY</span>
                        <span className={`metric-winner-tag winner-${lane.early_winner.toLowerCase()}`}>
                          {lane.early_winner === 'Even' ? 'EVEN TRADES' : `${lane.early_winner.toUpperCase()} LEADS`}
                        </span>
                      </div>
                      <p className="metric-desc">{lane.early_desc}</p>
                    </div>

                    {/* Jungle Clear & Scuttle Dueling (JG only) */}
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

                    {/* Scaling & Teamfight Transition */}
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
      )}

      {/* ── TAB 3: TACTICAL MATRIX & DAMAGE PROFILE ────────────────────────── */}
      {activeTab === 'MATRIX' && (
        <div className="matchup-matrix-pane">
          {/* Damage Profile Comparison */}
          <div className="damage-profile-section">
            <span className="section-label">DAMAGE DIVERSITY PROFILE</span>
            <div className="damage-cards-row">
              <div className="damage-card blue-damage-card">
                <div className="damage-card-top">
                  <span className="team-indicator blue-indicator">BLUE TEAM DAMAGE COMPOSITION</span>
                </div>
                <div className="damage-bars">
                  <div className="damage-type-bar">
                    <div className="dmg-label-row">
                      <span className="dmg-name">PHYSICAL (AD)</span>
                      <span className="dmg-val">{damage_breakdown.blue.AD} PICKS</span>
                    </div>
                    <div className="progress-track">
                      <div
                        className="progress-fill ad-fill"
                        style={{ width: `${(damage_breakdown.blue.AD / 5) * 100}%` }}
                      />
                    </div>
                  </div>
                  <div className="damage-type-bar">
                    <div className="dmg-label-row">
                      <span className="dmg-name">MAGIC (AP)</span>
                      <span className="dmg-val">{damage_breakdown.blue.AP} PICKS</span>
                    </div>
                    <div className="progress-track">
                      <div
                        className="progress-fill ap-fill"
                        style={{ width: `${(damage_breakdown.blue.AP / 5) * 100}%` }}
                      />
                    </div>
                  </div>
                  <div className="damage-type-bar">
                    <div className="dmg-label-row">
                      <span className="dmg-name">UTILITY / TANK</span>
                      <span className="dmg-val">{damage_breakdown.blue.Tank} PICKS</span>
                    </div>
                    <div className="progress-track">
                      <div
                        className="progress-fill tank-fill"
                        style={{ width: `${(damage_breakdown.blue.Tank / 5) * 100}%` }}
                      />
                    </div>
                  </div>
                </div>
              </div>

              <div className="damage-card red-damage-card">
                <div className="damage-card-top">
                  <span className="team-indicator red-indicator">RED TEAM DAMAGE COMPOSITION</span>
                </div>
                <div className="damage-bars">
                  <div className="damage-type-bar">
                    <div className="dmg-label-row">
                      <span className="dmg-name">PHYSICAL (AD)</span>
                      <span className="dmg-val">{damage_breakdown.red.AD} PICKS</span>
                    </div>
                    <div className="progress-track">
                      <div
                        className="progress-fill ad-fill"
                        style={{ width: `${(damage_breakdown.red.AD / 5) * 100}%` }}
                      />
                    </div>
                  </div>
                  <div className="damage-type-bar">
                    <div className="dmg-label-row">
                      <span className="dmg-name">MAGIC (AP)</span>
                      <span className="dmg-val">{damage_breakdown.red.AP} PICKS</span>
                    </div>
                    <div className="progress-track">
                      <div
                        className="progress-fill ap-fill"
                        style={{ width: `${(damage_breakdown.red.AP / 5) * 100}%` }}
                      />
                    </div>
                  </div>
                  <div className="damage-type-bar">
                    <div className="dmg-label-row">
                      <span className="dmg-name">UTILITY / TANK</span>
                      <span className="dmg-val">{damage_breakdown.red.Tank} PICKS</span>
                    </div>
                    <div className="progress-track">
                      <div
                        className="progress-fill tank-fill"
                        style={{ width: `${(damage_breakdown.red.Tank / 5) * 100}%` }}
                      />
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* 10-Dimension Tactical Scales */}
          <div className="dimensions-section">
            <span className="section-label">10-AXIS TACTICAL & SCALING DIMENSIONS</span>
            <div className="dimensions-list">
              {dimensions.map((dim) => {
                const total = dim.blue_score + dim.red_score || 1;
                const bluePct = Math.round((dim.blue_score / total) * 100);
                const redPct = 100 - bluePct;

                return (
                  <div key={dim.key} className="dimension-row-card">
                    <div className="dimension-header-line">
                      <div className="dim-name-group">
                        <span className="dim-title">{dim.name}</span>
                        <span className="dim-desc-tooltip">{dim.desc}</span>
                      </div>
                      <div className="dim-winner-badge">
                        <span className={`dim-tag winner-${dim.winner.toLowerCase()}`}>
                          {dim.verdict}
                        </span>
                      </div>
                    </div>

                    {/* Comparative Score Bar */}
                    <div className="dim-bar-comparison">
                      <div className="dim-score blue-score-txt">{dim.blue_score}</div>
                      <div className="dim-split-track">
                        <div
                          className="dim-fill-blue"
                          style={{ width: `${bluePct}%` }}
                          title={`Blue: ${dim.blue_score}`}
                        />
                        <div
                          className="dim-fill-red"
                          style={{ width: `${redPct}%` }}
                          title={`Red: ${dim.red_score}`}
                        />
                      </div>
                      <div className="dim-score red-score-txt">{dim.red_score}</div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
