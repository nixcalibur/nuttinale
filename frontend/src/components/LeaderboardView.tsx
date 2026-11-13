import React, { useState, useEffect, useMemo } from 'react';
import { Search } from 'lucide-react';
import type { LeaderboardResponse } from '../types';
import { fetchLeaderboard } from '../api/client';
import { RoleIcon, RoleIconGroup } from './RoleIcon';

interface LeaderboardViewProps {
  season: number;
  patch: string;
}

type SortField =
  | 'presence'
  | 'winrate'
  | 'games_played'
  | 'kda'
  | 'avg_gd15'
  | 'avg_dpm';

export const LeaderboardView: React.FC<LeaderboardViewProps> = ({
  season,
  patch,
}) => {
  const [roleFilter, setRoleFilter] = useState('All');
  const [data, setData] = useState<LeaderboardResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState('');
  const [sortField, setSortField] = useState<SortField>('presence');
  const [sortAsc, setSortAsc] = useState(false);

  useEffect(() => {
    let isMounted = true;
    setLoading(true);

    fetchLeaderboard(season, patch, roleFilter)
      .then((res) => {
        if (isMounted) setData(res);
      })
      .catch((err) => {
        console.error('Failed to load leaderboard:', err);
      })
      .finally(() => {
        if (isMounted) setLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, [season, patch, roleFilter]);

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortAsc(!sortAsc);
    } else {
      setSortField(field);
      setSortAsc(false);
    }
  };
  const toggleSort = handleSort;

  const sortedRows = useMemo(() => {
    if (!data) return [];
    const q = search.toLowerCase().trim();
    let rows = data.rows.filter((r) =>
      q ? r.champion.toLowerCase().includes(q) : true
    );

    rows.sort((a, b) => {
      const diff = Number(a[sortField]) - Number(b[sortField]);
      if (diff !== 0) return sortAsc ? diff : -diff;
      return a.champion.localeCompare(b.champion);
    });

    return rows;
  }, [data, search, sortField, sortAsc]);

  const roleOptions = ['All', 'TOP', 'JUNGLE', 'MID', 'ADC', 'SUPPORT'];

  return (
    <section id="leaderboard" style={{ marginBottom: '40px' }}>
      <div className="section-header">
        <h2 className="section-title">COMPETITIVE META LEADERBOARD</h2>
        <p className="section-desc">
          Season {season} pro match statistics aggregated across tournaments and regional leagues.
        </p>
      </div>

      {/* Toolbar */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '12px',
          marginBottom: '16px',
        }}
      >
        <div className="role-tabs" style={{ minWidth: 0, flexWrap: 'wrap' }}>
          {roleOptions.map((r) => (
            <button
              key={r}
              type="button"
              className={`role-tab-btn ${roleFilter === r ? 'active' : ''}`}
              onClick={() => setRoleFilter(r)}
            >
              {r !== 'All' && <RoleIcon role={r} size={14} ariaHidden={true} />}
              <span>{r.toUpperCase()}</span>
            </button>
          ))}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
          <Search size={16} style={{ color: 'var(--color-muted)', flexShrink: 0 }} />
          <input
            type="text"
            placeholder="Search champion..."
            className="grid-search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            style={{ minWidth: 0 }}
          />
        </div>
      </div>

      {/* High-Density Tabular View */}
      <div
        style={{
          background: 'var(--color-paper-2)',
          border: '1px solid var(--color-rule)',
          borderRadius: 'var(--radius-card)',
          overflow: 'hidden',
        }}
      >
        <div className="leaderboard-table-wrap" style={{ overflowX: 'auto', maxHeight: '640px' }}>
          <table
            style={{
              width: '100%',
              minWidth: '720px',
              borderCollapse: 'collapse',
              fontSize: '0.82rem',
              textAlign: 'left',
            }}
          >
            <thead>
              <tr
                style={{
                  background: 'var(--color-paper-3)',
                  borderBottom: '1px solid var(--color-rule)',
                  color: 'var(--color-muted)',
                  fontSize: '0.74rem',
                  letterSpacing: '0.04em',
                  position: 'sticky',
                  top: 0,
                  zIndex: 2,
                }}
              >
                <th style={{ padding: '10px 14px' }}>RANK</th>
                <th style={{ padding: '10px 14px' }}>CHAMPION</th>
                <th style={{ padding: '10px 14px' }}>ROLE</th>
                <th
                  style={{ padding: '10px 14px', cursor: 'pointer', textAlign: 'right' }}
                  tabIndex={0}
                  aria-sort={sortField === 'games_played' ? (sortAsc ? 'ascending' : 'descending') : 'none'}
                  onClick={() => toggleSort('games_played')}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      toggleSort('games_played');
                    }
                  }}
                >
                  GAMES {sortField === 'games_played' && (sortAsc ? '▲' : '▼')}
                </th>
                <th
                  style={{ padding: '10px 14px', cursor: 'pointer', textAlign: 'right' }}
                  tabIndex={0}
                  aria-sort={sortField === 'winrate' ? (sortAsc ? 'ascending' : 'descending') : 'none'}
                  onClick={() => toggleSort('winrate')}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      toggleSort('winrate');
                    }
                  }}
                >
                  WIN RATE {sortField === 'winrate' && (sortAsc ? '▲' : '▼')}
                </th>
                <th
                  style={{ padding: '10px 14px', cursor: 'pointer', textAlign: 'right' }}
                  tabIndex={0}
                  aria-sort={sortField === 'presence' ? (sortAsc ? 'ascending' : 'descending') : 'none'}
                  onClick={() => toggleSort('presence')}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      toggleSort('presence');
                    }
                  }}
                >
                  PRESENCE {sortField === 'presence' && (sortAsc ? '▲' : '▼')}
                </th>
                <th
                  style={{ padding: '10px 14px', cursor: 'pointer', textAlign: 'right' }}
                  tabIndex={0}
                  aria-sort={sortField === 'kda' ? (sortAsc ? 'ascending' : 'descending') : 'none'}
                  onClick={() => toggleSort('kda')}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      toggleSort('kda');
                    }
                  }}
                >
                  KDA {sortField === 'kda' && (sortAsc ? '▲' : '▼')}
                </th>
                <th
                  style={{ padding: '10px 14px', cursor: 'pointer', textAlign: 'right' }}
                  tabIndex={0}
                  aria-sort={sortField === 'avg_gd15' ? (sortAsc ? 'ascending' : 'descending') : 'none'}
                  onClick={() => toggleSort('avg_gd15')}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      toggleSort('avg_gd15');
                    }
                  }}
                >
                  GD@15 {sortField === 'avg_gd15' && (sortAsc ? '▲' : '▼')}
                </th>
                <th
                  style={{ padding: '10px 14px', cursor: 'pointer', textAlign: 'right' }}
                  tabIndex={0}
                  aria-sort={sortField === 'avg_dpm' ? (sortAsc ? 'ascending' : 'descending') : 'none'}
                  onClick={() => toggleSort('avg_dpm')}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      toggleSort('avg_dpm');
                    }
                  }}
                >
                  DPM {sortField === 'avg_dpm' && (sortAsc ? '▲' : '▼')}
                </th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td
                    colSpan={9}
                    style={{ padding: '40px', textAlign: 'center', color: 'var(--color-muted)' }}
                  >
                    Streaming telemetry records...
                  </td>
                </tr>
              ) : sortedRows.length === 0 ? (
                <tr>
                  <td
                    colSpan={9}
                    style={{ padding: '40px', textAlign: 'center', color: 'var(--color-muted)' }}
                  >
                    No matching records found.
                  </td>
                </tr>
              ) : (
                sortedRows.map((row, idx) => {
                  const isPositiveWr = row.winrate >= 0.5;

                  return (
                    <tr
                      key={`${row.champion}-${row.role}`}
                      className="leaderboard-row"
                    >
                      <td style={{ padding: '8px 14px', fontWeight: 800, color: 'var(--color-muted)' }}>
                        #{idx + 1}
                      </td>
                      <td style={{ padding: '8px 14px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <img
                            key={row.icon_url}
                            src={row.icon_url}
                            alt={row.champion}
                            loading="lazy"
                            referrerPolicy="no-referrer"
                            style={{ width: '28px', height: '28px', borderRadius: '4px', objectFit: 'cover' }}
                            onError={(e) => {
                              (e.currentTarget as HTMLImageElement).style.display = 'none';
                            }}
                          />
                          <span style={{ fontWeight: 700, color: 'var(--color-ink-2)' }}>
                            {row.champion}
                          </span>
                        </div>
                      </td>
                      <td style={{ padding: '8px 14px' }}>
                        <RoleIconGroup rolesStr={row.role} size={15} />
                      </td>
                      <td style={{ padding: '8px 14px', textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                        {row.games_played}
                      </td>
                      <td style={{ padding: '8px 14px', textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                        <span
                          className={`stat-pill winrate ${!isPositiveWr ? 'neg' : ''}`}
                        >
                          {(row.winrate * 100).toFixed(1)}%
                        </span>
                      </td>
                      <td style={{ padding: '8px 14px', textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                        <span className="stat-pill presence">
                          {(row.presence * 100).toFixed(1)}%
                        </span>
                      </td>
                      <td style={{ padding: '8px 14px', textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                        {row.kda.toFixed(2)}
                      </td>
                      <td
                        style={{
                          padding: '8px 14px',
                          textAlign: 'right',
                          fontVariantNumeric: 'tabular-nums',
                          color: row.avg_gd15 >= 0 ? 'var(--color-success)' : 'var(--color-error)',
                        }}
                      >
                        {row.avg_gd15 > 0 ? '+' : ''}
                        {Math.round(row.avg_gd15)}
                      </td>
                      <td style={{ padding: '8px 14px', textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                        {Math.round(row.avg_dpm)}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
};
