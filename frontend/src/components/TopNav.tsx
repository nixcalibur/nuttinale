import React from 'react';
import { Activity, Radio } from 'lucide-react';

interface TopNavProps {
  activeSection: string;
  onNavigate: (section: string) => void;
  seasonLabel: string;
  isBackendConnected: boolean;
}

export const TopNav: React.FC<TopNavProps> = ({
  activeSection,
  onNavigate,
  seasonLabel,
  isBackendConnected,
}) => {
  return (
    <nav className="top-nav">
      <div className="nav-brand" style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
        <Activity size={20} className="nav-accent" />
        <span>LOL PRO INTELLIGENCE</span>
        <span className="nav-region-badge">{seasonLabel}</span>
      </div>

      <div className="nav-links">
        <button
          type="button"
          className={`nav-link ${activeSection === 'meta' ? 'active' : ''}`}
          onClick={() => onNavigate('meta')}
          style={{ background: 'none', border: 'none', padding: 0, whiteSpace: 'nowrap' }}
        >
          ROLE META
        </button>
        <button
          type="button"
          className={`nav-link ${activeSection === 'draft' ? 'active' : ''}`}
          onClick={() => onNavigate('draft')}
          style={{ background: 'none', border: 'none', padding: 0, whiteSpace: 'nowrap' }}
        >
          LIVE DRAFT
        </button>
        <button
          type="button"
          className={`nav-link ${activeSection === 'scout' ? 'active' : ''}`}
          onClick={() => onNavigate('scout')}
          style={{ background: 'none', border: 'none', padding: 0, whiteSpace: 'nowrap' }}
        >
          SCOUTING
        </button>
        <button
          type="button"
          className={`nav-link ${activeSection === 'leaderboard' ? 'active' : ''}`}
          onClick={() => onNavigate('leaderboard')}
          style={{ background: 'none', border: 'none', padding: 0, whiteSpace: 'nowrap' }}
        >
          LEADERBOARD
        </button>

        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.75rem', color: isBackendConnected ? 'var(--color-success)' : 'var(--color-muted)', whiteSpace: 'nowrap', flexShrink: 0 }}>
          <Radio size={14} />
          <span>{isBackendConnected ? 'API ONLINE' : 'CONNECTING'}</span>
        </div>
      </div>
    </nav>
  );
};

