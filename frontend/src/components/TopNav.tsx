import React from 'react';

interface TopNavProps {
  activeSection: string;
  onNavigate: (section: string) => void;
}

export const TopNav: React.FC<TopNavProps> = ({
  activeSection,
  onNavigate,
}) => {
  return (
    <nav className="top-nav">
      <div className="nav-brand" style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
        <span>LOL PRO INTELLIGENCE</span>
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
      </div>
    </nav>
  );
};

