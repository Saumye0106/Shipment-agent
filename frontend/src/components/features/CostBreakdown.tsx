import React from 'react';
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from 'recharts';
import type { CostBreakdown as CostBreakdownType } from '../../types/shipment';
import { LED } from '../ui/LED';

// ============================================================
// COST BREAKDOWN — Dark panel with Recharts pie chart
// ============================================================

interface CostBreakdownProps {
  breakdown: CostBreakdownType;
  totalCost: number;
}

const COLORS = ['#ff4757', '#4a9eff', '#22c55e'];
const LABELS = ['Freight', 'Handling', 'Insurance'];

const CustomTooltip = ({ active, payload }: { active?: boolean; payload?: Array<{ name: string; value: number }> }) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-[#1a2130] border border-[rgba(255,255,255,0.1)] rounded-[8px] px-3 py-2">
        <p className="font-mono text-xs font-bold uppercase tracking-widest text-[rgba(255,255,255,0.6)]">
          {payload[0].name}
        </p>
        <p className="font-mono text-sm font-bold text-white">
          ${payload[0].value.toLocaleString()}
        </p>
      </div>
    );
  }
  return null;
};

export const CostBreakdown: React.FC<CostBreakdownProps> = ({ breakdown, totalCost }) => {
  const data = [
    { name: 'Freight', value: breakdown.freight },
    { name: 'Handling', value: breakdown.handling },
    { name: 'Insurance', value: breakdown.insurance },
  ];

  return (
    <div
      className="
        relative rounded-[16px] p-6 overflow-hidden
        bg-[var(--dark-panel)]
        shadow-[8px_8px_20px_rgba(0,0,0,0.5),_-2px_-2px_8px_rgba(255,255,255,0.05)]
        scanlines
        flex flex-col gap-4
        h-full
      "
    >
      {/* Panel header */}
      <div className="flex items-center justify-between z-10 relative">
        <div className="flex flex-col gap-0.5">
          <span className="font-mono text-xs font-bold uppercase tracking-[0.15em] text-[rgba(255,255,255,0.4)]">
            Cost Readout
          </span>
          <span className="font-mono text-lg font-bold text-white text-shadow-dark">
            ${totalCost.toLocaleString()}
          </span>
        </div>
        <LED color="green" label="Budget OK" animate />
      </div>

      {/* Pie chart */}
      <div className="flex-1 min-h-[180px] z-10 relative">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              innerRadius="55%"
              outerRadius="80%"
              paddingAngle={3}
              dataKey="value"
              stroke="none"
            >
              {data.map((_, index) => (
                <Cell key={`cell-${index}`} fill={COLORS[index]} />
              ))}
            </Pie>
            <Tooltip content={<CustomTooltip />} />
          </PieChart>
        </ResponsiveContainer>
      </div>

      {/* Legend rows */}
      <div className="flex flex-col gap-2 z-10 relative">
        {data.map((entry, i) => (
          <div key={i} className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div
                className="h-2 w-2 rounded-full flex-shrink-0"
                style={{ backgroundColor: COLORS[i], boxShadow: `0 0 6px ${COLORS[i]}` }}
              />
              <span className="font-mono text-xs uppercase tracking-widest text-[rgba(255,255,255,0.5)]">
                {LABELS[i]}
              </span>
            </div>
            <span className="font-mono text-xs font-bold text-white">
              ${entry.value.toLocaleString()}
            </span>
          </div>
        ))}
      </div>

      {/* Divider */}
      <div className="h-px bg-[rgba(255,255,255,0.08)] z-10 relative" />

      {/* Total */}
      <div className="flex items-center justify-between z-10 relative">
        <span className="font-mono text-xs font-bold uppercase tracking-widest text-[rgba(255,255,255,0.4)]">
          Total
        </span>
        <span className="font-mono text-sm font-bold text-[var(--accent)]">
          ${totalCost.toLocaleString()} USD
        </span>
      </div>
    </div>
  );
};
