const fs = require('fs');

const b = `import React from 'react';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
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
  const base = 'inline-flex items-center justify-center gap-2 select-none cursor-pointer font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed';
  
  const variants = {
    primary: 'bg-primary-500 hover:bg-primary-600 text-slate-900 rounded-full',
    secondary: 'bg-white border border-gray-200 text-slate-700 hover:bg-gray-50 rounded-full',
    ghost: 'bg-transparent text-slate-600 hover:bg-gray-100 hover:text-slate-900 rounded-full',
  };

  const sizes = {
    sm: 'h-8 px-3 text-xs',
    md: 'h-10 px-4 text-sm',
    lg: 'h-12 px-6 text-base',
  };

  return (
    <button className={\`\${base} \${variants[variant]} \${sizes[size]} \${className}\`} disabled={disabled || loading} {...props}>
      {loading && <span className="h-4 w-4 rounded-full border-2 border-slate-900 border-t-transparent animate-spin" />}
      {children}
    </button>
  );
};`;
fs.writeFileSync('src/components/ui/Button.tsx', b);

const c = `import React from 'react';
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
      className={\`\${base} \${shadowClass} \${className}\`}
    >
      {children}
    </motion.div>
  );
};`;
fs.writeFileSync('src/components/ui/Card.tsx', c);

const i = `import React from 'react';

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export const Input: React.FC<InputProps> = ({ label, error, className = '', id, ...props }) => {
  return (
    <div className="flex flex-col gap-1.5 w-full">
      {label && <label htmlFor={id} className="text-sm font-medium text-slate-700">{label}</label>}
      <input
        id={id}
        className={\`h-10 w-full rounded-full px-4 bg-white text-slate-900 text-sm border border-gray-200 outline-none transition-colors placeholder:text-gray-400 focus:border-primary-500 focus:ring-1 focus:ring-primary-500 disabled:opacity-50 disabled:bg-gray-50 disabled:cursor-not-allowed \${error ? 'border-red-500' : ''} \${className}\`}
        {...props}
      />
      {error && <span className="text-xs text-red-500">{error}</span>}
    </div>
  );
};

export interface TextareaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
}

export const Textarea: React.FC<TextareaProps> = ({ label, error, className = '', id, ...props }) => {
  return (
    <div className="flex flex-col gap-1.5 w-full">
      {label && <label htmlFor={id} className="text-sm font-medium text-slate-700">{label}</label>}
      <textarea
        id={id}
        className={\`w-full rounded-2xl px-4 py-3 bg-white text-slate-900 text-sm border border-gray-200 outline-none transition-colors resize-none placeholder:text-gray-400 focus:border-primary-500 focus:ring-1 focus:ring-primary-500 disabled:opacity-50 \${className}\`}
        {...props}
      />
      {error && <span className="text-xs text-red-500">{error}</span>}
    </div>
  );
};`;
fs.writeFileSync('src/components/ui/Input.tsx', i);

const l = `import React from 'react';

type DotColor = 'green' | 'red' | 'amber' | 'blue';

export const LED: React.FC<{ color?: DotColor; label?: string; animate?: boolean; size?: 'sm'|'md' }> = ({ color = 'green', label, animate = true, size = 'sm' }) => {
  const sizeClass = size === 'sm' ? 'h-2 w-2' : 'h-3 w-3';
  const fillMap = { green: 'bg-green-500', red: 'bg-red-500', amber: 'bg-amber-500', blue: 'bg-blue-500' };
  return (
    <div className="flex items-center gap-2">
      <div className="relative flex items-center justify-center">
        {animate && <div className={\`absolute \${sizeClass} rounded-full \${fillMap[color]} opacity-40 animate-ping\`} />}
        <div className={\`relative \${sizeClass} rounded-full \${fillMap[color]} flex-shrink-0\`} />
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
  return <span className={\`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium \${vMap[variant]} \${className}\`}>{children}</span>;
};
`;
fs.writeFileSync('src/components/ui/LED.tsx', l);
console.log('done!');
