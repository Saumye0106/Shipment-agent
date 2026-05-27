import React from 'react';

// ============================================================
// INPUT — Recessed data slot
// ============================================================

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export const Input: React.FC<InputProps> = ({ label, error, className = '', id, ...props }) => {
  return (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label
          htmlFor={id}
          className="font-mono text-xs font-bold uppercase tracking-widest text-[var(--text-muted)]"
        >
          {label}
        </label>
      )}
      <input
        id={id}
        className={`
          h-14 w-full rounded-[8px] px-6
          bg-[var(--background)] text-[var(--text)]
          font-mono text-sm
          border-none outline-none
          shadow-[var(--shadow-recessed)]
          placeholder:text-[var(--text-muted)] placeholder:opacity-60
          focus-visible:shadow-[inset_4px_4px_8px_#babecc,_inset_-4px_-4px_8px_#ffffff,_0_0_0_2px_var(--accent)]
          transition-shadow duration-200
          disabled:opacity-50 disabled:cursor-not-allowed
          ${className}
        `}
        {...props}
      />
      {error && (
        <span className="font-mono text-xs text-[var(--accent)] tracking-wide">{error}</span>
      )}
    </div>
  );
};

// ============================================================
// TEXTAREA — Recessed multi-line data slot
// ============================================================

interface TextareaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
}

export const Textarea: React.FC<TextareaProps> = ({ label, error, className = '', id, ...props }) => {
  return (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label
          htmlFor={id}
          className="font-mono text-xs font-bold uppercase tracking-widest text-[var(--text-muted)]"
        >
          {label}
        </label>
      )}
      <textarea
        id={id}
        className={`
          w-full rounded-[8px] px-6 py-4
          bg-[var(--background)] text-[var(--text)]
          font-mono text-sm leading-relaxed
          border-none outline-none resize-none
          shadow-[var(--shadow-recessed)]
          placeholder:text-[var(--text-muted)] placeholder:opacity-55
          focus-visible:shadow-[inset_4px_4px_8px_#babecc,_inset_-4px_-4px_8px_#ffffff,_0_0_0_2px_var(--accent)]
          transition-shadow duration-200
          disabled:opacity-50 disabled:cursor-not-allowed
          ${className}
        `}
        {...props}
      />
      {error && (
        <span className="font-mono text-xs text-[var(--accent)] tracking-wide">{error}</span>
      )}
    </div>
  );
};
