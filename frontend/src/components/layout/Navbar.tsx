import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Package, ChevronRight } from 'lucide-react';
import { LED } from '../ui/LED';

// ============================================================
// NAVBAR — Chassis header with LED status indicator
// ============================================================

export const Navbar: React.FC = () => {
  const location = useLocation();
  const isResults = location.pathname === '/results';

  return (
    <header
      className="
        w-full h-16 flex items-center justify-between px-6 md:px-10
        bg-[var(--background)]
        shadow-[0_4px_12px_#babecc,_0_-1px_0_#ffffff]
        sticky top-0 z-50
      "
    >
      {/* Logo */}
      <Link to="/" className="flex items-center gap-3 group">
        <div
          className="
            h-9 w-9 rounded-full flex items-center justify-center
            bg-[var(--background)]
            shadow-[var(--shadow-floating)]
            group-hover:shadow-[var(--shadow-card)]
            transition-shadow duration-300
          "
        >
          <Package size={18} className="text-[var(--accent)]" strokeWidth={2} />
        </div>
        <div className="flex flex-col">
          <span className="font-mono text-xs font-bold uppercase tracking-widest text-[var(--text)] leading-none">
            ShipmentAI
          </span>
          <span className="font-mono text-[9px] uppercase tracking-widest text-[var(--text-muted)] leading-none mt-0.5">
            Orchestration Agent
          </span>
        </div>
      </Link>

      {/* Center breadcrumb on results page */}
      {isResults && (
        <div className="hidden md:flex items-center gap-2 font-mono text-xs text-[var(--text-muted)] uppercase tracking-widest">
          <span>Query</span>
          <ChevronRight size={12} />
          <span className="text-[var(--text)] font-bold">Route Analysis</span>
        </div>
      )}

      {/* Status indicator */}
      <div className="flex items-center gap-4">
        <LED color="green" label="System Operational" animate />
        {isResults && (
          <Link
            to="/"
            className="
              hidden sm:block font-mono text-xs font-bold uppercase tracking-widest
              text-[var(--text-muted)] hover:text-[var(--accent)]
              transition-colors duration-200
            "
          >
            New Query
          </Link>
        )}
      </div>
    </header>
  );
};
