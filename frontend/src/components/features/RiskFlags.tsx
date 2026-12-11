import React from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle } from 'lucide-react';
import { Card } from '../ui/Card';
import { LED } from '../ui/LED';

// ============================================================
// RISK FLAGS — Warning badges list
// ============================================================

interface RiskFlagsProps {
  flags: string[];
}

export const RiskFlags: React.FC<RiskFlagsProps> = ({ flags }) => {
  if (!flags.length) return null;

  return (
    <Card className="flex flex-col gap-4">
      <div className="flex items-center gap-2.5">
        <LED color="amber" label="Risk Assessment" animate size="sm" />
      </div>

      <div className="flex flex-col gap-2">
        {flags.map((flag, i) => (
          <motion.div
            key={i}
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: i * 0.06, duration: 0.28 }}
            className="flex items-start gap-3 p-3 rounded-lg bg-gray-50"
          >
            <AlertTriangle size={14} className="text-amber-500 flex-shrink-0 mt-0.5" strokeWidth={2} />
            <span className="text-sm text-slate-600 leading-relaxed">{flag}</span>
          </motion.div>
        ))}
      </div>
    </Card>
  );
};
