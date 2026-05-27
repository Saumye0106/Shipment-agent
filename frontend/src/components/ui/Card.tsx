import React from 'react';
import { motion } from 'framer-motion';

// ============================================================
// CARD — Bolted panel module with screws + vent slots
// ============================================================

interface CardProps {
  elevated?: boolean;
  dark?: boolean;
  className?: string;
  children: React.ReactNode;
  hover?: boolean;
}

export const Card: React.FC<CardProps> = ({
  elevated = false,
  dark = false,
  hover = false,
  className = '',
  children,
}) => {
  const base = `
    relative rounded-[16px] p-6 overflow-hidden
    screws
  `;

  const lightStyle = elevated
    ? 'bg-[var(--background)] shadow-[var(--shadow-floating)]'
    : 'bg-[var(--background)] shadow-[var(--shadow-card)]';

  const darkStyle = 'bg-[var(--dark-panel)] text-white shadow-[8px_8px_20px_rgba(0,0,0,0.5),_-2px_-2px_8px_rgba(255,255,255,0.05)]';

  return (
    <motion.div
      whileHover={hover ? { y: -4 } : undefined}
      transition={{ duration: 0.3, ease: [0.4, 0, 0.2, 1] }}
      className={`${base} ${dark ? darkStyle : lightStyle} ${className}`}
    >
      {/* Vent slots — top right */}
      {!dark && (
        <div className="absolute top-4 right-6 flex gap-1 z-10">
          {[0, 1, 2].map((i) => (
            <div
              key={i}
              className="h-6 w-1 rounded-full bg-[var(--muted)] shadow-[inset_1px_1px_3px_rgba(0,0,0,0.15),_inset_-1px_-1px_2px_rgba(255,255,255,0.6)]"
            />
          ))}
        </div>
      )}
      {children}
    </motion.div>
  );
};
