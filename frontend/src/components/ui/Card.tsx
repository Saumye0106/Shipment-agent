import React from 'react';
import { motion } from 'framer-motion';

export interface CardProps {
  elevated?: boolean;
  dark?: boolean; // Kept for type compatibility but unused in stylings now
  className?: string;
  children: React.ReactNode;
  hover?: boolean;
}

export const Card: React.FC<CardProps> = ({
  elevated = false,
  hover = false,
  className = '',
  children,
}) => {
  const base = 'bg-white border border-gray-100 rounded-2xl p-6';
  const shadowClass = elevated ? 'shadow-lg' : 'shadow-sm text-slate-800';

  return (
    <motion.div
      whileHover={hover ? { y: -2, boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1)' } : undefined}
      transition={{ duration: 0.2 }}
      className={`${base} ${shadowClass} ${className}`}
    >
      {children}
    </motion.div>
  );
};