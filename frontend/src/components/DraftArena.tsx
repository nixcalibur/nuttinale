import React, { useState, useEffect, useMemo, useCallback, useRef } from 'react';
import {
  RotateCcw,
  Search,
  ArrowRightLeft,
  Trophy,
  Undo2,
} from 'lucide-react';
import type {
  ChampionRosterItem,
  DraftEvaluateRequest,
  DraftEvaluateResponse,
  DraftSlotSelection,
  DraftPresetItem,
  DraftRecommendationItem,
} from '../types';
import { evaluateDraft, fetchDraftPresets } from '../api/client';
import { MatchupBoard } from './MatchupBoard';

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
      const viableRoles = (cItem?.roles || []).map((r) => r.toLowerCase());

      const targetRole = rolesOrder[rIdx];
      const matchIdx = viableRoles.findIndex(
        (r) =>
          r === targetRole ||
          (targetRole === 'jng' && (r === 'jg' || r === 'jungle')) ||
          (targetRole === 'bot' && r === 'adc') ||
          (targetRole === 'sup' && r === 'support')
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

  // Pro presets state
  const [presets, setPresets] = useState<DraftPresetItem[]>([]);
  const [selectedPresetId, setSelectedPresetId] = useState<string>('');
  const [activePreset, setActivePreset] = useState<DraftPresetItem | null>(null);
  const [selectedTournamentCat, setSelectedTournamentCat] = useState<string>('ALL');
  const [presetSearchQuery, setPresetSearchQuery] = useState<string>('');

  // Staged champion for the Stage & Lock-in bar
  const [stagedChamp, setStagedChamp] = useState<string | null>(null);

  // Click-to-swap state for completed role lineup
  const [selectedSwapSlot, setSelectedSwapSlot] = useState<{ side: 'Blue' | 'Red'; index: number } | null>(null);
  const [draggedSlot, setDraggedSlot] = useState<{ side: 'Blue' | 'Red'; index: number } | null>(null);
  const [dragOverSlot, setDragOverSlot] = useState<{ side: 'Blue' | 'Red'; index: number } | null>(null);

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

  const champMap = useMemo(() => {
    const m = new Map<string, ChampionRosterItem>();
    champions.forEach((c) => m.set(c.name, c));
    return m;
  }, [champions]);


  // Keep lockedSetRef in sync with slots
  useEffect(() => {
    const s = new Set<string>();
    Object.values(blueSlots).forEach((c) => c && s.add(c));
    Object.values(redSlots).forEach((c) => c && s.add(c));
    lockedSetRef.current = s;
  }, [blueSlots, redSlots]);

  // Load Presets
  useEffect(() => {
    let isSubscribed = true;
    fetchDraftPresets(season)
      .then((res) => {
        if (isSubscribed) {
          setPresets(res.presets || []);
        }
      })
      .catch((err) => {
        console.error('Failed to load draft presets:', err);
      });
    return () => {
      isSubscribed = false;
    };
  }, [season]);

  const takenChamps = useMemo(() => {
    const s = new Set<string>();
    Object.values(blueSlots).forEach((c) => c && s.add(c));
    Object.values(redSlots).forEach((c) => c && s.add(c));
    return s;
  }, [blueSlots, redSlots]);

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
    setIsEvaluating(true);
    try {
      const payload: DraftEvaluateRequest = {
        season,
        league,
        patch,
        first_side: firstSide,
        blue: blueSlots,
        red: redSlots,
        blue_role_order: blueCustomRoles ? blueRoleOrder : null,
        red_role_order: redCustomRoles ? redRoleOrder : null,
      };
      const res = await evaluateDraft(payload);
      setEvalResult(res);
    } catch (err) {
      console.error('Draft evaluate error:', err);
    } finally {
      setIsEvaluating(false);
    }
  }, [season, league, patch, firstSide, blueSlots, redSlots, blueCustomRoles, redCustomRoles, blueRoleOrder, redRoleOrder]);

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

  const handleSelectPreset = (gameId: string) => {
    pushHistory();
    setSelectedPresetId(gameId);
    const p = presets.find((item) => item.game_id === gameId);
    if (!p) {
      setActivePreset(null);
      return;
    }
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
  };

  const handleResetDraft = () => {
    pushHistory();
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
    lockedSetRef.current.clear();
    lastLockedTurnRef.current = '';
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
        const f = selectedRoleFilter.toLowerCase();
        const cRoles = c.roles.map((r) => r.toLowerCase());
        if (f === 'jgl' || f === 'jg' || f === 'jungle') {
          if (!cRoles.some((r) => ['jgl', 'jng', 'jungle', 'jg'].includes(r))) return false;
        } else if (f === 'bot' || f === 'adc') {
          if (!cRoles.some((r) => ['bot', 'adc'].includes(r))) return false;
        } else if (f === 'sup' || f === 'support') {
          if (!cRoles.some((r) => ['sup', 'support'].includes(r))) return false;
        } else if (!cRoles.includes(f)) {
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

  // Filter presets by tournament category and search query
  const filteredPresets = useMemo(() => {
    const q = presetSearchQuery.toLowerCase().trim();
    return presets.filter((p) => {
      if (selectedTournamentCat !== 'ALL') {
        const cat = (p.tournament_category || '').toUpperCase();
        if (selectedTournamentCat === 'REGIONAL') {
          if (['WORLDS', 'MSI', 'FIRST STAND', 'EWC', 'LCK', 'LPL', 'LEC', 'LCS'].includes(cat)) {
            return false;
          }
        } else if (cat !== selectedTournamentCat) {
          return false;
        }
      }
      if (q) {
        const matchLabel = p.label.toLowerCase().includes(q);
        const matchBlue = p.blue_team.toLowerCase().includes(q);
        const matchRed = p.red_team.toLowerCase().includes(q);
        const matchPatch = p.patch.toLowerCase().includes(q);
        if (!matchLabel && !matchBlue && !matchRed && !matchPatch) return false;
      }
      return true;
    });
  }, [presets, selectedTournamentCat, presetSearchQuery]);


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
            title="Clear all picks, bans, and team presets"
          >
            <RotateCcw size={13} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
            RESET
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
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', background: 'var(--color-paper-3)', border: '1px solid var(--color-rule)', borderRadius: '6px', padding: '0 8px', flex: '1', minWidth: '220px' }}>
              <Search size={14} style={{ color: 'var(--color-muted)' }} />
              <input
                type="text"
                placeholder="Search team, patch, match..."
                value={presetSearchQuery}
                onChange={(e) => setPresetSearchQuery(e.target.value)}
                style={{ background: 'transparent', border: 'none', color: 'var(--color-ink)', outline: 'none', fontSize: '0.8rem', padding: '6px 0', width: '100%' }}
              />
            </div>

            <select
              className="preset-select"
              value={selectedPresetId}
              onChange={(e) => handleSelectPreset(e.target.value)}
              style={{ flex: '2', minWidth: '300px' }}
            >
              <option value="">
                -- Load Pro Match Draft Preset ({filteredPresets.length} Matches Available) --
              </option>
              {filteredPresets.map((preset) => (
                <option key={preset.game_id} value={preset.game_id}>
                  {preset.label}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Active Preset Match Context Banner */}
      {activePreset && (
        <div className="preset-banner">
          <div className="preset-banner-info">
            <span className="preset-badge">{activePreset.league} PATCH {activePreset.patch}</span>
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
        <div className="team-column blue">
          <div className="team-header">
            <span style={{ color: 'var(--color-blue-team)' }}>{blueDisplayName}</span>
            <span style={{ fontSize: '0.74rem', color: 'var(--color-muted)' }}>
              {firstSide === 'Blue' ? 'FIRST PICK' : 'SECOND PICK'}
            </span>
          </div>

          {/* Bans Strip (1–3 • 4–5 with divider) */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontSize: '0.72rem', fontWeight: 800, color: 'var(--color-muted)', letterSpacing: '0.04em' }}>
              BANS (1–3 • 4–5)
            </span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr 8px 1fr 1fr', gap: '6px', alignItems: 'center' }}>
            {[1, 2, 3].map((i) => {
              const champ = blueSlots[`ban${i}`];
              const isSelected =
                activeStep?.side === 'Blue' &&
                activeStep?.action === 'ban' &&
                activeStep?.n === i;
              const cObj = champ ? champMap.get(champ) : null;

              return (
                <div
                  key={`b-ban-${i}`}
                  onClick={() => setActiveSlotTarget({ side: 'Blue', action: 'ban', n: i })}
                  className={`lol-ban-slot blue ${isSelected ? 'active' : ''} ${champ ? 'filled' : ''}`}
                  title={`Blue Ban ${i}: ${champ || 'Empty'}`}
                >
                  {cObj ? (
                    <>
                      <img src={cObj.icon_url} alt={champ!} className="lol-ban-img" />
                      <div className="lol-ban-strike" />
                    </>
                  ) : (
                    <span className="lol-ban-badge-txt">B{i}</span>
                  )}
                  {champ && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleClearSlot('Blue', 'ban', i);
                      }}
                      className="lol-slot-clear-btn"
                    >
                      ×
                    </button>
                  )}
                </div>
              );
            })}

            <div style={{ width: '2px', height: '24px', background: 'var(--color-rule)', margin: 'auto' }} />

            {[4, 5].map((i) => {
              const champ = blueSlots[`ban${i}`];
              const isSelected =
                activeStep?.side === 'Blue' &&
                activeStep?.action === 'ban' &&
                activeStep?.n === i;
              const cObj = champ ? champMap.get(champ) : null;

              return (
                <div
                  key={`b-ban-${i}`}
                  onClick={() => setActiveSlotTarget({ side: 'Blue', action: 'ban', n: i })}
                  className={`lol-ban-slot blue ${isSelected ? 'active' : ''} ${champ ? 'filled' : ''}`}
                  title={`Blue Ban ${i}: ${champ || 'Empty'}`}
                >
                  {cObj ? (
                    <>
                      <img src={cObj.icon_url} alt={champ!} className="lol-ban-img" />
                      <div className="lol-ban-strike" />
                    </>
                  ) : (
                    <span className="lol-ban-badge-txt">B{i}</span>
                  )}
                  {champ && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleClearSlot('Blue', 'ban', i);
                      }}
                      className="lol-slot-clear-btn"
                    >
                      ×
                    </button>
                  )}
                </div>
              );
            })}
          </div>

          {/* Picks / Completed Role Lineup */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '10px' }}>
            <span style={{ fontSize: '0.72rem', fontWeight: 800, color: 'var(--color-muted)', letterSpacing: '0.04em' }}>
              {blueHas5Picks ? 'ROLE LINEUP (TOP • JG • MID • ADC • SUP)' : 'PICKS'}
            </span>
            {blueHas5Picks && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <button
                  type="button"
                  className="subtab-btn"
                  onClick={() => autoSortRoles('Blue')}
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
              const champ = blueSlots[`pick${i}`];
              const isSelectedTurn =
                activeStep?.side === 'Blue' &&
                activeStep?.action === 'pick' &&
                activeStep?.n === i;
              const isSwapSelected = selectedSwapSlot?.side === 'Blue' && selectedSwapSlot.index === i - 1;
              const cObj = champ ? champMap.get(champ) : null;
              const roleName = STANDARD_ROLES[i - 1];

              const isDragOver = dragOverSlot?.side === 'Blue' && dragOverSlot.index === i - 1;

              return (
                <div
                  key={`b-pick-${i}`}
                  className={`slot-row ${isSelectedTurn ? 'active' : ''} ${champ ? 'draggable' : ''} ${isSwapSelected || isDragOver ? 'drag-over' : ''}`}
                  draggable={Boolean(champ)}
                  onDragStart={(e) => {
                    e.dataTransfer.setData('text/plain', `Blue:${i - 1}`);
                    setDraggedSlot({ side: 'Blue', index: i - 1 });
                  }}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragOverSlot({ side: 'Blue', index: i - 1 });
                  }}
                  onDrop={(e) => {
                    e.preventDefault();
                    if (draggedSlot && draggedSlot.side === 'Blue') {
                      swapRoles('Blue', draggedSlot.index, i - 1);
                    }
                    setDraggedSlot(null);
                    setDragOverSlot(null);
                  }}
                  onClick={() => {
                    if (blueHas5Picks) {
                      handleSlotClickSwap('Blue', i - 1);
                    } else {
                      setActiveSlotTarget({ side: 'Blue', action: 'pick', n: i });
                    }
                  }}
                  title={blueHas5Picks ? 'Click to swap roles with another slot' : 'Click to select champion'}
                >
                  <span className="slot-tag" style={{ color: 'var(--color-blue-team)' }}>
                    {blueHas5Picks ? roleName : `P${i}`}
                  </span>
                  {cObj ? (
                    <img src={cObj.icon_url} alt={champ!} className="slot-avatar" />
                  ) : (
                    <div className="slot-avatar" style={{ background: 'var(--color-paper-2)', border: '1px dashed var(--color-rule)' }} />
                  )}

                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div className="slot-name" style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {champ || (isSelectedTurn ? 'LOCKING IN...' : 'WAITING...')}
                    </div>
                    <div style={{ fontSize: '0.68rem', color: 'var(--color-muted)' }}>
                      BLUE {blueHas5Picks ? roleName : `PICK ${i}`}
                    </div>
                  </div>

                  {champ && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleClearSlot('Blue', 'pick', i);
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
                    {r}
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
                const isTaken = takenChamps.has(c.name);
                const rec = !isTaken ? recMap.get(c.name) : null;
                const isStaged = stagedChamp === c.name;

                return (
                  <div
                    key={c.name}
                    className={`cs-tile ${rec?.tier ? `rec-${rec.tier}` : ''} ${isTaken ? 'taken' : ''} ${isStaged ? 'selected' : ''}`}
                    onClick={() => handleTileClick(c.name)}
                    onDoubleClick={() => handleTileDoubleClick(c.name)}
                    title={
                      isTaken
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
                      <img src={c.icon_url} alt={c.name} className="cs-avatar" loading="lazy" />
                      {isTaken && <div className="cs-strike" />}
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
                      <img src={stagedChampObj.icon_url} alt={stagedChampObj.name} className="cs-sel-icon" />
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
        <div className="team-column red">
          <div className="team-header">
            <span style={{ color: 'var(--color-red-team)' }}>{redDisplayName}</span>
            <span style={{ fontSize: '0.74rem', color: 'var(--color-muted)' }}>
              {firstSide === 'Red' ? 'FIRST PICK' : 'COUNTER PICK'}
            </span>
          </div>

          {/* Bans Strip (1–3 • 4–5 with divider) */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontSize: '0.72rem', fontWeight: 800, color: 'var(--color-muted)', letterSpacing: '0.04em' }}>
              BANS (1–3 • 4–5)
            </span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr 8px 1fr 1fr', gap: '6px', alignItems: 'center' }}>
            {[1, 2, 3].map((i) => {
              const champ = redSlots[`ban${i}`];
              const isSelected =
                activeStep?.side === 'Red' &&
                activeStep?.action === 'ban' &&
                activeStep?.n === i;
              const cObj = champ ? champMap.get(champ) : null;

              return (
                <div
                  key={`r-ban-${i}`}
                  onClick={() => setActiveSlotTarget({ side: 'Red', action: 'ban', n: i })}
                  className={`lol-ban-slot red ${isSelected ? 'active' : ''} ${champ ? 'filled' : ''}`}
                  title={`Red Ban ${i}: ${champ || 'Empty'}`}
                >
                  {cObj ? (
                    <>
                      <img src={cObj.icon_url} alt={champ!} className="lol-ban-img" />
                      <div className="lol-ban-strike" />
                    </>
                  ) : (
                    <span className="lol-ban-badge-txt">R{i}</span>
                  )}
                  {champ && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleClearSlot('Red', 'ban', i);
                      }}
                      className="lol-slot-clear-btn"
                    >
                      ×
                    </button>
                  )}
                </div>
              );
            })}

            <div style={{ width: '2px', height: '24px', background: 'var(--color-rule)', margin: 'auto' }} />

            {[4, 5].map((i) => {
              const champ = redSlots[`ban${i}`];
              const isSelected =
                activeStep?.side === 'Red' &&
                activeStep?.action === 'ban' &&
                activeStep?.n === i;
              const cObj = champ ? champMap.get(champ) : null;

              return (
                <div
                  key={`r-ban-${i}`}
                  onClick={() => setActiveSlotTarget({ side: 'Red', action: 'ban', n: i })}
                  className={`lol-ban-slot red ${isSelected ? 'active' : ''} ${champ ? 'filled' : ''}`}
                  title={`Red Ban ${i}: ${champ || 'Empty'}`}
                >
                  {cObj ? (
                    <>
                      <img src={cObj.icon_url} alt={champ!} className="lol-ban-img" />
                      <div className="lol-ban-strike" />
                    </>
                  ) : (
                    <span className="lol-ban-badge-txt">R{i}</span>
                  )}
                  {champ && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleClearSlot('Red', 'ban', i);
                      }}
                      className="lol-slot-clear-btn"
                    >
                      ×
                    </button>
                  )}
                </div>
              );
            })}
          </div>

          {/* Picks / Completed Role Lineup */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '10px' }}>
            <span style={{ fontSize: '0.72rem', fontWeight: 800, color: 'var(--color-muted)', letterSpacing: '0.04em' }}>
              {redHas5Picks ? 'ROLE LINEUP (TOP • JG • MID • ADC • SUP)' : 'PICKS'}
            </span>
            {redHas5Picks && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <button
                  type="button"
                  className="subtab-btn"
                  onClick={() => autoSortRoles('Red')}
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
              const champ = redSlots[`pick${i}`];
              const isSelectedTurn =
                activeStep?.side === 'Red' &&
                activeStep?.action === 'pick' &&
                activeStep?.n === i;
              const isSwapSelected = selectedSwapSlot?.side === 'Red' && selectedSwapSlot.index === i - 1;
              const isDragOver = dragOverSlot?.side === 'Red' && dragOverSlot.index === i - 1;
              const cObj = champ ? champMap.get(champ) : null;
              const roleName = STANDARD_ROLES[i - 1];

              return (
                <div
                  key={`r-pick-${i}`}
                  className={`slot-row ${isSelectedTurn ? 'active' : ''} ${champ ? 'draggable' : ''} ${isSwapSelected || isDragOver ? 'drag-over' : ''}`}
                  draggable={Boolean(champ)}
                  onDragStart={(e) => {
                    e.dataTransfer.setData('text/plain', `Red:${i - 1}`);
                    setDraggedSlot({ side: 'Red', index: i - 1 });
                  }}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragOverSlot({ side: 'Red', index: i - 1 });
                  }}
                  onDrop={(e) => {
                    e.preventDefault();
                    if (draggedSlot && draggedSlot.side === 'Red') {
                      swapRoles('Red', draggedSlot.index, i - 1);
                    }
                    setDraggedSlot(null);
                    setDragOverSlot(null);
                  }}
                  onClick={() => {
                    if (redHas5Picks) {
                      handleSlotClickSwap('Red', i - 1);
                    } else {
                      setActiveSlotTarget({ side: 'Red', action: 'pick', n: i });
                    }
                  }}
                  title={redHas5Picks ? 'Click to swap roles with another slot' : 'Click to select champion'}
                >
                  <span className="slot-tag" style={{ color: 'var(--color-red-team)' }}>
                    {redHas5Picks ? roleName : `P${i}`}
                  </span>
                  {cObj ? (
                    <img src={cObj.icon_url} alt={champ!} className="slot-avatar" />
                  ) : (
                    <div className="slot-avatar" style={{ background: 'var(--color-paper-2)', border: '1px dashed var(--color-rule)' }} />
                  )}

                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div className="slot-name" style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {champ || (isSelectedTurn ? 'LOCKING IN...' : 'WAITING...')}
                    </div>
                    <div style={{ fontSize: '0.68rem', color: 'var(--color-muted)' }}>
                      RED {redHas5Picks ? roleName : `PICK ${i}`}
                    </div>
                  </div>

                  {champ && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleClearSlot('Red', 'pick', i);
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
            {(evalResult.verdict as any).verdict_summary || 'Head-to-head match simulation calculated with empirical synergies and counter interactions.'}
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
            <div style={{ background: 'var(--color-paper-3)', padding: '14px', borderRadius: '6px', border: '1px solid var(--color-rule)' }}>
              <div style={{ fontSize: '0.78rem', fontWeight: 800, color: 'var(--color-blue-team)', marginBottom: '8px' }}>
                {blueDisplayName.toUpperCase()} ADVANTAGES
              </div>
              <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '0.78rem', lineHeight: '1.5', color: 'var(--color-ink)' }}>
                {((evalResult.verdict as any).blue?.advantages || (evalResult.verdict as any).tactical_notes?.filter((_: any, i: number) => i % 2 === 0) || []).map((adv: string, idx: number) => (
                  <li key={idx}>{adv}</li>
                ))}
              </ul>
            </div>

            <div style={{ background: 'var(--color-paper-3)', padding: '14px', borderRadius: '6px', border: '1px solid var(--color-rule)' }}>
              <div style={{ fontSize: '0.78rem', fontWeight: 800, color: 'var(--color-red-team)', marginBottom: '8px' }}>
                {redDisplayName.toUpperCase()} ADVANTAGES
              </div>
              <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '0.78rem', lineHeight: '1.5', color: 'var(--color-ink)' }}>
                {((evalResult.verdict as any).red?.advantages || (evalResult.verdict as any).tactical_notes?.filter((_: any, i: number) => i % 2 !== 0) || []).map((adv: string, idx: number) => (
                  <li key={idx}>{adv}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Interactive Visual Counter Web & Tactical Canvas */}
      {evalResult?.relationships && (
        <MatchupBoard relationships={evalResult.relationships} />
      )}
    </section>
  );
};
