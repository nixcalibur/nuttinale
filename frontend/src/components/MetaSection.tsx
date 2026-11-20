import React, { useState, useEffect } from 'react';
import {
  ChevronRight,
  ChevronDown,
  ChevronUp,
  X,
  Search,
  History,
  FileText,
  ShieldAlert,
  Users,
  TrendingUp,
} from 'lucide-react';
import type {
  RoleMetaResponse,
  ChampionDetailResponse,
  RoleMetaColumn,
  RoleMetaItem,
} from '../types';
import { fetchChampionDetail } from '../api/client';
import { RoleIcon, toShortRoleKey } from './RoleIcon';

interface MetaSectionProps {
  metaData: RoleMetaResponse | null;
  season: number;
  league: string;
  patch: string;
  seasons: { id: number; label: string }[];
  leagues: string[];
  patches: string[];
  onSeasonChange: (season: number) => void;
  onLeagueChange: (league: string) => void;
  onPatchChange: (patch: string) => void;
}

export const MetaSection: React.FC<MetaSectionProps> = ({
  metaData,
  season,
  league,
  patch,
  seasons,
  leagues,
  patches,
  onSeasonChange,
  onLeagueChange,
  onPatchChange,
}) => {
  const [selectedChamp, setSelectedChamp] = useState<string | null>(null);
  const [detail, setDetail] = useState<ChampionDetailResponse | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  useEffect(() => {
    if (!selectedChamp) {
      setDetail(null);
      return;
    }
    setDetail(null);
    let isMounted = true;
    setLoadingDetail(true);

    fetchChampionDetail(selectedChamp, season, league, patch)
      .then((data) => {
        if (isMounted) setDetail(data);
      })
      .catch((err) => {
        console.error('Failed to load champion detail:', err);
      })
      .finally(() => {
        if (isMounted) setLoadingDetail(false);
      });

    return () => {
      isMounted = false;
    };
  }, [selectedChamp, season, league, patch]);

  const topRowRoles = [
    { key: 'top', title: 'TOP' },
    { key: 'jng', title: 'JUNGLE' },
    { key: 'mid', title: 'MID' },
  ];
  const botRowRoles = [
    { key: 'bot', title: 'ADC / BOT' },
    { key: 'sup', title: 'SUPPORT' },
  ];

  const getRoleColumn = (roleKey: string): RoleMetaColumn | undefined => {
    const target = toShortRoleKey(roleKey) || roleKey.toLowerCase();
    return metaData?.roles.find((r) => {
      const k = toShortRoleKey(r.role_key) || r.role_key.toLowerCase();
      return k === target;
    });
  };

  return (
    <section id="role-meta" style={{ marginBottom: '40px' }}>
      <div className="section-header">
        <h2 className="section-title">META</h2>
        <p className="section-desc">
          Top competitive priorities sorted by presence, win rate, and pick/ban priority.
        </p>
      </div>

      {/* Global Filter Bar */}
      <div className="filter-bar">
        <div className="filter-group">
          <label className="filter-label">SEASON</label>
          <select
            className="filter-select"
            value={season}
            onChange={(e) => onSeasonChange(Number(e.target.value))}
          >
            {seasons.map((s) => (
              <option key={s.id} value={s.id}>
                {s.label}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label className="filter-label">LEAGUE</label>
          <select
            className="filter-select"
            value={league}
            onChange={(e) => onLeagueChange(e.target.value)}
          >
            {leagues.map((lg) => (
              <option key={lg} value={lg}>
                {lg}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label className="filter-label">PATCH</label>
          <select
            className="filter-select"
            value={patch}
            onChange={(e) => onPatchChange(e.target.value)}
          >
            {patches.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* 3-2 Bento Grid */}
      <div className="meta-bento-grid">
        {/* Row 1: Top, Jungle, Mid */}
        <div className="meta-bento-row row-top">
          {topRowRoles.map((role) => {
            const col = getRoleColumn(role.key);
            return (
              <RoleCard
                key={role.key}
                roleKey={role.key}
                column={col}
                fallbackTitle={role.title}
                selectedChamp={selectedChamp}
                onSelectChamp={setSelectedChamp}
              />
            );
          })}
        </div>

        {/* Row 2: Bot, Support */}
        <div className="meta-bento-row row-bot">
          {botRowRoles.map((role) => {
            const col = getRoleColumn(role.key);
            return (
              <RoleCard
                key={role.key}
                roleKey={role.key}
                column={col}
                fallbackTitle={role.title}
                selectedChamp={selectedChamp}
                onSelectChamp={setSelectedChamp}
              />
            );
          })}
        </div>
      </div>

      {/* Why-Meta Interactive Drawer */}
      {selectedChamp && (
        <div className="meta-drawer">
          <div className="drawer-header">
            <div className="drawer-champ-info">
              {detail ? (
                <img
                  key={detail.icon_url}
                  src={detail.icon_url}
                  alt={detail.champion}
                  className="drawer-avatar"
                  loading="lazy"
                  referrerPolicy="no-referrer"
                  onError={(e) => {
                    (e.currentTarget as HTMLImageElement).style.display = 'none';
                  }}
                />
              ) : (
                <div className="drawer-avatar" style={{ background: 'var(--color-paper-3)' }} />
              )}
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <h3 className="drawer-title">{selectedChamp}</h3>
                  {detail && (
                    <span className="drawer-role-badge" style={{ display: 'inline-flex', alignItems: 'center', gap: '5px' }}>
                      <RoleIcon role={toShortRoleKey(detail.primary_role) || 'mid'} size={12} ariaHidden={true} />
                      <span>{detail.primary_role}</span>
                    </span>
                  )}
                </div>
                <div style={{ fontSize: '0.8rem', color: 'var(--color-muted)', marginTop: '2px' }}>
                  Season {season} · {league} · {patch}
                </div>
              </div>
            </div>

            <button
              type="button"
              className="drawer-close-btn"
              onClick={() => setSelectedChamp(null)}
              aria-label="Close details"
            >
              <X size={16} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
              CLOSE
            </button>
          </div>

          {loadingDetail ? (
            <div style={{ padding: '32px 0', textAlign: 'center', color: 'var(--color-muted)' }}>
              Synthesizing telemetry & match metrics...
            </div>
          ) : detail ? (
            <>
              {/* KPI Strip */}
              <div className="kpi-strip">
                <div className="kpi-card">
                  <div className="kpi-lbl">PRESENCE</div>
                  <div className="kpi-val" style={{ color: 'var(--color-blue-team)' }}>
                    {((detail.kpi.presence ?? 0) * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-lbl">WIN RATE</div>
                  <div
                    className="kpi-val"
                    style={{
                      color:
                        (detail.kpi.total_games ?? 0) === 0
                          ? 'var(--color-muted)'
                          : (detail.kpi.winrate ?? 0.5) >= 0.5
                          ? 'var(--color-success)'
                          : 'var(--color-error)',
                    }}
                  >
                    {(detail.kpi.total_games ?? 0) === 0 ? '0%' : `${((detail.kpi.winrate ?? 0) * 100).toFixed(1)}%`}
                  </div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--color-muted)', marginTop: '4px', fontVariantNumeric: 'tabular-nums' }}>
                    {detail.kpi.wins ?? 0}W - {detail.kpi.losses ?? 0}L
                  </div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-lbl">GAMES PLAYED</div>
                  <div className="kpi-val">{detail.kpi.total_games ?? 0}</div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--color-muted)', marginTop: '4px', fontVariantNumeric: 'tabular-nums' }}>
                    {(detail.kpi.total_games ?? 0) === 0 ? 'UNPLAYED' : 'RECORDED'}
                  </div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-lbl">AVG GD@15</div>
                  <div
                    className="kpi-val"
                    style={{
                      color:
                        (detail.kpi.gd15 ?? 0) >= 0
                          ? 'var(--color-success)'
                          : 'var(--color-error)',
                    }}
                  >
                    {(detail.kpi.gd15 ?? 0) > 0 ? '+' : ''}
                    {Math.round(detail.kpi.gd15 ?? 0)}
                  </div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-lbl">AVG DPM</div>
                  <div className="kpi-val">{Math.round(detail.kpi.dpm ?? 0)}</div>
                </div>
              </div>

              {/* Detail Grid */}
              <div className="drawer-grid">
                {/* Recent Games */}
                <div className="drawer-card">
                  <div className="drawer-card-title" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <History size={16} />
                    <span>RECENT GAMES</span>
                  </div>
                  {(!detail.recent_games || detail.recent_games.length === 0) ? (
                    <p style={{ fontSize: '0.82rem', color: 'var(--color-muted)' }}>
                      No recorded pro games match the current filters.
                    </p>
                  ) : (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                      {detail.recent_games.map((g, idx) => {
                        const isWin = g.result === 1;
                        return (
                          <div
                            key={`${g.date}-${g.playername}-${idx}`}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              gap: '8px',
                              background: 'var(--color-paper)',
                              padding: '6px 10px',
                              borderRadius: '6px',
                              border: '1px solid var(--color-rule)',
                              fontSize: '0.78rem',
                              fontVariantNumeric: 'tabular-nums',
                            }}
                          >
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '2px', minWidth: 0 }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                                <span style={{ color: 'var(--color-muted)', fontSize: '0.72rem' }}>{g.date}</span>
                                <span style={{ fontWeight: 700, color: 'var(--color-accent)', fontSize: '0.72rem' }}>
                                  {g.league}
                                </span>
                                <span style={{ fontWeight: 700, color: 'var(--color-ink-2)' }}>
                                  {g.playername}
                                </span>
                              </div>
                              <div style={{ color: 'var(--color-muted)', fontSize: '0.74rem', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {g.teamname} vs {g.opponent_team}
                              </div>
                            </div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
                              <span style={{ fontWeight: 700, color: 'var(--color-ink-2)' }}>
                                {g.kills}/{g.deaths}/{g.assists}
                              </span>
                              <span
                                style={{
                                  fontWeight: 800,
                                  fontSize: '0.72rem',
                                  padding: '2px 7px',
                                  borderRadius: '4px',
                                  background: isWin ? 'rgba(34, 197, 94, 0.14)' : 'rgba(239, 68, 68, 0.14)',
                                  color: isWin ? 'var(--color-success)' : 'var(--color-error)',
                                }}
                              >
                                {isWin ? 'W' : 'L'}
                              </span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                {/* Counters & Patch Notes */}
                <div className="drawer-card">
                  <div className="drawer-card-title" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <ShieldAlert size={16} />
                    <span>EMPIRICAL LANE COUNTERS</span>
                  </div>
                  {detail.counters.length === 0 ? (
                    <p style={{ fontSize: '0.82rem', color: 'var(--color-muted)' }}>
                      Insufficient sample size for empirical head-to-head counters.
                    </p>
                  ) : (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '16px' }}>
                      {detail.counters.map((cnt) => (
                        <div
                          key={cnt.opponent}
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between',
                            background: 'var(--color-paper)',
                            padding: '6px 10px',
                            borderRadius: '4px',
                            border: '1px solid var(--color-rule)',
                          }}
                        >
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <img
                              key={cnt.opponent_icon}
                              src={cnt.opponent_icon}
                              alt={cnt.opponent}
                              loading="lazy"
                              referrerPolicy="no-referrer"
                              style={{ width: '28px', height: '28px', borderRadius: '4px' }}
                              onError={(e) => {
                                (e.currentTarget as HTMLImageElement).style.display = 'none';
                              }}
                            />
                            <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>{cnt.opponent}</span>
                          </div>
                          <div style={{ display: 'flex', gap: '6px', fontSize: '0.75rem', fontVariantNumeric: 'tabular-nums', alignItems: 'center' }}>
                            <span style={{ color: 'var(--color-error)', fontWeight: 700 }}>
                              {Math.round(cnt.opponent_winrate * 100)}% WR
                            </span>
                            <span style={{ color: 'var(--color-muted)' }}>
                              - {cnt.wins}W / {cnt.losses}L
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {detail.patch_notes.length > 0 && (
                    <div style={{ marginTop: '14px' }}>
                      <div className="drawer-card-title" style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.82rem' }}>
                        <FileText size={15} />
                        <span>RECENT BALANCE CHANGES</span>
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {detail.patch_notes.map((pn, idx) => (
                          <div
                            key={idx}
                            style={{
                              background: 'var(--color-paper)',
                              padding: '6px 10px',
                              borderRadius: '4px',
                              fontSize: '0.78rem',
                              border: '1px solid var(--color-rule)',
                            }}
                          >
                            <span style={{ fontWeight: 700, color: 'var(--color-accent)', marginRight: '6px' }}>
                              [{pn.patch}]
                            </span>
                            <span style={{ fontWeight: 600, color: 'var(--color-ink-2)', marginRight: '6px' }}>
                              {pn.category}:
                            </span>
                            <span style={{ color: 'var(--color-muted)' }}>{pn.detail}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Top Teammate Synergies & Patch-by-Patch Trendline */}
              {((detail.top_synergies && detail.top_synergies.length > 0) ||
                (detail.patch_trend && detail.patch_trend.length > 0)) && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginTop: '16px' }}>
                  {detail.top_synergies && detail.top_synergies.length > 0 && (
                    <div className="drawer-card">
                      <div className="drawer-card-title" style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--color-success)' }}>
                        <Users size={16} />
                        <span>TOP TEAMMATE SYNERGIES</span>
                      </div>
                      <div
                        style={{
                          display: 'grid',
                          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
                          gap: '8px',
                        }}
                      >
                        {detail.top_synergies.map((s) => (
                          <div
                            key={s.teammate}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              padding: '8px 10px',
                              background: 'var(--color-paper)',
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
                                style={{ width: '30px', height: '30px', borderRadius: '4px' }}
                                onError={(e) => {
                                  (e.currentTarget as HTMLImageElement).style.display = 'none';
                                }}
                              />
                              <div>
                                <div style={{ fontSize: '0.84rem', fontWeight: 700 }}>{s.teammate}</div>
                                <div style={{ fontSize: '0.7rem', color: 'var(--color-muted)' }}>
                                  {s.games} games together
                                </div>
                              </div>
                            </div>
                            <div style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                              <div style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--color-success)' }}>
                                {(s.winrate * 100).toFixed(1)}% WR
                              </div>
                              <div style={{ fontSize: '0.72rem', color: 'var(--color-accent)' }}>
                                {s.wr_lift >= 0 ? '+' : ''}
                                {(s.wr_lift * 100).toFixed(1)}% Lift
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {detail.patch_trend && detail.patch_trend.length > 0 && (
                    <div className="drawer-card">
                      <div className="drawer-card-title" style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--color-accent)' }}>
                        <TrendingUp size={16} />
                        <span>SEASON {season} PATCH-BY-PATCH TELEMETRY TRENDLINE</span>
                      </div>
                      <MetaPatchTrendChart trend={detail.patch_trend} />
                    </div>
                  )}
                </div>
              )}
            </>
          ) : null}
        </div>
      )}
    </section>
  );
};

interface RoleCardProps {
  column: RoleMetaColumn | undefined;
  fallbackTitle: string;
  roleKey: string;
  selectedChamp: string | null;
  onSelectChamp: (name: string) => void;
}

const RoleCard = React.memo<RoleCardProps>(({
  column,
  fallbackTitle,
  roleKey,
  selectedChamp,
  onSelectChamp,
}) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const [roleSearch, setRoleSearch] = useState('');
  const title = fallbackTitle || column?.label;
  const allChamps: RoleMetaItem[] = column?.champions ?? [];
  const query = roleSearch.trim().toLowerCase();
  const isFiltering = query.length > 0;
  const champions: RoleMetaItem[] = isFiltering
    ? allChamps.filter((c) => c.champion.toLowerCase().includes(query))
    : isExpanded
    ? allChamps
    : allChamps.slice(0, 5);

  return (
    <div className={`role-card ${isExpanded || isFiltering ? 'expanded' : ''}`}>
      <div
        className="role-header"
        role="button"
        tabIndex={0}
        aria-expanded={isExpanded}
        onClick={() => setIsExpanded((prev) => !prev)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            setIsExpanded(!isExpanded);
          }
        }}
        style={{ cursor: 'pointer', gap: '8px' }}
        title={isExpanded ? 'Click to collapse to Top 5' : `Click to show all ${allChamps.length} champions`}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
          <RoleIcon role={roleKey} size={16} ariaHidden={true} />
          <span className="role-title">{title}</span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
          <div
            className="role-search-wrap"
            onClick={(e) => e.stopPropagation()}
            onKeyDown={(e) => e.stopPropagation()}
          >
            <Search size={12} style={{ color: 'var(--color-muted)', flexShrink: 0 }} />
            <input
              type="text"
              className="role-search-input"
              placeholder="Search..."
              aria-label={`Search ${title} champions`}
              value={roleSearch}
              onChange={(e) => setRoleSearch(e.target.value)}
            />
            {isFiltering && (
              <button
                type="button"
                className="role-search-clear"
                aria-label={`Clear ${title} search`}
                onClick={() => setRoleSearch('')}
              >
                ×
              </button>
            )}
          </div>

          {allChamps.length > 5 && (
            <div className="role-header-toggle" style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <span className="role-count-badge">
                {isFiltering
                  ? `${champions.length} ${champions.length === 1 ? 'MATCH' : 'MATCHES'}`
                  : isExpanded
                  ? `ALL ${allChamps.length}`
                  : `TOP 5 / ${allChamps.length}`}
              </span>
              {!isFiltering &&
                (isExpanded ? (
                  <ChevronUp size={12} className="role-toggle-chevron" />
                ) : (
                  <ChevronDown size={12} className="role-toggle-chevron" />
                ))}
            </div>
          )}
        </div>
      </div>

      <div className={`role-list ${isExpanded || isFiltering ? 'expanded' : ''}`}>
        {champions.length === 0 ? (
          <div style={{ padding: '16px', textAlign: 'center', color: 'var(--color-muted)', fontSize: '0.8rem' }}>
            {isFiltering ? 'No matching champion in this role' : 'No priority data'}
          </div>
        ) : (
          champions.map((c) => {
            const isSelected = selectedChamp === c.champion;
            const isPlayed = (c.games ?? 0) > 0;
            const wrDisplay = isPlayed
              ? `${Math.round(c.winrate * 100)}%`
              : '0%';
            const presPercent = isPlayed || (c.presence ?? 0) > 0
              ? `${(c.presence * 100).toFixed(1)}%`
              : '0%';
            const isPositiveWr = isPlayed ? c.winrate >= 0.5 : false;

            return (
              <div
                key={c.champion}
                className={`role-champ-row ${isSelected ? 'active' : ''} ${!isPlayed ? 'unplayed' : ''}`}
                role="button"
                tabIndex={0}
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectChamp(c.champion);
                }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelectChamp(c.champion);
                  }
                }}
                title={
                  isPlayed
                    ? `Click to inspect ${c.champion} — ${c.wins}W / ${c.losses}L (${presPercent} presence)`
                    : `Click to inspect ${c.champion} — Unplayed (0W / 0L)`
                }
              >
                <div className="champ-identity">
                  <span className="champ-rank">#{c.rank}</span>
                  <img
                    src={c.icon_url}
                    alt={c.champion}
                    className="champ-icon"
                    loading="lazy"
                    referrerPolicy="no-referrer"
                    onError={(e) => {
                      (e.currentTarget as HTMLImageElement).style.display = 'none';
                    }}
                  />
                  <span className="champ-name">{c.champion}</span>
                </div>

                <div className="champ-stats">
                  <span className="stat-pill presence" title="Presence in match">
                    {presPercent}
                  </span>
                  <span
                    className={`stat-pill winrate ${!isPlayed ? 'unplayed' : !isPositiveWr ? 'neg' : ''}`}
                    title={isPlayed ? `${c.wins}W - ${c.losses}L` : 'Unplayed in selected filter'}
                  >
                    {wrDisplay}
                  </span>
                  <ChevronRight size={14} style={{ color: 'var(--color-muted)', alignSelf: 'center' }} />
                </div>
              </div>
            );
          })
        )}
      </div>

      {!isFiltering && allChamps.length > 5 && (
        <button
          type="button"
          className="role-expand-btn"
          aria-expanded={isExpanded}
          onClick={(e) => {
            e.stopPropagation();
            setIsExpanded((prev) => !prev);
          }}
        >
          <span>{isExpanded ? 'Show top 5' : `Show all ${allChamps.length} champions`}</span>
          {isExpanded ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
        </button>
      )}
    </div>
  );
});

interface MetaPatchTrendChartProps {
  trend: Array<{ patch: string; winrate: number; presence: number; games_played: number }>;
}

const MetaPatchTrendChart: React.FC<MetaPatchTrendChartProps> = ({ trend }) => {
  if (trend.length === 0) return null;

  const width = 800;
  const height = 160;
  const padX = 40;
  const padY = 24;

  const chartW = width - padX * 2;
  const chartH = height - padY * 2;

  const stepX = trend.length > 1 ? chartW / (trend.length - 1) : chartW / 2;

  const wrPoints = trend.map((t, idx) => {
    const x = padX + idx * stepX;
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

        <path d={pathD} fill="none" stroke="var(--color-accent)" strokeWidth="2.5" />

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
