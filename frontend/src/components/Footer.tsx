import React from 'react';
import { ShieldCheck, Cpu } from 'lucide-react';

interface FooterProps {
  seasonLabel: string;
  patchLabel: string;
}

export const Footer: React.FC<FooterProps> = ({ seasonLabel, patchLabel }) => {
  return (
    <footer className="app-footer">
      <div className="footer-left">
        <span className="footer-brand">
          LOL PRO INTELLIGENCE <span className="footer-accent">SPA</span>
        </span>
        <span className="footer-attribution">
          Decoupled FastAPI Engine · In-Memory Statistical Indexer · Riot Games Data
        </span>
      </div>

      <div className="footer-links">
        <span className="footer-season-tag" style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <Cpu size={14} />
          {seasonLabel} · {patchLabel}
        </span>
        <span style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.78rem', color: 'var(--color-muted)' }}>
          <ShieldCheck size={14} />
          Verified Telemetry
        </span>
      </div>
    </footer>
  );
};

