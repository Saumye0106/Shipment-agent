import React from 'react';

// ============================================================
// LED — Status indicator with glow + pulse
// ============================================================

type LEDColor = 'green' | 'red' | 'amber' | 'blue';

interface LEDProps {
  color?: LEDColor;
  label?: string;
  animate?: boolean;
  size?: 'sm' | 'md';
}

const colorMap: Record<LEDColor, { fill: string; glow: string }> = {
  green: {
    fill: 'bg-green-400',
    glow: 'shadow-[0_0_8px_3px_rgba(74,222,128,0.7)]',
  },
  red: {
    fill: 'bg-[var(--accent)]',
    glow: 'shadow-[var(--shadow-glow-red)]',
  },
  amber: {
    fill: 'bg-amber-400',
    glow: 'shadow-[var(--shadow-glow-amber)]',
  },
  blue: {
    fill: 'bg-blue-400',
    glow: 'shadow-[0_0_8px_3px_rgba(96,165,250,0.7)]',
  },
};

export const LED: React.FC<LEDProps> = ({
  color = 'green',
  label,
  animate = true,
  size = 'sm',
}) => {
  const sizeClass = size === 'sm' ? 'h-2.5 w-2.5' : 'h-3.5 w-3.5';
  const { fill, glow } = colorMap[color];

  return (
    <div className="flex items-center gap-2">
      <div
        className={`
          ${sizeClass} rounded-full ${fill} ${glow}
          ${animate ? 'animate-pulse' : ''}
          flex-shrink-0
        `}
      />
      {label && (
        <span className="font-mono text-xs font-bold uppercase tracking-widest text-[var(--text-muted)]">
          {label}
        </span>
      )}
    </div>
  );
};

// ============================================================
// BADGE — Monospace stamped label
// ============================================================

type BadgeVariant = 'default' | 'accent' | 'success' | 'warning' | 'dark';

interface BadgeProps {
  variant?: BadgeVariant;
  children: React.ReactNode;
  className?: string;
}

const badgeVariants: Record<BadgeVariant, string> = {
  default: 'bg-[var(--muted)] text-[var(--text-muted)] shadow-[var(--shadow-recessed)]',
  accent: 'bg-[var(--accent)] text-white shadow-[2px_2px_4px_rgba(166,50,60,0.4)]',
  success: 'bg-green-100 text-green-800 shadow-[var(--shadow-recessed)]',
  warning: 'bg-amber-100 text-amber-800 shadow-[var(--shadow-recessed)]',
  dark: 'bg-[var(--dark-panel)] text-[var(--foreground)] shadow-[2px_2px_6px_rgba(0,0,0,0.3)]',
};

export const Badge: React.FC<BadgeProps> = ({
  variant = 'default',
  children,
  className = '',
}) => {
  return (
    <span
      className={`
        inline-flex items-center gap-1.5 rounded-[4px] px-2.5 py-1
        font-mono text-xs font-bold uppercase tracking-widest
        ${badgeVariants[variant]} ${className}
      `}
    >
      {children}
    </span>
  );
};
