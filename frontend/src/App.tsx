import React, { useState, useEffect, useCallback } from 'react';
import type { FilterOptionsResponse, RoleMetaResponse } from './types';
import { fetchFilters, fetchMeta } from './api/client';
import { TopNav } from './components/TopNav';
import { MetaSection } from './components/MetaSection';
import { DraftArena } from './components/DraftArena';
import { ScoutingConsole } from './components/ScoutingConsole';
import { LeaderboardView } from './components/LeaderboardView';
import { Footer } from './components/Footer';

export const App: React.FC = () => {
  const [filters, setFilters] = useState<FilterOptionsResponse | null>(null);
  const [season, setSeason] = useState<number>(16);
  const [league, setLeague] = useState<string>('All Major');
  const [patch, setPatch] = useState<string>('All Patches');
  const [activeSection, setActiveSection] = useState<string>('meta');
  const [metaData, setMetaData] = useState<RoleMetaResponse | null>(null);
  const [isBackendConnected, setIsBackendConnected] = useState<boolean>(false);

  // Load initial global filter metadata
  useEffect(() => {
    let isMounted = true;
    fetchFilters()
      .then((data) => {
        if (!isMounted) return;
        setFilters(data);
        setIsBackendConnected(true);
        if (data.seasons.length > 0 && !data.seasons.some((s) => s.id === season)) {
          setSeason(data.seasons[0].id);
        }
      })
      .catch((err) => {
        console.error('Failed to load API filter options:', err);
        setIsBackendConnected(false);
      });

    return () => {
      isMounted = false;
    };
  }, []);

  // Fetch role meta whenever season, league, or patch changes
  const loadMeta = useCallback(async () => {
    try {
      const data = await fetchMeta(season, league, patch);
      setMetaData(data);
      setIsBackendConnected(true);
    } catch (err) {
      console.error('Failed to load role meta:', err);
    }
  }, [season, league, patch]);

  useEffect(() => {
    loadMeta();
  }, [loadMeta]);

  // Dynamic patch list for selected season
  const currentPatches = (filters?.patches[season.toString()] || ['All Patches']);

  // Handle season change and validate patch selection
  const handleSeasonChange = (newSeason: number) => {
    setSeason(newSeason);
    const availablePatches = filters?.patches[newSeason.toString()] || ['All Patches'];
    if (!availablePatches.includes(patch)) {
      setPatch('All Patches');
    }
  };

  const handleNavigate = (sectionId: string) => {
    setActiveSection(sectionId);
    const targetMap: Record<string, string> = {
      meta: 'role-meta',
      draft: 'live-draft',
      scout: 'scouting',
      leaderboard: 'leaderboard',
    };
    const target = document.getElementById(targetMap[sectionId] || sectionId);
    if (target) {
      target.scrollIntoView({ behavior: 'smooth' });
    }
  };

  return (
    <div className="app-container">
      <TopNav
        activeSection={activeSection}
        onNavigate={handleNavigate}
        seasonLabel={`SEASON ${season}`}
        isBackendConnected={isBackendConnected}
      />

      <main>
        {/* Role Meta Directory (3-2 Bento Grid + Why-Meta Drawer) */}
        <MetaSection
          metaData={metaData}
          season={season}
          league={league}
          patch={patch}
          seasons={filters?.seasons || [{ id: 16, label: 'Season 16 (2026)' }]}
          leagues={filters?.leagues || ['All Major', 'LCK', 'LPL', 'LEC', 'LCS']}
          patches={currentPatches}
          onSeasonChange={handleSeasonChange}
          onLeagueChange={setLeague}
          onPatchChange={setPatch}
        />

        {/* Live Draft Assistant (20-Step Snake Track + Win Probability + Tactical Web) */}
        <DraftArena
          season={season}
          league={league}
          patch={patch}
          champions={filters?.champions || []}
        />

        {/* Scouting Console (10-Axis Radar Meters, Counters, Synergies, Patch Sparkline) */}
        <ScoutingConsole
          season={season}
          champions={filters?.champions || []}
        />

        {/* Competitive Meta Leaderboard (High Density Pro Tabular View) */}
        <LeaderboardView
          season={season}
          patch={patch}
        />
      </main>

      <Footer
        seasonLabel={`Season ${season}`}
        patchLabel={patch}
      />
    </div>
  );
};

export default App;
