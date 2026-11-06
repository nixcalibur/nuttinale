import React, { useState, useEffect } from 'react';
import {
  ChevronRight,
  X,
  TrendingUp,
  FileText,
  Users,
  ShieldAlert,
} from 'lucide-react';
import type {
  RoleMetaResponse,
  ChampionDetailResponse,
  RoleMetaColumn,
  RoleMetaItem,
} from '../types';
import { fetchChampionDetail } from '../api/client';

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
  onOpenDraftWithChamp?: (champ: string) => void;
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

  const ROLE_KEY_MAP: Record<string, string> = {
    top: 'top',
    jungle: 'jng',
    jng: 'jng',
    jg: 'jng',
    mid: 'mid',
    bot: 'bot',
    adc: 'bot',
    support: 'sup',
    sup: 'sup',
  };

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
    const target = ROLE_KEY_MAP[roleKey.toLowerCase()] || roleKey.toLowerCase();
    return metaData?.roles.find((r) => {
      const k = ROLE_KEY_MAP[r.role_key.toLowerCase()] || r.role_key.toLowerCase();
      return k === target;
    });
  };

  return (
    <section id="role-meta" style={{ marginBottom: '40px' }}>
      <div className="section-header">
        <h2 className="section-title">ROLE META DIRECTORY</h2>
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
                column={col}
                fallbackTitle={role.title}
                selectedChamp={selectedChamp}
                onSelectChamp={(c) => setSelectedChamp(c)}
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
                column={col}
                fallbackTitle={role.title}
                selectedChamp={selectedChamp}
                onSelectChamp={(c) => setSelectedChamp(c)}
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
                  src={detail.icon_url}
                  alt={detail.champion}
                  className="drawer-avatar"
                  onError={(e) => {
                    (e.currentTarget as HTMLImageElement).style.display = 'none';
                  }}
                />
              ) : (
                <div className="drawer-avatar" style={{ background: 'var(--color-paper-3)' }} />
              )}
              <div>
                <div style={{ display: 'flex', alignItems: 'center' }}>
                  <h3 className="drawer-title">{selectedChamp}</h3>
                  {detail && (
                    <span className="drawer-role-badge">
                      {detail.primary_role}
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
                        (detail.kpi.winrate ?? 0.5) >= 0.5
                          ? 'var(--color-success)'
                          : 'var(--color-error)',
                    }}
                  >
                    {((detail.kpi.winrate ?? 0) * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-lbl">GAMES PLAYED</div>
                  <div className="kpi-val">{detail.kpi.total_games ?? 0}</div>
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
                {/* Tactical Drivers */}
                <div className="drawer-card">
                  <div className="drawer-card-title" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <TrendingUp size={16} />
                    <span>TACTICAL DRIVERS & ROLE IDENTITY</span>
                  </div>
                  {detail.tactical_drivers.length === 0 ? (
                    <p style={{ fontSize: '0.82rem', color: 'var(--color-muted)' }}>
                      Standard meta pick with stable empirical metrics.
                    </p>
                  ) : (
                    <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '0.84rem', lineHeight: '1.6', color: 'var(--color-ink-2)' }}>
                      {detail.tactical_drivers.map((drv, idx) => (
                        <li key={idx}>{drv}</li>
                      ))}
                    </ul>
                  )}

                  {detail.synergy_profile.length > 0 && (
                    <div style={{ marginTop: '16px' }}>
                      <div className="drawer-card-title" style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.82rem' }}>
                        <Users size={15} />
                        <span>SYNERGY PROFILES</span>
                      </div>
                      <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '0.82rem', lineHeight: '1.6', color: 'var(--color-ink-2)' }}>
                        {detail.synergy_profile.map((syn, idx) => (
                          <li key={idx}>{syn}</li>
                        ))}
                      </ul>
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
                      {detail.counters.map((cnt, idx) => (
                        <div
                          key={idx}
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
                              src={cnt.opponent_icon}
                              alt={cnt.opponent}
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
  selectedChamp: string | null;
  onSelectChamp: (name: string) => void;
}

const RoleCard: React.FC<RoleCardProps> = ({
  column,
  fallbackTitle,
  selectedChamp,
  onSelectChamp,
}) => {
  const title = fallbackTitle || column?.label;
  const champions: RoleMetaItem[] = column?.champions.slice(0, 5) ?? [];

  return (
    <div className="role-card">
      <div className="role-header">
        <span className="role-title">{title}</span>
        <span className="role-legend">PRESENCE · WINRATE</span>
      </div>

      <div className="role-list">
        {champions.length === 0 ? (
          <div style={{ padding: '16px', textAlign: 'center', color: 'var(--color-muted)', fontSize: '0.8rem' }}>
            No priority data
          </div>
        ) : (
          champions.map((c) => {
            const isSelected = selectedChamp === c.champion;
            const wrPercent = (c.winrate * 100).toFixed(1);
            const presPercent = (c.presence * 100).toFixed(1);
            const isPositiveWr = c.winrate >= 0.5;

            return (
              <div
                key={c.champion}
                className={`role-champ-row ${isSelected ? 'active' : ''}`}
                onClick={() => onSelectChamp(c.champion)}
                title={`Click to inspect ${c.champion}`}
              >
                <div className="champ-identity">
                  <span className="champ-rank">#{c.rank}</span>
                  <img
                    src={c.icon_url}
                    alt={c.champion}
                    className="champ-icon"
                    onError={(e) => {
                      (e.currentTarget as HTMLImageElement).style.display = 'none';
                    }}
                  />
                  <span className="champ-name">{c.champion}</span>
                </div>

                <div className="champ-stats">
                  <span className="stat-pill presence" title="Presence in match">
                    {presPercent}%
                  </span>
                  <span
                    className={`stat-pill winrate ${!isPositiveWr ? 'neg' : ''}`}
                    title="Win rate"
                  >
                    {wrPercent}%
                  </span>
                  <ChevronRight size={14} style={{ color: 'var(--color-muted)', alignSelf: 'center' }} />
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
