import React from 'react';

type DotColor = 'green' | 'red' | 'amber' | 'blue';

export const LED: React.FC<{ color?: DotColor; label?: string; animate?: boolean; size?: 'sm'|'md' }> = ({ color = 'green', label, animate = true, size = 'sm' }) => {
  const sizeClass = size === 'sm' ? 'h-2 w-2' : 'h-3 w-3';
  const fillMap = { green: 'bg-green-500', red: 'bg-red-500', amber: 'bg-amber-500', blue: 'bg-blue-500' };
  return (
    <div className="flex items-center gap-2">
      <div className="relative flex items-center justify-center">
        {animate && <div className={`absolute ${sizeClass} rounded-full ${fillMap[color]} opacity-40 animate-ping`} />}
        <div className={`relative ${sizeClass} rounded-full ${fillMap[color]} flex-shrink-0`} />
      </div>
      {label && <span className="text-sm font-medium text-slate-600">{label}</span>}
    </div>
  );
};

export const Badge: React.FC<{ variant?: 'default' | 'accent' | 'success' | 'warning' | 'error' | 'dark'; children: React.ReactNode; className?: string }> = ({ variant = 'default', children, className = '' }) => {
  const vMap = {
    default: 'bg-gray-100 text-gray-700 border border-gray-200',
    accent: 'bg-primary-100 text-primary-800 border border-primary-200',
    success: 'bg-green-100 text-green-800 border border-green-200',
    warning: 'bg-amber-100 text-amber-800 border border-amber-200',
    error: 'bg-red-100 text-red-800 border border-red-200',
    dark: 'bg-slate-800 text-white border border-slate-700',
  };
  return <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${vMap[variant]} ${className}`}>{children}</span>;
};
