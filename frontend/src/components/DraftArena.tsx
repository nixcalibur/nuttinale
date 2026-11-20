import React, { useState, useEffect, useMemo, useCallback, useRef } from 'react';
import {
  RotateCcw,
  Search,
  ArrowRightLeft,
  Trophy,
  Undo2,
  ChevronDown,
} from 'lucide-react';
import type {
  ChampionRosterItem,
  DraftEvaluateResponse,
  DraftSlotSelection,
  DraftPresetItem,
  DraftPresetSummary,
  DraftRecommendationItem,
} from '../types';
import { evaluateDraft, fetchDraftPresets, fetchDraftPresetDetail } from '../api/client';
import { MatchupBoard } from './MatchupBoard';
import { RoleIcon, toShortRoleKey } from './RoleIcon';

interface DraftArenaProps {
  season: number;
  league: string;
  patch: string;
  champions: ChampionRosterItem[];
}

interface DraftSnapshot {
  blueSlots: DraftSlotSelection;
  redSlots: DraftSlotSelection;
  firstSide: 'Blue' | 'Red';
  blueRoleOrder: string[];
  redRoleOrder: string[];
  blueCustomRoles: boolean;
  redCustomRoles: boolean;
  activePreset: DraftPresetItem | null;
  selectedPresetId: string;
  fearlessLocked: string[];
  fearlessLockGames: Record<string, number>;
  fearlessLockSides: Record<string, 'Blue' | 'Red'>;
  seriesGame: number;
}

const DRAFT_SEQUENCE: Array<{
  turn: number;
  action: 'ban' | 'pick';
  side: 'Blue' | 'Red';
  n: number;
  slotKey: string;
  label: string;
}> = [
  // Phase 1 Bans
  { turn: 1, action: 'ban', side: 'Blue', n: 1, slotKey: 'ban1', label: 'B1 Ban' },
  { turn: 2, action: 'ban', side: 'Red', n: 1, slotKey: 'ban1', label: 'R1 Ban' },
  { turn: 3, action: 'ban', side: 'Blue', n: 2, slotKey: 'ban2', label: 'B2 Ban' },
  { turn: 4, action: 'ban', side: 'Red', n: 2, slotKey: 'ban2', label: 'R2 Ban' },
  { turn: 5, action: 'ban', side: 'Blue', n: 3, slotKey: 'ban3', label: 'B3 Ban' },
  { turn: 6, action: 'ban', side: 'Red', n: 3, slotKey: 'ban3', label: 'R3 Ban' },
  // Phase 1 Picks
  { turn: 7, action: 'pick', side: 'Blue', n: 1, slotKey: 'pick1', label: 'B1 Pick' },
  { turn: 8, action: 'pick', side: 'Red', n: 1, slotKey: 'pick1', label: 'R1 Pick' },
  { turn: 9, action: 'pick', side: 'Red', n: 2, slotKey: 'pick2', label: 'R2 Pick' },
  { turn: 10, action: 'pick', side: 'Blue', n: 2, slotKey: 'pick2', label: 'B2 Pick' },
  { turn: 11, action: 'pick', side: 'Blue', n: 3, slotKey: 'pick3', label: 'B3 Pick' },
  { turn: 12, action: 'pick', side: 'Red', n: 3, slotKey: 'pick3', label: 'R3 Pick' },
  // Phase 2 Bans
  { turn: 13, action: 'ban', side: 'Red', n: 4, slotKey: 'ban4', label: 'R4 Ban' },
  { turn: 14, action: 'ban', side: 'Blue', n: 4, slotKey: 'ban4', label: 'B4 Ban' },
  { turn: 15, action: 'ban', side: 'Red', n: 5, slotKey: 'ban5', label: 'R5 Ban' },
  { turn: 16, action: 'ban', side: 'Blue', n: 5, slotKey: 'ban5', label: 'B5 Ban' },
  // Phase 2 Picks
  { turn: 17, action: 'pick', side: 'Red', n: 4, slotKey: 'pick4', label: 'R4 Pick' },
  { turn: 18, action: 'pick', side: 'Blue', n: 4, slotKey: 'pick4', label: 'B4 Pick' },
  { turn: 19, action: 'pick', side: 'Blue', n: 5, slotKey: 'pick5', label: 'B5 Pick' },
  { turn: 20, action: 'pick', side: 'Red', n: 5, slotKey: 'pick5', label: 'R5 Pick' },
];

const STANDARD_ROLES = ['TOP', 'JG', 'MID', 'ADC', 'SUP'];

/**
 * Deterministic optimal bipartite matching algorithm mirroring DraftEngine.assign_team_roles.
 * Assigns 5 champions to (TOP, JG, MID, ADC, SUP) by evaluating all 120 permutations.
 */
function assignOptimalRoles(
  champs: string[],
  champMap: Map<string, ChampionRosterItem>
): string[] {
  if (champs.length !== 5) return champs;

  const rolesOrder = ['top', 'jng', 'mid', 'bot', 'sup'];
  const permutations: string[][] = [];

  function permute(arr: string[], m: string[] = []) {
    if (arr.length === 0) {
      permutations.push(m);
    } else {
      for (let i = 0; i < arr.length; i++) {
        const curr = arr.slice();
        const next = curr.splice(i, 1);
        permute(curr.slice(), m.concat(next));
      }
    }
  }

  permute(champs);

  let bestPerm = champs;
  let bestScore = -1;
  let bestPosScore = -1;

  for (const perm of permutations) {
    let matchedCount = 0;
    let posScore = 0;

    for (let rIdx = 0; rIdx < 5; rIdx++) {
      const cName = perm[rIdx];
      const cItem = champMap.get(cName);
      const viableRoles = cItem?.roles || [];

      const targetRole = rolesOrder[rIdx];
      const matchIdx = viableRoles.findIndex(
        (r) => toShortRoleKey(r) === targetRole
      );

      if (matchIdx !== -1) {
        matchedCount += 1;
        posScore += Math.max(1, 10 - matchIdx);
      }
    }

    if (
      matchedCount > bestScore ||
      (matchedCount === bestScore && posScore > bestPosScore)
    ) {
      bestScore = matchedCount;
      bestPosScore = posScore;
      bestPerm = perm;
    }
  }

  return bestPerm;
}
const TOURNAMENT_CATEGORIES = [
  'ALL',
  'WORLDS',
  'MSI',
  'FIRST STAND',
  'EWC',
  'LCK',
  'LPL',
  'LEC',
  'LCS',
  'REGIONAL',
];

interface DraftTeamColumnProps {
  side: 'Blue' | 'Red';
  displayName: string;
  firstSide: 'Blue' | 'Red';
  slots: DraftSlotSelection;
  activeStep: (typeof DRAFT_SEQUENCE)[number] | null | undefined;
  has5Picks: boolean;
  champMap: Map<string, ChampionRosterItem>;
  selectedSwapSlot: { side: 'Blue' | 'Red'; index: number } | null;
  draggedSlot: { side: 'Blue' | 'Red'; index: number } | null;
  dragOverSlot: { side: 'Blue' | 'Red'; index: number } | null;
  dragChamp: string | null;
  setDraggedSlot: (slot: { side: 'Blue' | 'Red'; index: number } | null) => void;
  setDragOverSlot: (slot: { side: 'Blue' | 'Red'; index: number } | null) => void;
  setDragChamp: (champ: string | null) => void;
  onSelectSlotTarget: (target: { side: 'Blue' | 'Red'; action: 'ban' | 'pick'; n: number }) => void;
  onClearSlot: (side: 'Blue' | 'Red', action: 'ban' | 'pick', n: number) => void;
  onSlotClickSwap: (side: 'Blue' | 'Red', index: number) => void;
  onAutoSortRoles: (side: 'Blue' | 'Red') => void;
  onSwapRoles: (side: 'Blue' | 'Red', i: number, j: number) => void;
  onPlaceChampion: (name: string, side: 'Blue' | 'Red', action: 'ban' | 'pick', n: number) => void;
}

const DraftTeamColumn: React.FC<DraftTeamColumnProps> = ({
  side,
  displayName,
  firstSide,
  slots,
  activeStep,
  has5Picks,
  champMap,
  selectedSwapSlot,
  draggedSlot,
  dragOverSlot,
  dragChamp,
  setDraggedSlot,
  setDragOverSlot,
  setDragChamp,
  onSelectSlotTarget,
  onClearSlot,
  onSlotClickSwap,
  onAutoSortRoles,
  onSwapRoles,
  onPlaceChampion,
}) => {
  const [hoverKey, setHoverKey] = useState<string | null>(null);
  const isBlue = side === 'Blue';
  const sideLower = isBlue ? 'blue' : 'red';
  const prefix = isBlue ? 'b' : 'r';
  const badgePrefix = isBlue ? 'B' : 'R';
  const teamColor = isBlue ? 'var(--color-blue-team)' : 'var(--color-red-team)';
  const pickOrderLabel = isBlue
    ? (firstSide === 'Blue' ? 'FIRST PICK' : 'SECOND PICK')
    : (firstSide === 'Red' ? 'FIRST PICK' : 'COUNTER PICK');

  const renderBanSlot = (i: number) => {
    const champ = slots[`ban${i}`];
    const isSelected =
      activeStep?.side === side &&
      activeStep?.action === 'ban' &&
      activeStep?.n === i;
    const isDropHover = Boolean(dragChamp && hoverKey === `ban${i}`);
    const cObj = champ ? champMap.get(champ) : null;

    return (
      <div
        key={`${prefix}-ban-${i}`}
        onClick={() => onSelectSlotTarget({ side, action: 'ban', n: i })}
        draggable={Boolean(champ)}
        onDragStart={(e) => {
          if (!champ) return;
          e.dataTransfer.setData('application/x-lol-champ', champ);
          e.dataTransfer.effectAllowed = 'move';
          setDragChamp(champ);
        }}
        onDragEnd={() => {
          setDragChamp(null);
          setHoverKey(null);
        }}
        onDragOver={(e) => {
          if (dragChamp || e.dataTransfer.types.includes('application/x-lol-champ')) {
            e.preventDefault();
            setHoverKey(`ban${i}`);
          }
        }}
        onDragLeave={() => {
          setHoverKey((cur) => (cur === `ban${i}` ? null : cur));
        }}
        onDrop={(e) => {
          e.preventDefault();
          setHoverKey(null);
          const dropped = e.dataTransfer.getData('application/x-lol-champ') || dragChamp;
          if (dropped) {
            onPlaceChampion(dropped, side, 'ban', i);
          }
          setDragChamp(null);
        }}
        className={`lol-ban-slot ${sideLower} ${isSelected ? 'active' : ''} ${champ ? 'filled' : ''} ${isDropHover ? 'drop-hover' : ''}`}
        title={`${side} Ban ${i}: ${champ || 'Empty'}`}
      >
        {cObj ? (
          <>
            <img src={cObj.icon_url} alt={champ!} className="lol-ban-img" draggable={false} referrerPolicy="no-referrer" />
            <div className="lol-ban-strike" />
          </>
        ) : (
          <span className="lol-ban-badge-txt">{badgePrefix}{i}</span>
        )}
        {champ && (
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onClearSlot(side, 'ban', i);
            }}
            className="lol-slot-clear-btn"
          >
            ×
          </button>
        )}
      </div>
    );
  };

  return (
    <div className={`team-column ${sideLower}`}>
      <div className="team-header">
        <span style={{ color: teamColor }}>{displayName}</span>
        <span style={{ fontSize: '0.74rem', color: 'var(--color-muted)' }}>
          {pickOrderLabel}
        </span>
      </div>

      {/* Bans Strip (1–3 • 4–5 with divider) */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontSize: '0.72rem', fontWeight: 800, color: 'var(--color-muted)', letterSpacing: '0.04em' }}>
          BANS (1–3 • 4–5)
        </span>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr 8px 1fr 1fr', gap: '6px', alignItems: 'center' }}>
        {[1, 2, 3].map(renderBanSlot)}

        <div style={{ width: '2px', height: '24px', background: 'var(--color-rule)', margin: 'auto' }} />

        {[4, 5].map(renderBanSlot)}
      </div>

      {/* Picks / Completed Role Lineup */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '10px' }}>
        <span style={{ fontSize: '0.72rem', fontWeight: 800, color: 'var(--color-muted)', letterSpacing: '0.04em' }}>
          {has5Picks ? 'ROLE LINEUP (TOP • JG • MID • ADC • SUP)' : 'PICKS'}
        </span>
        {has5Picks && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <button
              type="button"
              className="subtab-btn"
              onClick={() => onAutoSortRoles(side)}
              style={{ fontSize: '0.65rem', padding: '2px 6px' }}
              title="Auto-sort picks to standard TOP / JG / MID / ADC / SUP roles"
            >
              AUTO ROLES
            </button>
            <span style={{ fontSize: '0.68rem', color: 'var(--color-muted)', fontStyle: 'italic' }}>
              DRAG TO SWAP
            </span>
          </div>
        )}
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        {[1, 2, 3, 4, 5].map((i) => {
          const champ = slots[`pick${i}`];
          const isSelectedTurn =
            activeStep?.side === side &&
            activeStep?.action === 'pick' &&
            activeStep?.n === i;
          const isSwapSelected = selectedSwapSlot?.side === side && selectedSwapSlot.index === i - 1;
          const isDragOver = dragOverSlot?.side === side && dragOverSlot.index === i - 1;
          const cObj = champ ? champMap.get(champ) : null;
          const roleName = STANDARD_ROLES[i - 1];

          return (
            <div
              key={`${prefix}-pick-${i}`}
              className={`slot-row ${isSelectedTurn ? 'active' : ''} ${champ ? 'draggable' : ''} ${isSwapSelected || isDragOver ? 'drag-over' : ''} ${dragChamp && hoverKey === `pick${i}` ? 'drop-hover' : ''}`}
              draggable={Boolean(champ)}
              onDragStart={(e) => {
                e.dataTransfer.setData('text/plain', `${side}:${i - 1}`);
                setDraggedSlot({ side, index: i - 1 });
              }}
              onDragOver={(e) => {
                e.preventDefault();
                if (dragChamp || e.dataTransfer.types.includes('application/x-lol-champ')) {
                  setHoverKey(`pick${i}`);
                } else {
                  setDragOverSlot({ side, index: i - 1 });
                }
              }}
              onDragLeave={() => {
                setHoverKey((cur) => (cur === `pick${i}` ? null : cur));
              }}
              onDrop={(e) => {
                e.preventDefault();
                setHoverKey(null);
                if (draggedSlot) {
                  if (draggedSlot.side === side) {
                    onSwapRoles(side, draggedSlot.index, i - 1);
                  }
                  setDraggedSlot(null);
                  setDragOverSlot(null);
                  return;
                }
                const dropped = e.dataTransfer.getData('application/x-lol-champ') || dragChamp;
                if (dropped) {
                  onPlaceChampion(dropped, side, 'pick', i);
                }
                setDragChamp(null);
              }}
              onClick={() => {
                if (has5Picks) {
                  onSlotClickSwap(side, i - 1);
                } else {
                  onSelectSlotTarget({ side, action: 'pick', n: i });
                }
              }}
              title={has5Picks ? 'Click to swap roles with another slot' : 'Click to select champion'}
            >
              <span className="slot-tag" style={{ color: teamColor }}>
                {has5Picks ? (
                  <>
                    <RoleIcon role={roleName} size={11} ariaHidden={true} />
                    <span>{roleName}</span>
                  </>
                ) : (
                  `P${i}`
                )}
              </span>
              {cObj ? (
                <img src={cObj.icon_url} alt={champ!} className="slot-avatar" draggable={false} referrerPolicy="no-referrer" />
              ) : (
                <div className="slot-avatar" style={{ background: 'var(--color-paper-2)', border: '1px dashed var(--color-rule)' }} />
              )}

              <div style={{ flex: 1, minWidth: 0 }}>
                <div className="slot-name" style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {champ || (isSelectedTurn ? 'LOCKING IN...' : 'WAITING...')}
                </div>
                <div style={{ fontSize: '0.68rem', color: 'var(--color-muted)' }}>
                  {side.toUpperCase()} {has5Picks ? roleName : `PICK ${i}`}
                </div>
              </div>

              {champ && (
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onClearSlot(side, 'pick', i);
                  }}
                  className="lol-slot-clear-btn"
                  title="Clear pick"
                >
                  ×
                </button>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const DraftArena: React.FC<DraftArenaProps> = ({
  season,
  league,
  patch,
  champions,
}) => {
  const [firstSide, setFirstSide] = useState<'Blue' | 'Red'>('Blue');
  const [blueSlots, setBlueSlots] = useState<DraftSlotSelection>({
    ban1: null,
    ban2: null,
    ban3: null,
    ban4: null,
    ban5: null,
    pick1: null,
    pick2: null,
    pick3: null,
    pick4: null,
    pick5: null,
  });
  const [redSlots, setRedSlots] = useState<DraftSlotSelection>({
    ban1: null,
    ban2: null,
    ban3: null,
    ban4: null,
    ban5: null,
    pick1: null,
    pick2: null,
    pick3: null,
    pick4: null,
    pick5: null,
  });

  const [blueRoleOrder, setBlueRoleOrder] = useState<string[]>([...STANDARD_ROLES]);
  const [redRoleOrder, setRedRoleOrder] = useState<string[]>([...STANDARD_ROLES]);
  const [blueCustomRoles, setBlueCustomRoles] = useState<boolean>(false);
  const [redCustomRoles, setRedCustomRoles] = useState<boolean>(false);
  const [draftHistory, setDraftHistory] = useState<DraftSnapshot[]>([]);

  // Fearless series mode state
  const [fearlessOn, setFearlessOn] = useState<boolean>(false);
  const [fearlessLocked, setFearlessLocked] = useState<string[]>([]);
  const [fearlessLockGames, setFearlessLockGames] = useState<Record<string, number>>({});
  const [fearlessLockSides, setFearlessLockSides] = useState<Record<string, 'Blue' | 'Red'>>({});
  const [seriesGame, setSeriesGame] = useState<number>(1);
  const [manualLockInput, setManualLockInput] = useState<string>('');

  const fearlessSet = useMemo(
    () => new Set(fearlessOn ? fearlessLocked : []),
    [fearlessOn, fearlessLocked]
  );

  const fearlessGroups = useMemo(() => {
    const grouped = new Map<number, string[]>();
    for (const champ of fearlessLocked) {
      const g = fearlessLockGames[champ] ?? 1;
      const arr = grouped.get(g);
      if (arr) {
        arr.push(champ);
      } else {
        grouped.set(g, [champ]);
      }
    }
    return Array.from(grouped.entries()).sort((a, b) => a[0] - b[0]);
  }, [fearlessLocked, fearlessLockGames]);

  // Pro presets state
  const [presets, setPresets] = useState<DraftPresetSummary[]>([]);
  const [totalPresetsCount, setTotalPresetsCount] = useState<number>(0);
  const [isLoadingMorePresets, setIsLoadingMorePresets] = useState<boolean>(false);
  const [isPresetMenuOpen, setIsPresetMenuOpen] = useState<boolean>(false);
  const [selectedPresetId, setSelectedPresetId] = useState<string>('');
  const [activePreset, setActivePreset] = useState<DraftPresetItem | null>(null);
  const [selectedTournamentCat, setSelectedTournamentCat] = useState<string>('ALL');
  const [presetSearchQuery, setPresetSearchQuery] = useState<string>('');
  const [debouncedPresetQuery, setDebouncedPresetQuery] = useState<string>('');
  const presetDropdownRef = useRef<HTMLDivElement | null>(null);
  const presetListReqIdRef = useRef(0);

  // Staged champion for the Stage & Lock-in bar
  const [stagedChamp, setStagedChamp] = useState<string | null>(null);

  // Click-to-swap state for completed role lineup
  const [selectedSwapSlot, setSelectedSwapSlot] = useState<{ side: 'Blue' | 'Red'; index: number } | null>(null);
  const [draggedSlot, setDraggedSlot] = useState<{ side: 'Blue' | 'Red'; index: number } | null>(null);
  const [dragOverSlot, setDragOverSlot] = useState<{ side: 'Blue' | 'Red'; index: number } | null>(null);
  const [dragChamp, setDragChamp] = useState<string | null>(null);
  const [fearlessDropHover, setFearlessDropHover] = useState<boolean>(false);

  // Target manual slot selection if user wants to overwrite
  const [activeSlotTarget, setActiveSlotTarget] = useState<{
    side: 'Blue' | 'Red';
    action: 'ban' | 'pick';
    n: number;
  } | null>(null);

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedRoleFilter, setSelectedRoleFilter] = useState('ALL');
  const [evalResult, setEvalResult] = useState<DraftEvaluateResponse | null>(null);
  const [isEvaluating, setIsEvaluating] = useState(false);

  // Synchronous guard against double-clicks/rapid-clicks
  const lockedSetRef = useRef<Set<string>>(new Set());
  const lastLockedTurnRef = useRef<string>('');
  const evalReqIdRef = useRef(0);
  const presetReqIdRef = useRef(0);

  const champMap = useMemo(() => {
    const m = new Map<string, ChampionRosterItem>();
    champions.forEach((c) => m.set(c.name, c));
    return m;
  }, [champions]);


  // Keep lockedSetRef in sync with slots and fearless locks
  useEffect(() => {
    const s = new Set<string>(fearlessSet);
    Object.values(blueSlots).forEach((c) => c && s.add(c));
    Object.values(redSlots).forEach((c) => c && s.add(c));
    lockedSetRef.current = s;
  }, [blueSlots, redSlots, fearlessSet]);

  // Debounce preset search input by 200ms
  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebouncedPresetQuery(presetSearchQuery);
    }, 200);
    return () => window.clearTimeout(timer);
  }, [presetSearchQuery]);

  // Load initial batch (100) of preset summaries from backend
  useEffect(() => {
    const reqId = ++presetListReqIdRef.current;
    setIsLoadingMorePresets(false);
    fetchDraftPresets(season, selectedTournamentCat, debouncedPresetQuery, 0, 100)
      .then((res) => {
        if (reqId === presetListReqIdRef.current) {
          setPresets(res.presets || []);
          setTotalPresetsCount(res.total_count ?? (res.presets ? res.presets.length : 0));
        }
      })
      .catch((err) => {
        console.error('Failed to load draft presets:', err);
      });
  }, [season, selectedTournamentCat, debouncedPresetQuery]);

  // Close preset dropdown on outside click or Escape
  useEffect(() => {
    if (!isPresetMenuOpen) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (presetDropdownRef.current && !presetDropdownRef.current.contains(e.target as Node)) {
        setIsPresetMenuOpen(false);
      }
    };
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setIsPresetMenuOpen(false);
    };
    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [isPresetMenuOpen]);

  const loadMorePresets = useCallback(() => {
    if (isLoadingMorePresets || presets.length >= totalPresetsCount) return;
    const reqId = presetListReqIdRef.current;
    const nextOffset = presets.length;
    setIsLoadingMorePresets(true);
    fetchDraftPresets(season, selectedTournamentCat, debouncedPresetQuery, nextOffset, 100)
      .then((res) => {
        if (reqId !== presetListReqIdRef.current) return;
        const incoming = res.presets || [];
        setPresets((prev) => {
          const seen = new Set(prev.map((p) => p.game_id));
          const merged = [...prev];
          incoming.forEach((p) => {
            if (!seen.has(p.game_id)) {
              seen.add(p.game_id);
              merged.push(p);
            }
          });
          return merged;
        });
        if (typeof res.total_count === 'number') {
          setTotalPresetsCount(res.total_count);
        }
      })
      .catch((err) => {
        console.error('Failed to load more draft presets:', err);
      })
      .finally(() => {
        if (reqId === presetListReqIdRef.current) {
          setIsLoadingMorePresets(false);
        }
      });
  }, [isLoadingMorePresets, presets.length, totalPresetsCount, season, selectedTournamentCat, debouncedPresetQuery]);

  const handlePresetMenuScroll = (e: React.UIEvent<HTMLDivElement>) => {
    const el = e.currentTarget;
    if (el.scrollHeight - el.scrollTop - el.clientHeight < 80) {
      loadMorePresets();
    }
  };

  const boardChamps = useMemo(() => {
    const s = new Set<string>();
    Object.values(blueSlots).forEach((c) => c && s.add(c));
    Object.values(redSlots).forEach((c) => c && s.add(c));
    return s;
  }, [blueSlots, redSlots]);

  const takenChamps = useMemo(() => {
    const s = new Set<string>(fearlessSet);
    Object.values(blueSlots).forEach((c) => c && s.add(c));
    Object.values(redSlots).forEach((c) => c && s.add(c));
    return s;
  }, [blueSlots, redSlots, fearlessSet]);

  const activeStep = useMemo(() => {
    if (activeSlotTarget) {
      return DRAFT_SEQUENCE.find(
        (s) =>
          s.side === activeSlotTarget.side &&
          s.action === activeSlotTarget.action &&
          s.n === activeSlotTarget.n
      );
    }
    for (const step of DRAFT_SEQUENCE) {
      const val =
        step.side === 'Blue'
          ? blueSlots[`${step.action}${step.n}`]
          : redSlots[`${step.action}${step.n}`];
      if (!val) return step;
    }
    return null;
  }, [blueSlots, redSlots, activeSlotTarget]);

  const isDraftComplete = useMemo(() => {
    return DRAFT_SEQUENCE.every((step) => {
      const val =
        step.side === 'Blue'
          ? blueSlots[`${step.action}${step.n}`]
          : redSlots[`${step.action}${step.n}`];
      return Boolean(val);
    });
  }, [blueSlots, redSlots]);

  const pushHistory = useCallback(() => {
    setDraftHistory((prev) => [
      ...prev.slice(-30),
      {
        blueSlots: { ...blueSlots },
        redSlots: { ...redSlots },
        firstSide,
        blueRoleOrder: [...blueRoleOrder],
        redRoleOrder: [...redRoleOrder],
        blueCustomRoles,
        redCustomRoles,
        activePreset,
        selectedPresetId,
        fearlessLocked: [...fearlessLocked],
        fearlessLockGames: { ...fearlessLockGames },
        fearlessLockSides: { ...fearlessLockSides },
        seriesGame,
      },
    ]);
  }, [
    blueSlots,
    redSlots,
    firstSide,
    blueRoleOrder,
    redRoleOrder,
    blueCustomRoles,
    redCustomRoles,
    activePreset,
    selectedPresetId,
    fearlessLocked,
    fearlessLockGames,
    fearlessLockSides,
    seriesGame,
  ]);

  const handleUndo = useCallback(() => {
    if (draftHistory.length === 0) return;
    const last = draftHistory[draftHistory.length - 1];
    setDraftHistory((prev) => prev.slice(0, -1));
    setBlueSlots(last.blueSlots);
    setRedSlots(last.redSlots);
    setFirstSide(last.firstSide);
    setBlueRoleOrder(last.blueRoleOrder);
    setRedRoleOrder(last.redRoleOrder);
    setBlueCustomRoles(last.blueCustomRoles);
    setRedCustomRoles(last.redCustomRoles);
    setActivePreset(last.activePreset);
    setSelectedPresetId(last.selectedPresetId);
    setFearlessLocked([...last.fearlessLocked]);
    setFearlessLockGames({ ...last.fearlessLockGames });
    setFearlessLockSides({ ...last.fearlessLockSides });
    setSeriesGame(last.seriesGame);
    setStagedChamp(null);
    setActiveSlotTarget(null);
    lastLockedTurnRef.current = '';
  }, [draftHistory]);

  const autoSortRoles = useCallback(
    (side: 'Blue' | 'Red') => {
      pushHistory();
      const currentPicks =
        side === 'Blue'
          ? [1, 2, 3, 4, 5].map((i) => blueSlots[`pick${i}`]).filter(Boolean) as string[]
          : [1, 2, 3, 4, 5].map((i) => redSlots[`pick${i}`]).filter(Boolean) as string[];

      if (currentPicks.length !== 5) return;

      const optimal = assignOptimalRoles(currentPicks, champMap);
      const newSlots: DraftSlotSelection = {};
      optimal.forEach((c, idx) => {
        newSlots[`pick${idx + 1}`] = c;
      });

      if (side === 'Blue') {
        setBlueSlots((prev) => ({ ...prev, ...newSlots }));
        setBlueRoleOrder([...STANDARD_ROLES]);
        setBlueCustomRoles(false);
      } else {
        setRedSlots((prev) => ({ ...prev, ...newSlots }));
        setRedRoleOrder([...STANDARD_ROLES]);
        setRedCustomRoles(false);
      }
    },
    [blueSlots, redSlots, champMap, pushHistory]
  );

  const runEvaluation = useCallback(async () => {
    const reqId = ++evalReqIdRef.current;
    setIsEvaluating(true);
    try {
      const res = await evaluateDraft({
        season,
        league,
        patch,
        first_side: firstSide,
        blue: blueSlots,
        red: redSlots,
        blue_role_order: blueCustomRoles ? blueRoleOrder : null,
        red_role_order: redCustomRoles ? redRoleOrder : null,
        fearless_locked: [...fearlessSet],
      });
      if (reqId === evalReqIdRef.current) {
        setEvalResult(res);
      }
    } catch (err) {
      if (reqId === evalReqIdRef.current) {
        console.error('Draft evaluate error:', err);
      }
    } finally {
      if (reqId === evalReqIdRef.current) {
        setIsEvaluating(false);
      }
    }
  }, [season, league, patch, firstSide, blueSlots, redSlots, blueCustomRoles, redCustomRoles, blueRoleOrder, redRoleOrder, fearlessSet]);

  useEffect(() => {
    runEvaluation();
  }, [runEvaluation]);

  // Synchronous Guarded Lock-in Function
  const handleLockChampion = (champName: string) => {
    if (!activeStep) return;
    const { side, action, n } = activeStep;
    const turnKey = `${side}_${action}_${n}`;

    // Block if already taken in ref or turn already locked
    if (lockedSetRef.current.has(champName) || lastLockedTurnRef.current === turnKey) {
      return;
    }

    pushHistory();
    lastLockedTurnRef.current = turnKey;
    lockedSetRef.current.add(champName);

    const slotKey = `${action}${n}`;

    if (side === 'Blue') {
      const nextBlue = { ...blueSlots, [slotKey]: champName };
      if (action === 'pick') {
        const bluePicks = [1, 2, 3, 4, 5].map((i) => (i === n ? champName : blueSlots[`pick${i}`])).filter(Boolean) as string[];
        if (bluePicks.length === 5) {
          const sorted = assignOptimalRoles(bluePicks, champMap);
          sorted.forEach((c, idx) => {
            nextBlue[`pick${idx + 1}`] = c;
          });
          setBlueRoleOrder([...STANDARD_ROLES]);
          setBlueCustomRoles(false);
        }
      }
      setBlueSlots(nextBlue);
    } else {
      const nextRed = { ...redSlots, [slotKey]: champName };
      if (action === 'pick') {
        const redPicks = [1, 2, 3, 4, 5].map((i) => (i === n ? champName : redSlots[`pick${i}`])).filter(Boolean) as string[];
        if (redPicks.length === 5) {
          const sorted = assignOptimalRoles(redPicks, champMap);
          sorted.forEach((c, idx) => {
            nextRed[`pick${idx + 1}`] = c;
          });
          setRedRoleOrder([...STANDARD_ROLES]);
          setRedCustomRoles(false);
        }
      }
      setRedSlots(nextRed);
    }

    setStagedChamp(null);
    setActiveSlotTarget(null);
  };

  const handleTileClick = (champName: string) => {
    if (takenChamps.has(champName)) return;
    setStagedChamp(champName);
  };

  const handleTileDoubleClick = (champName: string) => {
    if (takenChamps.has(champName)) return;
    handleLockChampion(champName);
  };

  const placeChampion = (
    name: string,
    side: 'Blue' | 'Red',
    action: 'ban' | 'pick',
    n: number
  ) => {
    if (fearlessSet.has(name)) return;
    pushHistory();

    const nextBlue: DraftSlotSelection = { ...blueSlots };
    const nextRed: DraftSlotSelection = { ...redSlots };
    for (const key of Object.keys(nextBlue)) {
      if (nextBlue[key] === name) nextBlue[key] = null;
    }
    for (const key of Object.keys(nextRed)) {
      if (nextRed[key] === name) nextRed[key] = null;
    }

    const slotKey = `${action}${n}`;
    if (side === 'Blue') {
      nextBlue[slotKey] = name;
      if (action === 'pick') {
        const bluePicks = [1, 2, 3, 4, 5].map((i) => nextBlue[`pick${i}`]).filter(Boolean) as string[];
        if (bluePicks.length === 5) {
          const sorted = assignOptimalRoles(bluePicks, champMap);
          sorted.forEach((c, idx) => {
            nextBlue[`pick${idx + 1}`] = c;
          });
          setBlueRoleOrder([...STANDARD_ROLES]);
          setBlueCustomRoles(false);
        }
      }
    } else {
      nextRed[slotKey] = name;
      if (action === 'pick') {
        const redPicks = [1, 2, 3, 4, 5].map((i) => nextRed[`pick${i}`]).filter(Boolean) as string[];
        if (redPicks.length === 5) {
          const sorted = assignOptimalRoles(redPicks, champMap);
          sorted.forEach((c, idx) => {
            nextRed[`pick${idx + 1}`] = c;
          });
          setRedRoleOrder([...STANDARD_ROLES]);
          setRedCustomRoles(false);
        }
      }
    }

    setBlueSlots(nextBlue);
    setRedSlots(nextRed);
    setStagedChamp(null);
    setActiveSlotTarget(null);
    lastLockedTurnRef.current = '';
  };

  const handleClearSlot = (side: 'Blue' | 'Red', action: 'ban' | 'pick', n: number) => {
    pushHistory();
    const slotKey = `${action}${n}`;
    if (side === 'Blue') {
      setBlueSlots((prev) => ({ ...prev, [slotKey]: null }));
    } else {
      setRedSlots((prev) => ({ ...prev, [slotKey]: null }));
    }
    lastLockedTurnRef.current = '';
    setActiveSlotTarget({ side, action, n });
  };

  const handleSelectPreset = async (gameId: string) => {
    const reqId = ++presetReqIdRef.current;
    if (!gameId) {
      pushHistory();
      setSelectedPresetId('');
      setActivePreset(null);
      return;
    }
    try {
      const p = await fetchDraftPresetDetail(gameId);
      if (reqId !== presetReqIdRef.current) return;
      pushHistory();
      setSelectedPresetId(gameId);
      setActivePreset(p);
      setFirstSide(p.first_side);
      setBlueSlots({ ...p.blue });
      setRedSlots({ ...p.red });
      setBlueRoleOrder([...STANDARD_ROLES]);
      setRedRoleOrder([...STANDARD_ROLES]);
      setBlueCustomRoles(false);
      setRedCustomRoles(false);
      setActiveSlotTarget(null);
      setStagedChamp(null);
      lastLockedTurnRef.current = '';
      const locks = p.fearless_locked ?? [];
      const lockGameMap: Record<string, number> = {};
      locks.forEach((champName, idx) => {
        lockGameMap[champName] = Math.floor(idx / 10) + 1;
      });
      setFearlessLocked(locks);
      setFearlessLockGames(lockGameMap);
      setFearlessLockSides(p.fearless_locked_sides ?? {});
      setSeriesGame(locks.length ? p.game_number ?? 1 : 1);
      if (locks.length) setFearlessOn(true);
    } catch (err) {
      console.error('Failed to load draft preset detail:', err);
    }
  };

  const clearBoard = () => {
    setBlueSlots({
      ban1: null,
      ban2: null,
      ban3: null,
      ban4: null,
      ban5: null,
      pick1: null,
      pick2: null,
      pick3: null,
      pick4: null,
      pick5: null,
    });
    setRedSlots({
      ban1: null,
      ban2: null,
      ban3: null,
      ban4: null,
      ban5: null,
      pick1: null,
      pick2: null,
      pick3: null,
      pick4: null,
      pick5: null,
    });
    setBlueRoleOrder([...STANDARD_ROLES]);
    setRedRoleOrder([...STANDARD_ROLES]);
    setBlueCustomRoles(false);
    setRedCustomRoles(false);
    setSelectedPresetId('');
    setActivePreset(null);
    setActiveSlotTarget(null);
    setStagedChamp(null);
    lockedSetRef.current = new Set(fearlessSet);
    lastLockedTurnRef.current = '';
  };

  const handleResetDraft = () => {
    pushHistory();
    setFearlessLocked([]);
    setFearlessLockGames({});
    setFearlessLockSides({});
    setSeriesGame(1);
    clearBoard();
    lockedSetRef.current = new Set();
  };

  const handleNextGame = () => {
    if (!evalResult?.is_complete || seriesGame >= 5) return;
    pushHistory();
    const blueGamePicks = [1, 2, 3, 4, 5]
      .map((i) => blueSlots[`pick${i}`])
      .filter((c): c is string => Boolean(c));
    const redGamePicks = [1, 2, 3, 4, 5]
      .map((i) => redSlots[`pick${i}`])
      .filter((c): c is string => Boolean(c));
    const gamePicks = [...blueGamePicks, ...redGamePicks];
    setFearlessLocked((prev) => {
      const existing = new Set(prev);
      const next = [...prev];
      for (const c of gamePicks) {
        if (!existing.has(c)) {
          existing.add(c);
          next.push(c);
        }
      }
      return next;
    });
    setFearlessLockGames((prev) => {
      const next = { ...prev };
      for (const c of gamePicks) {
        if (next[c] === undefined) {
          next[c] = seriesGame;
        }
      }
      return next;
    });
    setFearlessLockSides((prev) => {
      const next = { ...prev };
      for (const c of blueGamePicks) {
        if (next[c] === undefined) next[c] = 'Blue';
      }
      for (const c of redGamePicks) {
        if (next[c] === undefined) next[c] = 'Red';
      }
      return next;
    });
    setSeriesGame((g) => Math.min(5, g + 1));
    clearBoard();
  };

  const handleAddManualLock = (rawName: string) => {
    const trimmed = rawName.trim();
    if (!trimmed) return;
    const matched = champions.find(
      (c) => c.name.toLowerCase() === trimmed.toLowerCase()
    );
    if (!matched) return;
    if (boardChamps.has(matched.name) || fearlessLocked.includes(matched.name)) {
      setManualLockInput('');
      return;
    }
    pushHistory();
    setFearlessLocked((prev) => [...prev, matched.name]);
    setFearlessLockGames((prev) => ({
      ...prev,
      [matched.name]: Math.max(1, seriesGame - 1),
    }));
    setManualLockInput('');
  };

  const handleRemoveManualLock = (champName: string) => {
    pushHistory();
    setFearlessLocked((prev) => prev.filter((c) => c !== champName));
    setFearlessLockGames((prev) => {
      const next = { ...prev };
      delete next[champName];
      return next;
    });
    setFearlessLockSides((prev) => {
      const next = { ...prev };
      delete next[champName];
      return next;
    });
  };

  // Role Lineup Swapping (Drag-and-Drop or Click-to-Swap)
  const swapRoles = (side: 'Blue' | 'Red', i: number, j: number) => {
    if (i === j) return;
    pushHistory();
    if (side === 'Blue') {
      setBlueCustomRoles(true);
      setBlueSlots((prev) => {
        const k1 = `pick${i + 1}`;
        const k2 = `pick${j + 1}`;
        return { ...prev, [k1]: prev[k2], [k2]: prev[k1] };
      });
    } else {
      setRedCustomRoles(true);
      setRedSlots((prev) => {
        const k1 = `pick${i + 1}`;
        const k2 = `pick${j + 1}`;
        return { ...prev, [k1]: prev[k2], [k2]: prev[k1] };
      });
    }
  };

  const handleSlotClickSwap = (side: 'Blue' | 'Red', index: number) => {
    if (!selectedSwapSlot) {
      setSelectedSwapSlot({ side, index });
    } else if (selectedSwapSlot.side === side) {
      if (selectedSwapSlot.index === index) {
        setSelectedSwapSlot(null);
      } else {
        swapRoles(side, selectedSwapSlot.index, index);
        setSelectedSwapSlot(null);
      }
    } else {
      setSelectedSwapSlot({ side, index });
    }
  };

  // Recommendation lookup map
  const recMap = useMemo(() => {
    const map = new Map<string, DraftRecommendationItem>();
    if (evalResult?.recommendations) {
      evalResult.recommendations.forEach((r) => map.set(r.champion, r));
    }
    return map;
  }, [evalResult]);

  // Filter & sort champions: Recommendations first, then alphabetical A-Z
  const filteredChampions = useMemo(() => {
    const q = searchQuery.toLowerCase().trim();
    const list = champions.filter((c) => {
      if (q && !c.name.toLowerCase().includes(q)) return false;
      if (selectedRoleFilter !== 'ALL') {
        const targetShort = toShortRoleKey(selectedRoleFilter);
        if (targetShort && !c.roles.some((r) => toShortRoleKey(r) === targetShort)) {
          return false;
        }
      }
      return true;
    });

    list.sort((a, b) => {
      const aRec = !takenChamps.has(a.name) && recMap.get(a.name);
      const bRec = !takenChamps.has(b.name) && recMap.get(b.name);
      if (aRec && bRec) return (aRec.rank || 99) - (bRec.rank || 99);
      if (aRec) return -1;
      if (bRec) return 1;
      return a.name.localeCompare(b.name);
    });

    return list;
  }, [champions, searchQuery, selectedRoleFilter, takenChamps, recMap]);


  const blueWinProb = evalResult?.win_probability?.blue_win_prob ?? 50;
  const redWinProb = evalResult?.win_probability?.red_win_prob ?? 50;

  // Header display names: replace with real team name ONLY when preset is active
  const blueDisplayName = activePreset ? activePreset.blue_team : 'Blue Team';
  const redDisplayName = activePreset ? activePreset.red_team : 'Red Team';

  // Check if both sides have 5 picks locked
  const blueHas5Picks = [1, 2, 3, 4, 5].every((i) => Boolean(blueSlots[`pick${i}`]));
  const redHas5Picks = [1, 2, 3, 4, 5].every((i) => Boolean(redSlots[`pick${i}`]));

  const stagedChampObj = stagedChamp ? champMap.get(stagedChamp) : null;
  const stagedRec = stagedChamp ? recMap.get(stagedChamp) : null;

  return (
    <section id="live-draft" className="draft-container">
      {/* Top Header */}
      <div className="section-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h2 className="section-title">LIVE DRAFT ARENA</h2>
          <p className="section-desc">
            Competitive 20-step pick & ban engine with real-time win probability and tactical counter web.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          <button
            type="button"
            className="drawer-close-btn"
            onClick={handleUndo}
            disabled={draftHistory.length === 0}
            style={{
              opacity: draftHistory.length === 0 ? 0.45 : 1,
              cursor: draftHistory.length === 0 ? 'not-allowed' : 'pointer',
            }}
            title="Undo last pick or action"
          >
            <Undo2 size={13} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
            UNDO
          </button>
          <button
            type="button"
            className="drawer-close-btn"
            onClick={() => {
              pushHistory();
              setFirstSide(firstSide === 'Blue' ? 'Red' : 'Blue');
            }}
            title="Toggle first pick team"
          >
            <ArrowRightLeft size={13} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
            FIRST: {firstSide.toUpperCase()}
          </button>
          <button
            type="button"
            className="drawer-close-btn"
            onClick={handleResetDraft}
            title="Clear all picks, bans, presets, and Fearless series locks"
          >
            <RotateCcw size={13} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
            RESET
          </button>
          <button
            type="button"
            className={`drawer-close-btn ${fearlessOn ? 'fearless-btn-active' : ''}`}
            onClick={() => setFearlessOn((v) => !v)}
            title="Toggle Fearless draft series mode"
          >
            FEARLESS: {fearlessOn ? 'ON' : 'OFF'}
          </button>
        </div>
      </div>

      {/* Pro Match Presets Toolbar */}
      <div className="preset-selector-row">
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', width: '100%' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '10px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Trophy size={15} style={{ color: 'var(--color-accent)' }} />
              <span className="preset-label">PRO MATCH PRESETS:</span>
            </div>
            {activePreset && (
              <button
                type="button"
                className="subtab-btn"
                onClick={() => {
                  setSelectedPresetId('');
                  setActivePreset(null);
                }}
              >
                CLEAR PRESET
              </button>
            )}
          </div>

          {/* Tournament Category Filter Pills */}
          <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap', alignItems: 'center' }}>
            {TOURNAMENT_CATEGORIES.map((cat) => (
              <button
                key={cat}
                type="button"
                className={`subtab-btn ${selectedTournamentCat === cat ? 'active' : ''}`}
                onClick={() => setSelectedTournamentCat(cat)}
                style={{ fontSize: '0.7rem', padding: '3px 8px' }}
              >
                {cat}
              </button>
            ))}
          </div>

          {/* Search Input & Select Box */}
          <div style={{ display: 'flex', gap: '10px', alignItems: 'center', flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', background: 'var(--color-paper-3)', border: '1px solid var(--color-rule)', borderRadius: '6px', padding: '0 8px', flex: '1', minWidth: 0 }}>
              <Search size={14} style={{ color: 'var(--color-muted)', flexShrink: 0 }} />
              <input
                type="text"
                placeholder="Search team, patch, match..."
                value={presetSearchQuery}
                onChange={(e) => setPresetSearchQuery(e.target.value)}
                style={{ background: 'transparent', border: 'none', color: 'var(--color-ink)', outline: 'none', fontSize: '0.8rem', padding: '6px 0', width: '100%', minWidth: 0 }}
              />
            </div>

            <div className="preset-dropdown" ref={presetDropdownRef}>
              <button
                type="button"
                className="preset-dropdown-trigger"
                aria-expanded={isPresetMenuOpen}
                onClick={() => setIsPresetMenuOpen((prev) => !prev)}
              >
                <span className="preset-dropdown-trigger-label">
                  {activePreset && activePreset.game_id === selectedPresetId
                    ? activePreset.label
                    : `-- Load Pro Match Draft Preset (${totalPresetsCount.toLocaleString()} Matches Available) --`}
                </span>
                <span className="preset-dropdown-meta">
                  <span className="preset-count-pill">
                    {presets.length.toLocaleString()} / {totalPresetsCount.toLocaleString()}
                  </span>
                  <ChevronDown size={14} style={{ color: 'var(--color-muted)' }} />
                </span>
              </button>

              {isPresetMenuOpen && (
                <div className="preset-dropdown-menu" onScroll={handlePresetMenuScroll}>
                  {presets.length === 0 ? (
                    <div style={{ padding: '14px 12px', fontSize: '0.8rem', color: 'var(--color-muted)', textAlign: 'center' }}>
                      No matches found for this filter.
                    </div>
                  ) : (
                    <>
                      {presets.map((preset) => (
                        <button
                          key={preset.game_id}
                          type="button"
                          className={`preset-dropdown-option ${selectedPresetId === preset.game_id ? 'active' : ''}`}
                          onClick={() => {
                            setIsPresetMenuOpen(false);
                            handleSelectPreset(preset.game_id);
                          }}
                        >
                          {preset.label}
                        </button>
                      ))}
                      <div className="preset-dropdown-footer">
                        {isLoadingMorePresets
                          ? 'LOADING NEXT 100 MATCHES...'
                          : presets.length < totalPresetsCount
                          ? `SHOWING ${presets.length.toLocaleString()} OF ${totalPresetsCount.toLocaleString()} MATCHES — SCROLL DOWN TO LOAD MORE`
                          : `ALL ${totalPresetsCount.toLocaleString()} MATCHES LOADED`}
                      </div>
                    </>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Fearless Series Strip */}
      {fearlessOn && (
        <div className="fearless-strip">
          <div className="fearless-strip-top">
            <span className="fearless-status">
              GAME {seriesGame} · {fearlessLocked.length} LOCKED
            </span>
            <div className="fearless-actions">
              <div className="fearless-manual-add">
                <input
                  type="text"
                  list="fearless-champ-list"
                  className="fearless-input"
                  placeholder="Add locked champion..."
                  value={manualLockInput}
                  onChange={(e) => setManualLockInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault();
                      handleAddManualLock(manualLockInput);
                    }
                  }}
                />
                <datalist id="fearless-champ-list">
                  {champions.map((c) => (
                    <option key={c.name} value={c.name} />
                  ))}
                </datalist>
                <button
                  type="button"
                  className="subtab-btn"
                  onClick={() => handleAddManualLock(manualLockInput)}
                >
                  ADD
                </button>
              </div>
              <button
                type="button"
                className="drawer-close-btn fearless-next-btn"
                onClick={handleNextGame}
                disabled={!evalResult?.is_complete || seriesGame >= 5}
                title={
                  seriesGame >= 5
                    ? 'Maximum 5 games in a series'
                    : !evalResult?.is_complete
                    ? 'Complete all 20 draft steps to advance to next game'
                    : 'Lock picks and advance to next game'
                }
              >
                NEXT GAME
              </button>
            </div>
          </div>

          {(fearlessLocked.length > 0 || dragChamp) && (
            <div
              className={`fearless-chips ${fearlessDropHover && dragChamp ? 'drop-hover' : ''}`}
              onDragOver={(e) => {
                if (dragChamp || e.dataTransfer.types.includes('application/x-lol-champ')) {
                  e.preventDefault();
                  setFearlessDropHover(true);
                }
              }}
              onDragLeave={() => setFearlessDropHover(false)}
              onDrop={(e) => {
                e.preventDefault();
                setFearlessDropHover(false);
                const dropped = e.dataTransfer.getData('application/x-lol-champ') || dragChamp;
                if (dropped) {
                  handleAddManualLock(dropped);
                }
                setDragChamp(null);
              }}
            >
              {fearlessLocked.length === 0 ? (
                <span className="fearless-drop-placeholder">Drop to lock</span>
              ) : (
                fearlessGroups.map(([gameNum, champs]) => (
                  <div key={gameNum} className="fearless-game-row">
                    <span className="fearless-game-badge">GAME {gameNum}</span>
                    <div className="fearless-game-icons">
                      {champs.map((champName) => {
                        const iconUrl = champMap.get(champName)?.icon_url;
                        const side = fearlessLockSides[champName];
                        const sideClass = side === 'Blue' ? 'fearless-chip-blue' : side === 'Red' ? 'fearless-chip-red' : '';
                        const titleText = side ? `${champName} (${side} · Game ${gameNum})` : `${champName} (Game ${gameNum})`;
                        return (
                          <span key={champName} className={`fearless-chip ${sideClass}`} title={titleText}>
                            {iconUrl ? (
                              <span className="fearless-chip-portrait">
                                <img
                                  src={iconUrl}
                                  alt={champName}
                                  className="fearless-chip-icon"
                                  draggable={false}
                                />
                                <span className="fearless-chip-strike" />
                              </span>
                            ) : (
                              <span className="fearless-chip-fallback">{champName}</span>
                            )}
                            <button
                              type="button"
                              className="fearless-chip-remove"
                              onClick={() => handleRemoveManualLock(champName)}
                              aria-label={`Remove ${champName}`}
                              title={`Unlock ${champName}`}
                            >
                              ×
                            </button>
                          </span>
                        );
                      })}
                    </div>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      )}

      {/* Active Preset Match Context Banner */}
      {activePreset && (
        <div className="preset-banner">
          <div className="preset-banner-info">
            <span className="preset-badge">
              {activePreset.league} PATCH {activePreset.patch}
              {activePreset.stage
                ? ` · ${activePreset.stage.toUpperCase()}`
                : activePreset.split
                ? ` · ${activePreset.split.toUpperCase()}${
                    activePreset.playoffs &&
                    !activePreset.split.toLowerCase().includes('playoff') &&
                    !activePreset.split.toLowerCase().includes('final')
                      ? ' PLAYOFFS'
                      : ''
                  }`
                : activePreset.playoffs
                ? ' · PLAYOFFS'
                : ''}
            </span>
            <span className="preset-match-title">
              {activePreset.blue_team} (Blue) vs {activePreset.red_team} (Red) — Game {activePreset.game_number || 1}
            </span>
            <span className="preset-winner-tag">
              OFFICIAL WINNER: <strong>{activePreset.winner.toUpperCase()} TEAM</strong>
            </span>
          </div>
        </div>
      )}

      {/* Main 3-Column Draft Layout */}
      <div className="draft-columns">
        {/* ── Left Column: Blue Team ── */}
        <DraftTeamColumn
          side="Blue"
          displayName={blueDisplayName}
          firstSide={firstSide}
          slots={blueSlots}
          activeStep={activeStep}
          has5Picks={blueHas5Picks}
          champMap={champMap}
          selectedSwapSlot={selectedSwapSlot}
          draggedSlot={draggedSlot}
          dragOverSlot={dragOverSlot}
          dragChamp={dragChamp}
          setDraggedSlot={setDraggedSlot}
          setDragOverSlot={setDragOverSlot}
          setDragChamp={setDragChamp}
          onSelectSlotTarget={setActiveSlotTarget}
          onClearSlot={handleClearSlot}
          onSlotClickSwap={handleSlotClickSwap}
          onAutoSortRoles={autoSortRoles}
          onSwapRoles={swapRoles}
          onPlaceChampion={placeChampion}
        />

        {/* ── Center Column: Turn Command Banner, Snake & Highlighted Champion Pool ── */}
        <div className="draft-center">
          {/* Win Probability Bar */}
          <div className="win-prob-bar-box">
            <div className="prob-header">
              <span style={{ color: 'var(--color-blue-team)' }}>
                {blueDisplayName.toUpperCase()} {blueWinProb}%
              </span>
              <span style={{ fontSize: '0.75rem', color: 'var(--color-muted)' }}>
                {isEvaluating
                  ? 'CALCULATING PROBABILITIES...'
                  : isDraftComplete
                  ? 'FINAL DRAFT PREDICTION'
                  : `TURN ${activeStep?.turn || 20}/20 · ${activeStep ? `${activeStep.side.toUpperCase()} ${activeStep.action.toUpperCase()} ${activeStep.n}` : 'DONE'}`}
              </span>
              <span style={{ color: 'var(--color-red-team)' }}>
                {redDisplayName.toUpperCase()} {redWinProb}%
              </span>
            </div>
            <div className="prob-track">
              <div
                className="prob-fill-blue"
                style={{ width: `${blueWinProb}%` }}
              />
              <div
                className="prob-fill-red"
                style={{ width: `${redWinProb}%` }}
              />
            </div>
          </div>

          {/* Broadcast Turn Command Banner */}
          {activeStep && !isDraftComplete && (
            <div className="lol-turn-banner">
              <div className="lol-turn-header">
                {activeStep.turn <= 6
                  ? 'PHASE 1: BANS'
                  : activeStep.turn <= 12
                  ? 'PHASE 1: PICKS'
                  : activeStep.turn <= 16
                  ? 'PHASE 2: BANS'
                  : 'PHASE 2: PICKS'} &bull; TURN {activeStep.turn} OF 20
              </div>
              <div
                className="lol-turn-main"
                style={{ color: activeStep.side === 'Blue' ? 'var(--color-blue-team)' : 'var(--color-red-team)' }}
              >
                {activeStep.side === 'Blue' ? blueDisplayName.toUpperCase() : redDisplayName.toUpperCase()} {activeStep.action.toUpperCase()} {activeStep.n}
              </div>

              {/* 20-Step Snake Progress Segment Bar */}
              <div className="lol-snake-track">
                {DRAFT_SEQUENCE.map((s) => {
                  const isDone = Boolean(
                    s.side === 'Blue'
                      ? blueSlots[`${s.action}${s.n}`]
                      : redSlots[`${s.action}${s.n}`]
                  );
                  const isCur = activeStep?.turn === s.turn;
                  return (
                    <div
                      key={s.turn}
                      className={`lol-snake-seg ${isDone ? 'done' : ''} ${isCur ? `current ${s.side.toLowerCase()}` : ''}`}
                    />
                  );
                })}
              </div>
            </div>
          )}

          {/* Champion Select Grid with In-Grid Highlighted Recommendations */}
          <div className="champ-grid-box">
            <div className="grid-toolbar">
              <div className="role-tabs">
                {['ALL', 'TOP', 'JGL', 'MID', 'BOT', 'SUP'].map((r) => (
                  <button
                    key={r}
                    type="button"
                    className={`role-tab-btn ${selectedRoleFilter === r ? 'active' : ''}`}
                    onClick={() => setSelectedRoleFilter(r)}
                  >
                    {r !== 'ALL' && <RoleIcon role={r} size={13} ariaHidden={true} />}
                    <span>{r}</span>
                  </button>
                ))}
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Search size={16} style={{ color: 'var(--color-muted)' }} />
                <input
                  type="text"
                  placeholder="Filter champion..."
                  className="grid-search"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>
            </div>

            <div className="champ-icon-tiles">
              {filteredChampions.map((c) => {
                const isFearlessLocked = fearlessSet.has(c.name);
                const isOnBoard = boardChamps.has(c.name);
                const isTaken = takenChamps.has(c.name);
                const rec = !isTaken ? recMap.get(c.name) : null;
                const isStaged = stagedChamp === c.name;

                return (
                  <div
                    key={c.name}
                    className={`cs-tile ${rec?.tier ? `rec-${rec.tier}` : ''} ${isOnBoard ? 'taken' : ''} ${isFearlessLocked ? 'locked' : ''} ${isStaged ? 'selected' : ''}`}
                    draggable={!isTaken}
                    onDragStart={(e) => {
                      if (isTaken) {
                        e.preventDefault();
                        return;
                      }
                      e.dataTransfer.setData('application/x-lol-champ', c.name);
                      e.dataTransfer.effectAllowed = 'move';
                      setDragChamp(c.name);
                    }}
                    onDragEnd={() => setDragChamp(null)}
                    onClick={() => handleTileClick(c.name)}
                    onDoubleClick={() => handleTileDoubleClick(c.name)}
                    title={
                      isFearlessLocked
                        ? `${c.name} (Locked in Game ${fearlessLockGames[c.name] ?? 1})`
                        : isTaken
                        ? `${c.name} (Unavailable)`
                        : rec
                        ? `${c.name} — ${rec.badge}: ${rec.reason}`
                        : c.name
                    }
                  >
                    {rec?.badge && (
                      <span className={`cs-rec-badge ${rec.tier}`}>
                        {rec.badge}
                      </span>
                    )}

                    <div className="cs-avatar-wrap">
                      <img src={c.icon_url} alt={c.name} className="cs-avatar" draggable={false} loading="lazy" referrerPolicy="no-referrer" />
                      {isOnBoard && <div className="cs-strike" />}
                    </div>

                    <span className="cs-name">{c.name}</span>
                  </div>
                );
              })}
            </div>

            {/* Stage & Lock-in Footer */}
            {activeStep && !isDraftComplete && (
              <div className="cs-footer">
                <div className="cs-selected-info">
                  {stagedChampObj ? (
                    <>
                      <img src={stagedChampObj.icon_url} alt={stagedChampObj.name} className="cs-sel-icon" referrerPolicy="no-referrer" />
                      <div className="cs-sel-meta">
                        <div className="cs-sel-top">
                          <span className="cs-sel-name">{stagedChampObj.name}</span>
                          <span className="cs-sel-roles">{stagedChampObj.roles.join(' / ').toUpperCase()}</span>
                          {stagedRec && <span className="cs-sel-stat">{stagedRec.reason}</span>}
                        </div>
                        {stagedRec?.why && stagedRec.why.length > 0 && (
                          <div className="cs-sel-why" title={stagedRec.why.join(' • ')}>
                            &bull; {stagedRec.why[0]}
                          </div>
                        )}
                      </div>
                    </>
                  ) : (
                    <span className="cs-placeholder">
                      Click a champion from the pool to stage, then Lock In (or double-click tile).
                    </span>
                  )}
                </div>

                <button
                  type="button"
                  className={`cs-lock-btn ${stagedChamp ? `ready ${activeStep.side.toLowerCase()}` : ''}`}
                  disabled={!stagedChamp}
                  onClick={() => stagedChamp && handleLockChampion(stagedChamp)}
                >
                  LOCK IN {activeStep.side.toUpperCase()} {activeStep.action.toUpperCase()} {activeStep.n}
                </button>
              </div>
            )}
          </div>
        </div>

        {/* ── Right Column: Red Team ── */}
        <DraftTeamColumn
          side="Red"
          displayName={redDisplayName}
          firstSide={firstSide}
          slots={redSlots}
          activeStep={activeStep}
          has5Picks={redHas5Picks}
          champMap={champMap}
          selectedSwapSlot={selectedSwapSlot}
          draggedSlot={draggedSlot}
          dragOverSlot={dragOverSlot}
          dragChamp={dragChamp}
          setDraggedSlot={setDraggedSlot}
          setDragOverSlot={setDragOverSlot}
          setDragChamp={setDragChamp}
          onSelectSlotTarget={setActiveSlotTarget}
          onClearSlot={handleClearSlot}
          onSlotClickSwap={handleSlotClickSwap}
          onAutoSortRoles={autoSortRoles}
          onSwapRoles={swapRoles}
          onPlaceChampion={placeChampion}
        />
      </div>

      {/* Post-Draft Matchup Synthesis & Interactive Visual Counter Web */}
      {evalResult?.is_complete && evalResult.verdict && (
        <div
          style={{
            background: 'var(--color-paper-2)',
            border: '1px solid var(--color-rule)',
            borderRadius: 'var(--radius-card)',
            padding: '20px 24px',
            marginTop: '8px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px', flexWrap: 'wrap', gap: '12px' }}>
            <div>
              <span style={{ fontSize: '0.74rem', fontWeight: 800, color: 'var(--color-accent)', letterSpacing: '0.05em' }}>
                MATCHUP SIMULATION SUMMARY
              </span>
              <h3 style={{ margin: '4px 0 0 0', fontSize: '1.2rem', fontWeight: 800, color: 'var(--color-ink-2)' }}>
                PREDICTED VERDICT: {(evalResult.verdict.favored || evalResult.verdict.favored_side || 'EVEN').toUpperCase()} FAVORED
              </h3>
            </div>
            <span
              style={{
                fontSize: '0.82rem',
                fontWeight: 800,
                padding: '4px 14px',
                borderRadius: 'var(--radius-pill)',
                background: (evalResult.verdict.favored || evalResult.verdict.favored_side) === 'Blue' ? 'rgba(122, 162, 247, 0.2)' : 'rgba(244, 63, 94, 0.2)',
                color: (evalResult.verdict.favored || evalResult.verdict.favored_side) === 'Blue' ? 'var(--color-blue-team)' : 'var(--color-red-team)',
              }}
            >
              {blueDisplayName.toUpperCase()} {evalResult.win_probability.blue_win_prob}% &bull; {redDisplayName.toUpperCase()} {evalResult.win_probability.red_win_prob}%
            </span>
          </div>

          <p style={{ fontSize: '0.86rem', color: 'var(--color-ink)', lineHeight: '1.5', margin: '0 0 16px 0' }}>
            {evalResult.verdict.verdict_summary || 'Head-to-head match simulation calculated with empirical synergies and counter interactions.'}
          </p>

          <div className="verdict-advantages-grid">
            <div style={{ background: 'var(--color-paper-3)', padding: '14px', borderRadius: '6px', border: '1px solid var(--color-rule)' }}>
              <div style={{ fontSize: '0.78rem', fontWeight: 800, color: 'var(--color-blue-team)', marginBottom: '8px' }}>
                {blueDisplayName.toUpperCase()} ADVANTAGES
              </div>
              <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '0.78rem', lineHeight: '1.5', color: 'var(--color-ink)' }}>
                {(evalResult.verdict.blue?.advantages || evalResult.verdict.tactical_notes?.filter((_, i) => i % 2 === 0) || []).map((adv: string, idx: number) => (
                  <li key={idx}>{adv}</li>
                ))}
              </ul>
            </div>

            <div style={{ background: 'var(--color-paper-3)', padding: '14px', borderRadius: '6px', border: '1px solid var(--color-rule)' }}>
              <div style={{ fontSize: '0.78rem', fontWeight: 800, color: 'var(--color-red-team)', marginBottom: '8px' }}>
                {redDisplayName.toUpperCase()} ADVANTAGES
              </div>
              <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '0.78rem', lineHeight: '1.5', color: 'var(--color-ink)' }}>
                {(evalResult.verdict.red?.advantages || evalResult.verdict.tactical_notes?.filter((_, i) => i % 2 !== 0) || []).map((adv: string, idx: number) => (
                  <li key={idx}>{adv}</li>
                ))}
              </ul>
            </div>
          </div>

          {evalResult.relationships && (
            <MatchupBoard relationships={evalResult.relationships} />
          )}
        </div>
      )}
    </section>
  );
};
