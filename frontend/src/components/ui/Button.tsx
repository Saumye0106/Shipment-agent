import React from 'react';

// ============================================================
// BUTTON — Tactile 3D physical key
// ============================================================

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
  children: React.ReactNode;
}

export const Button: React.FC<ButtonProps> = ({
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled,
  children,
  className = '',
  ...props
}) => {
  const base = `
    relative inline-flex items-center justify-center gap-2 select-none cursor-pointer
    font-mono font-bold uppercase tracking-widest transition-all duration-150
    rounded-[8px] border border-transparent
    focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--accent)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--background)]
    disabled:opacity-50 disabled:cursor-not-allowed
    active:translate-y-[2px]
  `;

  const variants = {
    primary: `
      bg-[var(--accent)] text-white
      shadow-[4px_4px_8px_rgba(166,50,60,0.4),_-4px_-4px_8px_rgba(255,100,110,0.3),_inset_0_1px_0_rgba(255,255,255,0.25)]
      hover:brightness-110
      active:shadow-[inset_4px_4px_8px_rgba(140,30,45,0.5),_inset_-2px_-2px_6px_rgba(255,100,110,0.2)]
    `,
    secondary: `
      bg-[var(--background)] text-[var(--text)]
      shadow-[var(--shadow-card)]
      hover:text-[var(--accent)]
      active:shadow-[var(--shadow-pressed)]
    `,
    ghost: `
      bg-transparent text-[var(--text-muted)]
      hover:bg-[var(--muted)] hover:text-[var(--text)]
      hover:shadow-[var(--shadow-recessed)]
      active:shadow-[var(--shadow-pressed)]
    `,
  };

  const sizes = {
    sm: 'h-10 px-4 text-xs',
    md: 'h-12 px-6 text-sm',
    lg: 'h-14 px-8 text-base',
  };

  return (
    <button
      className={`${base} ${variants[variant]} ${sizes[size]} ${className}`}
      disabled={disabled || loading}
      {...props}
    >
      {loading && (
        <span className="h-4 w-4 rounded-full border-2 border-current border-t-transparent animate-spin" />
      )}
      {children}
    </button>
  );
};
