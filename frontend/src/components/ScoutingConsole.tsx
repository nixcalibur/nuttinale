import React, { useState, useEffect } from 'react';
import {
  Search,
  Users,
  Crosshair,
  TrendingUp,
  Sliders,
} from 'lucide-react';
import type {
  ChampionRosterItem,
  ChampionScoutResponse,
} from '../types';
import { fetchScout } from '../api/client';
import { RoleIcon } from './RoleIcon';

interface ScoutingConsoleProps {
  season: number;
  champions: ChampionRosterItem[];
  defaultChampion?: string;
}

export const ScoutingConsole: React.FC<ScoutingConsoleProps> = ({
  season,
  champions,
  defaultChampion = 'Aatrox',
}) => {
  const [selectedChampion, setSelectedChampion] = useState(defaultChampion);
  const [scoutData, setScoutData] = useState<ChampionScoutResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [searchFilter, setSearchFilter] = useState('');

  useEffect(() => {
    let isMounted = true;
    setLoading(true);

    fetchScout(selectedChampion, season)
      .then((data) => {
        if (isMounted) setScoutData(data);
      })
      .catch((err) => {
        console.error('Failed to load scout data:', err);
      })
      .finally(() => {
        if (isMounted) setLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, [selectedChampion, season]);

  const filteredChamps = champions.filter((c) =>
    c.name.toLowerCase().includes(searchFilter.toLowerCase().trim())
  );

  return (
    <section id="scouting" style={{ marginBottom: '40px' }}>
      <div className="section-header">
        <h2 className="section-title">SCOUTING CONSOLE</h2>
        <p className="section-desc">
          Empirical 10-axis capability matrix, tactical profiles, and patch-by-patch telemetry.
        </p>
      </div>

      {/* Champion Quick Selector */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '16px',
          marginBottom: '20px',
          flexWrap: 'wrap',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Search size={16} style={{ color: 'var(--color-muted)' }} />
          <input
            type="text"
            placeholder="Search champion..."
            className="grid-search"
            value={searchFilter}
            onChange={(e) => setSearchFilter(e.target.value)}
            style={{ width: '180px' }}
          />
        </div>

        <div className="scout-chips-scroll">
          {filteredChamps.slice(0, 10).map((c) => (
            <button
              key={c.name}
              type="button"
              className={`role-tab-btn ${selectedChampion === c.name ? 'active' : ''}`}
              onClick={() => {
                setSelectedChampion(c.name);
                setSearchFilter('');
              }}
              style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <img
                src={c.icon_url}
                alt={c.name}
                loading="lazy"
                referrerPolicy="no-referrer"
                style={{ width: '18px', height: '18px', borderRadius: '3px' }}
              />
              {c.name}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div style={{ padding: '48px 0', textAlign: 'center', color: 'var(--color-muted)' }}>
          Computing neural capability vectors and telemetry...
        </div>
      ) : scoutData ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Header & KPI */}
          <div
            style={{
              background: 'var(--color-paper-2)',
              border: '1px solid var(--color-rule)',
              borderRadius: 'var(--radius-card)',
              padding: '20px',
            }}
          >
            {/* Champion Identity Header */}
            <div className="scout-identity-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                <img
                  src={scoutData.icon_url}
                  alt={scoutData.champion}
                  loading="lazy"
                  referrerPolicy="no-referrer"
                  style={{ width: '64px', height: '64px', borderRadius: '8px', border: '2px solid var(--color-accent)' }}
                />
                <div>
                  <h3 style={{ margin: 0, fontSize: '1.4rem', fontWeight: 800, color: 'var(--color-ink-2)' }}>
                    {scoutData.champion}
                  </h3>
                  <div style={{ display: 'flex', gap: '6px', marginTop: '6px' }}>
                    {scoutData.assigned_roles.map((r) => (
                      <span
                        key={r}
                        style={{
                          fontSize: '0.72rem',
                          fontWeight: 700,
                          padding: '2px 8px',
                          borderRadius: '4px',
                          background: 'rgba(200, 155, 60, 0.15)',
                          color: 'var(--color-accent)',
                          border: '1px solid rgba(200, 155, 60, 0.3)',
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '5px',
                        }}
                      >
                        <RoleIcon role={r} size={12} ariaHidden={true} />
                        <span>{r.toUpperCase()}</span>
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            {/* Full-Width Telemetry KPI Strip */}
            <div className="kpi-strip scout-kpi-strip">
              <div className="kpi-card">
                <div className="kpi-lbl">WIN RATE</div>
                <div
                  className="kpi-val"
                  style={{
                    color:
                      (scoutData.kpi.winrate ?? 0.5) >= 0.5
                        ? 'var(--color-success)'
                        : 'var(--color-error)',
                  }}
                >
                  {((scoutData.kpi.winrate ?? 0.5) * 100).toFixed(1)}%
                </div>
              </div>
              <div className="kpi-card">
                <div className="kpi-lbl">PEAK PRESENCE</div>
                <div className="kpi-val" style={{ color: 'var(--color-blue-team)' }}>
                  {((scoutData.kpi.peak_presence ?? 0) * 100).toFixed(1)}%
                </div>
              </div>
              <div className="kpi-card">
                <div className="kpi-lbl">GAMES</div>
                <div className="kpi-val">{scoutData.kpi.total_games ?? 0}</div>
              </div>
              <div className="kpi-card">
                <div className="kpi-lbl">AVG GD@15</div>
                <div
                  className="kpi-val"
                  style={{
                    color:
                      (scoutData.kpi.gd15 ?? 0) >= 0
                        ? 'var(--color-success)'
                        : 'var(--color-error)',
                  }}
                >
                  {(scoutData.kpi.gd15 ?? 0) > 0 ? '+' : ''}
                  {Math.round(scoutData.kpi.gd15 ?? 0)}
                </div>
              </div>
            </div>

            {/* 10-Axis Radar / Meter Grid */}
            <div style={{ marginTop: '20px' }}>
              <div
                style={{
                  fontSize: '0.78rem',
                  fontWeight: 700,
                  color: 'var(--color-accent)',
                  letterSpacing: '0.04em',
                  marginBottom: '12px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                }}
              >
                <Sliders size={15} />
                <span>10-AXIS TACTICAL CAPABILITY METERS</span>
              </div>

              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
                  gap: '12px 24px',
                }}
              >
                {scoutData.ratings_10_axis.map((axis) => {
                  const pct = Math.min(Math.max((axis.score / 10) * 100, 10), 100);
                  const isHigh = axis.score >= 8;

                  return (
                    <div key={axis.axis} style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem' }}>
                        <span style={{ color: 'var(--color-ink-2)', fontWeight: 600 }}>
                          {axis.label}
                        </span>
                        <span style={{ fontWeight: 800, color: isHigh ? 'var(--color-accent)' : 'var(--color-muted)' }}>
                          {axis.score} / 10
                        </span>
                      </div>
                      <div
                        style={{
                          height: '6px',
                          borderRadius: '3px',
                          background: 'var(--color-paper-3)',
                          overflow: 'hidden',
                        }}
                      >
                        <div
                          style={{
                            width: `${pct}%`,
                            height: '100%',
                            background: isHigh ? 'var(--color-accent)' : 'var(--color-blue-team)',
                            borderRadius: '3px',
                            transition: 'width 0.4s ease',
                          }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Dual Columns: Matchup Counters & Synergies */}
          <div className="scout-dual-cols">
            {/* Direct Counters */}
            <div
              style={{
                background: 'var(--color-paper-2)',
                border: '1px solid var(--color-rule)',
                borderRadius: 'var(--radius-card)',
                padding: '16px',
              }}
            >
              <div
                style={{
                  fontSize: '0.8rem',
                  fontWeight: 700,
                  color: 'var(--color-error)',
                  letterSpacing: '0.04em',
                  marginBottom: '12px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                }}
              >
                <Crosshair size={15} />
                <span>TOP COMPETITIVE COUNTERS</span>
              </div>

              {scoutData.top_counters.length === 0 ? (
                <p style={{ fontSize: '0.8rem', color: 'var(--color-muted)' }}>
                  No decisive negative matchups recorded with significant sample size.
                </p>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {scoutData.top_counters.map((c, i) => (
                    <div
                      key={i}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: '8px 10px',
                        background: 'var(--color-paper-3)',
                        borderRadius: '4px',
                        border: '1px solid var(--color-rule)',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <img
                          src={c.opponent_icon}
                          alt={c.opponent}
                          loading="lazy"
                          referrerPolicy="no-referrer"
                          style={{ width: '32px', height: '32px', borderRadius: '4px' }}
                        />
                        <div>
                          <div style={{ fontSize: '0.86rem', fontWeight: 700 }}>{c.opponent}</div>
                          <div style={{ fontSize: '0.7rem', color: 'var(--color-muted)' }}>
                            {c.role} · {c.games} games
                          </div>
                        </div>
                      </div>

                      <div style={{ textAlign: 'right' }}>
                        <div style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--color-error)' }}>
                          {Math.round(c.opponent_winrate * 100)}% Opp WR
                        </div>
                        <div style={{ fontSize: '0.72rem', color: 'var(--color-muted)' }}>
                          {c.wins}W / {c.losses}L
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Top Synergies */}
            <div
              style={{
                background: 'var(--color-paper-2)',
                border: '1px solid var(--color-rule)',
                borderRadius: 'var(--radius-card)',
                padding: '16px',
              }}
            >
              <div
                style={{
                  fontSize: '0.8rem',
                  fontWeight: 700,
                  color: 'var(--color-success)',
                  letterSpacing: '0.04em',
                  marginBottom: '12px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                }}
              >
                <Users size={15} />
                <span>TOP TEAMMATE SYNERGIES</span>
              </div>

              {scoutData.top_synergies.length === 0 ? (
                <p style={{ fontSize: '0.8rem', color: 'var(--color-muted)' }}>
                  No notable duo winrate lifts recorded in pro telemetry.
                </p>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {scoutData.top_synergies.map((s, i) => (
                    <div
                      key={i}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: '8px 10px',
                        background: 'var(--color-paper-3)',
                        borderRadius: '4px',
                        border: '1px solid var(--color-rule)',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <img
                          src={s.teammate_icon}
                          alt={s.teammate}
                          loading="lazy"
                          referrerPolicy="no-referrer"
                          style={{ width: '32px', height: '32px', borderRadius: '4px' }}
                        />
                        <div>
                          <div style={{ fontSize: '0.86rem', fontWeight: 700 }}>{s.teammate}</div>
                          <div style={{ fontSize: '0.7rem', color: 'var(--color-muted)' }}>
                            {s.games} games together
                          </div>
                        </div>
                      </div>

                      <div style={{ textAlign: 'right' }}>
                        <div style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--color-success)' }}>
                          {(s.winrate * 100).toFixed(1)}% WR
                        </div>
                        <div style={{ fontSize: '0.72rem', color: 'var(--color-accent)' }}>
                          +{(s.wr_lift * 100).toFixed(1)}% Lift
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* SVG Patch Trendline Chart */}
          {scoutData.patch_trend.length > 0 && (
            <div
              style={{
                background: 'var(--color-paper-2)',
                border: '1px solid var(--color-rule)',
                borderRadius: 'var(--radius-card)',
                padding: '20px',
              }}
            >
              <div
                style={{
                  fontSize: '0.78rem',
                  fontWeight: 700,
                  color: 'var(--color-accent)',
                  letterSpacing: '0.04em',
                  marginBottom: '16px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                }}
              >
                <TrendingUp size={15} />
                <span>SEASON {season} PATCH-BY-PATCH TELEMETRY TRENDLINE</span>
              </div>

              <PatchTrendChart trend={scoutData.patch_trend} />
            </div>
          )}
        </div>
      ) : null}
    </section>
  );
};

interface PatchTrendChartProps {
  trend: Array<{ patch: string; winrate: number; presence: number; games_played: number }>;
}

const PatchTrendChart: React.FC<PatchTrendChartProps> = ({ trend }) => {
  if (trend.length === 0) return null;

  const width = 800;
  const height = 160;
  const padX = 40;
  const padY = 24;

  const chartW = width - padX * 2;
  const chartH = height - padY * 2;

  const stepX = trend.length > 1 ? chartW / (trend.length - 1) : chartW / 2;

  // Points for Win Rate
  const wrPoints = trend.map((t, idx) => {
    const x = padX + idx * stepX;
    // WR range clamp 0.2 to 0.8
    const clampedWr = Math.max(0.2, Math.min(0.8, t.winrate));
    const y = padY + chartH - ((clampedWr - 0.2) / 0.6) * chartH;
    return { x, y, patch: t.patch, val: t.winrate, games: t.games_played };
  });

  const pathD = wrPoints.reduce(
    (acc, pt, idx) => (idx === 0 ? `M ${pt.x} ${pt.y}` : `${acc} L ${pt.x} ${pt.y}`),
    ''
  );

  const baseline50Y = padY + chartH - ((0.5 - 0.2) / 0.6) * chartH;

  return (
    <div style={{ width: '100%', overflowX: 'auto' }}>
      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', maxHeight: '200px' }}>
        {/* 50% baseline */}
        <line
          x1={padX}
          y1={baseline50Y}
          x2={width - padX}
          y2={baseline50Y}
          stroke="rgba(255,255,255,0.15)"
          strokeDasharray="4 4"
        />
        <text
          x={padX - 8}
          y={baseline50Y + 3}
          fill="var(--color-muted)"
          fontSize="10"
          textAnchor="end"
        >
          50%
        </text>

        {/* Path line */}
        <path d={pathD} fill="none" stroke="var(--color-accent)" strokeWidth="2.5" />

        {/* Data points */}
        {wrPoints.map((pt, idx) => (
          <g key={idx}>
            <circle
              cx={pt.x}
              cy={pt.y}
              r="4"
              fill="var(--color-accent)"
              stroke="var(--color-paper)"
              strokeWidth="2"
            />
            <text
              x={pt.x}
              y={height - 4}
              fill="var(--color-muted)"
              fontSize="10"
              textAnchor="middle"
            >
              {pt.patch}
            </text>
            <text
              x={pt.x}
              y={pt.y - 8}
              fill="var(--color-ink-2)"
              fontSize="10"
              fontWeight="700"
              textAnchor="middle"
            >
              {(pt.val * 100).toFixed(0)}%
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
};
