import React from 'react';

export type CanonicalRole = 'top' | 'jungle' | 'mid' | 'adc' | 'support';
export type ShortRoleKey = 'top' | 'jng' | 'mid' | 'bot' | 'sup';
export type RoleType = CanonicalRole | ShortRoleKey | 'jg' | 'jgl';

const EXACT_ROLE_MAP: Record<string, CanonicalRole> = {
  top: 'top',
  jungle: 'jungle', jg: 'jungle', jgl: 'jungle', jng: 'jungle',
  mid: 'mid', middle: 'mid',
  adc: 'adc', bot: 'adc', bottom: 'adc',
  support: 'support', sup: 'support',
};

const SHORT_ROLE_MAP: Record<CanonicalRole, ShortRoleKey> = {
  top: 'top',
  jungle: 'jng',
  mid: 'mid',
  adc: 'bot',
  support: 'sup',
};

export function normalizeRole(roleStr: string): CanonicalRole | null {
  if (!roleStr) return null;
  const norm = roleStr.toLowerCase().trim();
  if (EXACT_ROLE_MAP[norm]) return EXACT_ROLE_MAP[norm];
  for (const token of norm.split(/[\s/_-]+/)) {
    if (EXACT_ROLE_MAP[token]) return EXACT_ROLE_MAP[token];
  }
  return null;
}

export function toShortRoleKey(roleStr: string): ShortRoleKey | null {
  const canon = normalizeRole(roleStr);
  return canon ? SHORT_ROLE_MAP[canon] : null;
}

interface RoleIconProps {
  role: string;
  size?: number;
  className?: string;
  style?: React.CSSProperties;
  title?: string;
  ariaHidden?: boolean;
}

/**
 * Tactical League of Legends role icon symbols:
 * - TOP: Map frame with bold top-left lane geometry
 * - ADC / BOT: Map frame with bold bottom-right lane geometry
 * - MID: Map frame with bold diagonal lane line
 * - JUNGLE: Stylized bush / jungle foliage crest
 * - SUPPORT: Ward vision totem crest
 */
export const RoleIcon: React.FC<RoleIconProps> = ({
  role,
  size = 14,
  className = '',
  style,
  title,
  ariaHidden,
}) => {
  const normalized = normalizeRole(role);
  if (!normalized) return null;

  const tooltip = title || role.toUpperCase();

  const svgProps: React.SVGProps<SVGSVGElement> = {
    width: size,
    height: size,
    viewBox: '0 0 24 24',
    fill: 'none',
    xmlns: 'http://www.w3.org/2000/svg',
    className: `role-icon-svg ${className}`,
    style: { display: 'inline-block', verticalAlign: 'middle', flexShrink: 0, ...style },
    ...(ariaHidden
      ? { 'aria-hidden': true, 'aria-label': undefined }
      : { 'aria-label': tooltip }),
  };

  switch (normalized) {
    case 'top':
      return (
        <svg {...svgProps}>
          {!ariaHidden && <title>{tooltip}</title>}
          {/* Map boundary */}
          <rect x="3" y="3" width="18" height="18" rx="2.5" stroke="currentColor" strokeWidth="1.2" strokeOpacity="0.25" />
          {/* Dim diagonal & bottom-right lane */}
          <line x1="6" y1="18" x2="18" y2="6" stroke="currentColor" strokeWidth="1.1" strokeOpacity="0.2" />
          <path d="M21 13.5v6a1.5 1.5 0 0 1-1.5 1.5h-6" stroke="currentColor" strokeWidth="1.3" strokeOpacity="0.22" strokeLinecap="round" />
          {/* Bold top-left corner lane */}
          <path d="M3 13.5V4.5A1.5 1.5 0 0 1 4.5 3h9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );

    case 'adc':
      return (
        <svg {...svgProps}>
          {!ariaHidden && <title>{tooltip}</title>}
          {/* Map boundary */}
          <rect x="3" y="3" width="18" height="18" rx="2.5" stroke="currentColor" strokeWidth="1.2" strokeOpacity="0.25" />
          {/* Dim diagonal & top-left lane */}
          <line x1="6" y1="18" x2="18" y2="6" stroke="currentColor" strokeWidth="1.1" strokeOpacity="0.2" />
          <path d="M3 10.5V4.5A1.5 1.5 0 0 1 4.5 3h6" stroke="currentColor" strokeWidth="1.3" strokeOpacity="0.22" strokeLinecap="round" />
          {/* Bold bottom-right corner lane */}
          <path d="M10.5 21h9a1.5 1.5 0 0 0 1.5-1.5v-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );

    case 'mid':
      return (
        <svg {...svgProps}>
          {!ariaHidden && <title>{tooltip}</title>}
          {/* Map boundary */}
          <rect x="3" y="3" width="18" height="18" rx="2.5" stroke="currentColor" strokeWidth="1.2" strokeOpacity="0.25" />
          {/* Dim corners */}
          <path d="M3 9V4.5A1.5 1.5 0 0 1 4.5 3h4.5" stroke="currentColor" strokeWidth="1.3" strokeOpacity="0.22" strokeLinecap="round" />
          <path d="M15 21h4.5a1.5 1.5 0 0 0 1.5-1.5V15" stroke="currentColor" strokeWidth="1.3" strokeOpacity="0.22" strokeLinecap="round" />
          {/* Bold diagonal line */}
          <line x1="5" y1="19" x2="19" y2="5" stroke="currentColor" strokeWidth="3.2" strokeLinecap="round" />
        </svg>
      );

    case 'jungle':
      return (
        <svg {...svgProps}>
          {!ariaHidden && <title>{tooltip}</title>}
          {/* Official League of Legends Jungle Crest */}
          {/* Center Tall Blade */}
          <path
            d="M17.55 2l-1.1 2.21-.86 2.54-.62 3.2-.12 2.79-.41.61-.29 1.03-.08-.86-.29-.99-1.14-2.62.81-2.3 1.11-2.09 1.44-1.96Z"
            fill="currentColor"
          />
          {/* Left Blade Cluster */}
          <path
            d="M6.86 2.33l2.74 4.1 1.68 3.32 1.19 3.36.37 1.64.25 1.96-.13 3.04-.37 1.55-.32.7-1.15-1.52-1.52-1.59-1.76-1.56-2.34-1.72.05-2.13-.41-2.3-.82-2.09-1.19-1.76 1.72.9 1.76 1.31 1.27 1.35.98 1.6.13-2.42-.25-2-.57-2.34Z"
            fill="currentColor"
          />
          {/* Right Blade */}
          <path
            d="M20.83 7.33l-1.19 2.13-.69 1.97-.41 2.17-.04 2.13-3.53 3.16.04-2.3.41-2.17.62-1.72.61-1.19.86-1.27 1.68-1.76Z"
            fill="currentColor"
          />
        </svg>
      );

    case 'support':
      return (
        <svg {...svgProps}>
          {!ariaHidden && <title>{tooltip}</title>}
          {/* Official League of Legends Support Crest */}
          {/* Top Diamond */}
          <path d="M9.66 3.74h4.68l.68 1.13L12 7.3l-3.02-2.43Z" fill="currentColor" />
          {/* Center Tie */}
          <path d="m11.28 10.6.72.62.72-.62 1.68 7.97L12 20.26l-2.4-1.69Z" fill="currentColor" />
          {/* Left Wing */}
          <path d="M2 7.3h6.48l1.74 1.8-1.3 4.11-2.81-1.18 1.68-2.3H5.3Z" fill="currentColor" />
          {/* Right Wing */}
          <path d="M22 7.3h-6.48l-1.74 1.8 1.3 4.11 2.81-1.18-1.68-2.3h2.49Z" fill="currentColor" />
        </svg>
      );

    default:
      return null;
  }
};

interface RoleIconGroupProps {
  rolesStr: string;
  size?: number;
  className?: string;
  ariaHidden?: boolean;
}

/**
 * Renders multiple role icons for composite role strings like "TOP / MID" or "ADC / BOT".
 */
export const RoleIconGroup: React.FC<RoleIconGroupProps> = ({
  rolesStr,
  size = 16,
  className = '',
  ariaHidden,
}) => {
  if (!rolesStr) return null;

  const parts = rolesStr.split('/').map((s) => s.trim()).filter(Boolean);
  const validRoles = Array.from(
    new Set(parts.map(normalizeRole).filter((r): r is CanonicalRole => r !== null))
  );

  if (validRoles.length === 0) {
    return <span style={{ fontSize: '0.72rem', color: 'var(--color-muted)' }}>{rolesStr}</span>;
  }

  return (
    <div
      className={`role-icon-group ${className}`}
      title={ariaHidden ? undefined : rolesStr.toUpperCase()}
      aria-hidden={ariaHidden ? true : undefined}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '5px',
        padding: '3px 6px',
        background: 'var(--color-paper-3)',
        border: '1px solid var(--color-rule)',
        borderRadius: '4px',
        color: 'var(--color-accent)',
      }}
    >
      {validRoles.map((r, i) => (
        <React.Fragment key={`${r}-${i}`}>
          <RoleIcon role={r} size={size} ariaHidden={ariaHidden} />
          {i < validRoles.length - 1 && (
            <span style={{ fontSize: '0.65rem', color: 'var(--color-muted)', opacity: 0.7 }} aria-hidden="true">/</span>
          )}
        </React.Fragment>
      ))}
    </div>
  );
};
