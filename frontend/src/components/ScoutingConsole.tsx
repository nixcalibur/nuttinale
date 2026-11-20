import React, { useState, useEffect, useMemo } from 'react';
import {
  Search,
  Users,
  Crosshair,
  ShieldAlert,
  BarChart3,
} from 'lucide-react';
import type {
  ChampionRosterItem,
  TeamScoutResponse,
} from '../types';
import { fetchScoutTeams, fetchTeamScout } from '../api/client';
import { RoleIcon, toShortRoleKey } from './RoleIcon';

const SCOUT_LEAGUES = ['ALL', 'LCK', 'LPL', 'LEC', 'LCS', 'WLDs', 'MSI', 'FST', 'EWC'];

interface ScoutingConsoleProps {
  season: number;
  champions?: ChampionRosterItem[];
}

export const ScoutingConsole: React.FC<ScoutingConsoleProps> = ({
  season,
}) => {
  const [league, setLeague] = useState<string>('ALL');
  const [teams, setTeams] = useState<string[]>([]);
  const [selectedTeam, setSelectedTeam] = useState<string>('');
  const [teamSearch, setTeamSearch] = useState<string>('');
  const [teamData, setTeamData] = useState<TeamScoutResponse | null>(null);
  const [loadingTeams, setLoadingTeams] = useState<boolean>(false);
  const [loadingDetail, setLoadingDetail] = useState<boolean>(false);

  // Load team list whenever season or league changes
  useEffect(() => {
    let isMounted = true;
    setLoadingTeams(true);

    fetchScoutTeams(season, league)
      .then((res) => {
        if (!isMounted) return;
        setTeams(res.teams);
        setSelectedTeam((prev) => {
          if (prev && res.teams.includes(prev)) return prev;
          if (res.teams.includes('T1')) return 'T1';
          return res.teams[0] || '';
        });
      })
      .catch((err) => {
        console.error('Failed to load scout teams:', err);
        if (isMounted) setTeams([]);
      })
      .finally(() => {
        if (isMounted) setLoadingTeams(false);
      });

    return () => {
      isMounted = false;
    };
  }, [season, league]);

  // Load selected team scouting report
  useEffect(() => {
    if (!selectedTeam) {
      setTeamData(null);
      return;
    }
    let isMounted = true;
    setLoadingDetail(true);

    fetchTeamScout(selectedTeam, season, league)
      .then((data) => {
        if (isMounted) setTeamData(data);
      })
      .catch((err) => {
        console.error('Failed to load team scout data:', err);
      })
      .finally(() => {
        if (isMounted) setLoadingDetail(false);
      });

    return () => {
      isMounted = false;
    };
  }, [selectedTeam, season, league]);

  const visibleTeams = useMemo(() => {
    const q = teamSearch.trim().toLowerCase();
    const list = q ? teams.filter((t) => t.toLowerCase().includes(q)) : teams;
    return list.slice(0, 14);
  }, [teams, teamSearch]);

  return (
    <section id="section-scout" className="section-container">
      <div className="section-header">
        <div>
          <span className="section-eyebrow">TEAM &amp; PLAYER SCOUTING</span>
          <h2 className="section-title">Pro Team Intelligence</h2>
          <p className="section-subtitle">
            Opponent target bans, draft priorities, side splits, and active player champion pools for Season {season}
          </p>
        </div>
      </div>

      {/* Filter & Team Selector Card */}
      <div
        style={{
          background: 'var(--color-paper-2)',
          border: '1px solid var(--color-rule)',
          borderRadius: 'var(--radius-card)',
          padding: '16px 20px',
          marginBottom: '20px',
          display: 'flex',
          flexDirection: 'column',
          gap: '12px',
        }}
      >
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '12px',
          }}
        >
          {/* League Pills */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
            {SCOUT_LEAGUES.map((lg) => {
              const active = league === lg;
              return (
                <button
                  key={lg}
                  type="button"
                  onClick={() => setLeague(lg)}
                  style={{
                    padding: '5px 11px',
                    borderRadius: '4px',
                    fontSize: '0.74rem',
                    fontWeight: 700,
                    letterSpacing: '0.03em',
                    border: active ? '1px solid var(--color-accent)' : '1px solid var(--color-rule)',
                    background: active ? 'var(--color-accent-dim)' : 'var(--color-paper)',
                    color: active ? 'var(--color-accent)' : 'var(--color-muted)',
                    cursor: 'pointer',
                  }}
                >
                  {lg}
                </button>
              );
            })}
          </div>

          {/* Team Search Input */}
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              background: 'var(--color-paper)',
              border: '1px solid var(--color-rule)',
              borderRadius: '6px',
              padding: '6px 10px',
              minWidth: '220px',
            }}
          >
            <Search size={14} style={{ color: 'var(--color-muted)' }} />
            <input
              type="text"
              placeholder="Filter team (e.g. T1, Gen.G, G2)..."
              value={teamSearch}
              onChange={(e) => setTeamSearch(e.target.value)}
              style={{
                background: 'transparent',
                border: 'none',
                outline: 'none',
                color: 'var(--color-ink-1)',
                fontSize: '0.82rem',
                width: '100%',
              }}
            />
          </div>
        </div>

        {/* Team Quick-Select Pills */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center' }}>
          {loadingTeams && teams.length === 0 ? (
            <span style={{ fontSize: '0.78rem', color: 'var(--color-muted)' }}>Loading teams...</span>
          ) : visibleTeams.length === 0 ? (
            <span style={{ fontSize: '0.78rem', color: 'var(--color-muted)' }}>
              No teams found for {league} in Season {season}.
            </span>
          ) : (
            visibleTeams.map((t) => {
              const active = t === selectedTeam;
              return (
                <button
                  key={t}
                  type="button"
                  onClick={() => setSelectedTeam(t)}
                  style={{
                    padding: '5px 10px',
                    borderRadius: '4px',
                    fontSize: '0.78rem',
                    fontWeight: active ? 700 : 600,
                    border: active ? '1px solid var(--color-accent)' : '1px solid var(--color-rule)',
                    background: active ? 'var(--color-accent)' : 'var(--color-paper-3)',
                    color: active ? '#111827' : 'var(--color-ink-2)',
                    cursor: 'pointer',
                  }}
                >
                  {t}
                </button>
              );
            })
          )}
        </div>
      </div>

      {loadingDetail ? (
        <div
          style={{
            background: 'var(--color-paper-2)',
            border: '1px solid var(--color-rule)',
            borderRadius: 'var(--radius-card)',
            padding: '40px',
            textAlign: 'center',
            color: 'var(--color-muted)',
          }}
        >
          Aggregating team draft tendencies and player champion pools...
        </div>
      ) : teamData && teamData.total_games > 0 ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Team Summary & Side Splits */}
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
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                flexWrap: 'wrap',
                gap: '12px',
                paddingBottom: '16px',
                borderBottom: '1px solid var(--color-rule)',
              }}
            >
              <div>
                <h3 style={{ fontSize: '1.35rem', fontWeight: 800, margin: 0 }}>{teamData.team}</h3>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '6px' }}>
                  {teamData.leagues_played.map((lg) => (
                    <span
                      key={lg}
                      style={{
                        fontSize: '0.7rem',
                        fontWeight: 700,
                        padding: '2px 7px',
                        borderRadius: '3px',
                        background: 'var(--color-paper-3)',
                        border: '1px solid var(--color-rule)',
                        color: 'var(--color-accent)',
                      }}
                    >
                      {lg}
                    </span>
                  ))}
                </div>
              </div>

              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  fontSize: '0.78rem',
                  color: 'var(--color-muted)',
                }}
              >
                <BarChart3 size={15} style={{ color: 'var(--color-accent)' }} />
                <span>
                  Scope: Season {teamData.season} · {teamData.league}
                </span>
              </div>
            </div>

            <div className="kpi-strip" style={{ marginTop: '16px', marginBottom: 0 }}>
              <div className="kpi-card">
                <div className="kpi-lbl">OVERALL WIN RATE</div>
                <div
                  className="kpi-val"
                  style={{
                    color: teamData.winrate >= 0.5 ? 'var(--color-success)' : 'var(--color-error)',
                  }}
                >
                  {(teamData.winrate * 100).toFixed(1)}%
                </div>
                <div style={{ fontSize: '0.72rem', color: 'var(--color-muted)', marginTop: '4px', fontVariantNumeric: 'tabular-nums' }}>
                  {teamData.wins}W - {teamData.losses}L
                </div>
              </div>

              <div className="kpi-card">
                <div className="kpi-lbl">TOTAL GAMES</div>
                <div className="kpi-val">{teamData.total_games}</div>
                <div style={{ fontSize: '0.72rem', color: 'var(--color-muted)', marginTop: '4px' }}>
                  RECORDED
                </div>
              </div>

              <div className="kpi-card">
                <div className="kpi-lbl">BLUE SIDE WR</div>
                <div className="kpi-val" style={{ color: 'var(--color-blue-team)' }}>
                  {teamData.blue_games > 0 ? `${(teamData.blue_winrate * 100).toFixed(1)}%` : '--'}
                </div>
                <div style={{ fontSize: '0.72rem', color: 'var(--color-muted)', marginTop: '4px', fontVariantNumeric: 'tabular-nums' }}>
                  {teamData.blue_wins}W / {teamData.blue_games}G
                </div>
              </div>

              <div className="kpi-card">
                <div className="kpi-lbl">RED SIDE WR</div>
                <div className="kpi-val" style={{ color: 'var(--color-red-team)' }}>
                  {teamData.red_games > 0 ? `${(teamData.red_winrate * 100).toFixed(1)}%` : '--'}
                </div>
                <div style={{ fontSize: '0.72rem', color: 'var(--color-muted)', marginTop: '4px', fontVariantNumeric: 'tabular-nums' }}>
                  {teamData.red_wins}W / {teamData.red_games}G
                </div>
              </div>
            </div>
          </div>

          {/* Dual Columns: Opponent Target Bans & Team Priority Picks */}
          <div className="scout-dual-cols">
            {/* Bans Against Team */}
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
                <ShieldAlert size={15} />
                <span>OPPONENT TARGET BANS AGAINST {teamData.team.toUpperCase()}</span>
              </div>

              {teamData.bans_against_team.length === 0 ? (
                <p style={{ fontSize: '0.8rem', color: 'var(--color-muted)' }}>
                  No draft ban records found for this filter.
                </p>
              ) : (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: '8px' }}>
                  {teamData.bans_against_team.map((item) => (
                    <div
                      key={item.champion}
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
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <img
                          src={item.icon_url}
                          alt={item.champion}
                          loading="lazy"
                          referrerPolicy="no-referrer"
                          style={{ width: '28px', height: '28px', borderRadius: '4px' }}
                        />
                        <div>
                          <div style={{ fontSize: '0.82rem', fontWeight: 700 }}>{item.champion}</div>
                          <div style={{ fontSize: '0.7rem', color: 'var(--color-muted)' }}>
                            {item.count} bans
                          </div>
                        </div>
                      </div>
                      <span
                        style={{
                          fontSize: '0.78rem',
                          fontWeight: 800,
                          color: 'var(--color-error)',
                          fontVariantNumeric: 'tabular-nums',
                        }}
                      >
                        {(item.rate * 100).toFixed(1)}%
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Priority Picks */}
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
                  color: 'var(--color-accent)',
                  letterSpacing: '0.04em',
                  marginBottom: '12px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                }}
              >
                <Crosshair size={15} />
                <span>TEAM PRIORITY PICKS</span>
              </div>

              {teamData.priority_picks.length === 0 ? (
                <p style={{ fontSize: '0.8rem', color: 'var(--color-muted)' }}>
                  No draft pick records found for this filter.
                </p>
              ) : (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: '8px' }}>
                  {teamData.priority_picks.map((item) => (
                    <div
                      key={item.champion}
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
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <img
                          src={item.icon_url}
                          alt={item.champion}
                          loading="lazy"
                          referrerPolicy="no-referrer"
                          style={{ width: '28px', height: '28px', borderRadius: '4px' }}
                        />
                        <div>
                          <div style={{ fontSize: '0.82rem', fontWeight: 700 }}>{item.champion}</div>
                          <div style={{ fontSize: '0.7rem', color: 'var(--color-muted)' }}>
                            {item.count} picks
                          </div>
                        </div>
                      </div>
                      <span
                        style={{
                          fontSize: '0.78rem',
                          fontWeight: 800,
                          color: 'var(--color-accent)',
                          fontVariantNumeric: 'tabular-nums',
                        }}
                      >
                        {(item.rate * 100).toFixed(1)}%
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Active Roster & Player Champion Pools */}
          <div
            style={{
              background: 'var(--color-paper-2)',
              border: '1px solid var(--color-rule)',
              borderRadius: 'var(--radius-card)',
              padding: '18px 20px',
            }}
          >
            <div
              style={{
                fontSize: '0.82rem',
                fontWeight: 700,
                color: 'var(--color-ink-1)',
                letterSpacing: '0.04em',
                marginBottom: '14px',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}
            >
              <Users size={16} style={{ color: 'var(--color-accent)' }} />
              <span>ACTIVE ROSTER &amp; SIGNATURE CHAMPION POOLS</span>
            </div>

            {teamData.players.length === 0 ? (
              <p style={{ fontSize: '0.82rem', color: 'var(--color-muted)' }}>
                No player-level game telemetry available for this selection.
              </p>
            ) : (
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
                  gap: '12px',
                }}
              >
                {teamData.players.map((p) => (
                  <div
                    key={`${p.playername}-${p.position}`}
                    style={{
                      background: 'var(--color-paper)',
                      border: '1px solid var(--color-rule)',
                      borderRadius: '8px',
                      padding: '12px 14px',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '10px',
                    }}
                  >
                    <div
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        gap: '8px',
                        paddingBottom: '8px',
                        borderBottom: '1px solid var(--color-rule)',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span
                          style={{
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '4px',
                            padding: '2px 7px',
                            borderRadius: '4px',
                            background: 'var(--color-paper-3)',
                            border: '1px solid var(--color-rule)',
                            fontSize: '0.7rem',
                            fontWeight: 700,
                            color: 'var(--color-accent)',
                          }}
                        >
                          <RoleIcon role={toShortRoleKey(p.position) || p.position.toLowerCase()} size={12} />
                          <span>{p.position}</span>
                        </span>
                        <span style={{ fontSize: '0.96rem', fontWeight: 800, color: 'var(--color-ink-1)' }}>
                          {p.playername}
                        </span>
                      </div>

                      <div style={{ textAlign: 'right', fontSize: '0.74rem', fontVariantNumeric: 'tabular-nums' }}>
                        <span
                          style={{
                            fontWeight: 700,
                            color: p.winrate >= 0.5 ? 'var(--color-success)' : 'var(--color-error)',
                          }}
                        >
                          {(p.winrate * 100).toFixed(1)}% WR
                        </span>
                        <span style={{ color: 'var(--color-muted)', marginLeft: '6px' }}>
                          {p.kda.toFixed(2)} KDA · {p.games}G
                        </span>
                      </div>
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                      {p.champion_pool.map((c) => (
                        <div
                          key={c.champion}
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between',
                            gap: '8px',
                            padding: '5px 8px',
                            background: 'var(--color-paper-2)',
                            borderRadius: '4px',
                            border: '1px solid var(--color-rule)',
                            fontSize: '0.76rem',
                            fontVariantNumeric: 'tabular-nums',
                          }}
                        >
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <img
                              src={c.icon_url}
                              alt={c.champion}
                              loading="lazy"
                              referrerPolicy="no-referrer"
                              style={{ width: '22px', height: '22px', borderRadius: '3px' }}
                            />
                            <span style={{ fontWeight: 700, color: 'var(--color-ink-2)' }}>{c.champion}</span>
                          </div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <span style={{ color: 'var(--color-muted)' }}>
                              {c.wins}W-{c.losses}L
                            </span>
                            <span
                              style={{
                                fontWeight: 700,
                                color: c.winrate >= 0.5 ? 'var(--color-success)' : 'var(--color-error)',
                              }}
                            >
                              {(c.winrate * 100).toFixed(0)}%
                            </span>
                            <span style={{ color: 'var(--color-accent)', fontWeight: 600 }}>
                              {c.kda.toFixed(1)} KDA
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : (
        <div
          style={{
            background: 'var(--color-paper-2)',
            border: '1px solid var(--color-rule)',
            borderRadius: 'var(--radius-card)',
            padding: '32px',
            textAlign: 'center',
            color: 'var(--color-muted)',
          }}
        >
          Select a team above to view their draft tendencies and player champion pools.
        </div>
      )}
    </section>
  );
};
