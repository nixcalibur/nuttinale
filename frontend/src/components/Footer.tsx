import React from 'react';
import { ArrowUp } from 'lucide-react';

interface FooterProps {
  onNavigate?: (section: string) => void;
  championCount?: number;
  latestPatch?: string;
}

export const Footer: React.FC<FooterProps> = ({
  onNavigate,
  championCount,
  latestPatch,
}) => {
  const scrollToTop = () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <footer className="app-footer">
      <div className="footer-main">
        <div className="footer-left">
          <div className="footer-brand-row">
            <span className="footer-brand">LOL PRO INTELLIGENCE</span>
            <span className="footer-version">v0.3</span>
            {championCount ? (
              <span className="footer-scope">
                S15–S16 · {championCount} CHAMPIONS
                {latestPatch ? ` · PATCH ${latestPatch}` : ''}
              </span>
            ) : null}
          </div>
          <span className="footer-attribution">
            Match Data:{' '}
            <a
              href="https://oracleselixir.com"
              target="_blank"
              rel="noreferrer"
              className="footer-ext-link"
            >
              Oracle&apos;s Elixir
            </a>{' '}
            · Patch Notes:{' '}
            <a
              href="https://wiki.leagueoflegends.com"
              target="_blank"
              rel="noreferrer"
              className="footer-ext-link"
            >
              LoL Wiki
            </a>{' '}
            · Assets: Riot Data Dragon
          </span>
        </div>

        <div className="footer-links">
          {onNavigate && (
            <div className="footer-nav">
              <button
                type="button"
                className="footer-link-btn"
                onClick={() => onNavigate('meta')}
              >
                ROLE META
              </button>
              <button
                type="button"
                className="footer-link-btn"
                onClick={() => onNavigate('draft')}
              >
                LIVE DRAFT
              </button>
              <button
                type="button"
                className="footer-link-btn"
                onClick={() => onNavigate('scout')}
              >
                SCOUTING
              </button>
              <button
                type="button"
                className="footer-link-btn"
                onClick={() => onNavigate('leaderboard')}
              >
                LEADERBOARD
              </button>
            </div>
          )}
          <button
            type="button"
            className="drawer-close-btn footer-top-btn"
            onClick={scrollToTop}
            title="Scroll back to top"
          >
            <ArrowUp size={13} />
            <span>TOP</span>
          </button>
        </div>
      </div>

      <div className="footer-disclaimer">
        Not endorsed by Riot Games. League of Legends is a trademark of Riot Games, Inc.
      </div>
    </footer>
  );
};
