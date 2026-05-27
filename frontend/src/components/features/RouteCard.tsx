import React from 'react';
import { motion } from 'framer-motion';
import { Plane, Ship, Truck, MapPin, ArrowRight, DollarSign, Clock } from 'lucide-react';
import type { RouteOption } from '../../types/shipment';
import { Card } from '../ui/Card';
import { LED, Badge } from '../ui/LED';

// ============================================================
// ROUTE CARD — Selected route result display
// ============================================================

interface RouteCardProps {
  route: RouteOption;
}

const ModeIcon: React.FC<{ mode: RouteOption['mode']; size?: number }> = ({ mode, size = 28 }) => {
  const icons = { air: Plane, sea: Ship, road: Truck };
  const Icon = icons[mode];
  return <Icon size={size} strokeWidth={1.5} />;
};

const modeLabels: Record<RouteOption['mode'], string> = {
  air: 'Air Freight',
  sea: 'Sea Freight',
  road: 'Road Freight',
};

const modeColors: Record<RouteOption['mode'], string> = {
  air: 'text-blue-500',
  sea: 'text-teal-500',
  road: 'text-amber-600',
};

export const RouteCard: React.FC<RouteCardProps> = ({ route }) => {
  const { mode, carrier, origin, destination, eta_days, cost_usd } = route;

  return (
    <Card elevated hover className="flex flex-col gap-6">
      {/* Header: Mode + Carrier */}
      <div className="flex items-start justify-between">
        <div className="flex flex-col gap-1">
          <Badge variant="default">Selected Route</Badge>
          <h2 className="font-mono text-xs font-bold uppercase tracking-widest text-[var(--text-muted)] mt-1">
            {carrier}
          </h2>
        </div>
        {/* Mode icon housing */}
        <motion.div
          whileHover={{ rotate: 6, scale: 1.1 }}
          transition={{ duration: 0.2, ease: [0.175, 0.885, 0.32, 1.275] }}
          className={`
            h-16 w-16 rounded-full flex items-center justify-center
            bg-[var(--background)] shadow-[var(--shadow-floating)]
            ${modeColors[mode]}
          `}
        >
          <ModeIcon mode={mode} size={30} />
        </motion.div>
      </div>

      {/* Route: Origin → Destination */}
      <div className="flex flex-col gap-3">
        <span className="font-mono text-xs font-bold uppercase tracking-widest text-[var(--text-muted)]">
          Route
        </span>
        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex items-center gap-1.5">
            <MapPin size={14} className="text-[var(--accent)] flex-shrink-0" />
            <span className="font-mono text-sm font-bold text-[var(--text)]">{origin}</span>
          </div>
          {/* Connector pipe */}
          <div className="flex-1 min-w-[40px] h-2.5 rounded-full bg-[var(--muted)] shadow-[inset_0_1px_3px_rgba(0,0,0,0.2),_inset_0_-1px_2px_rgba(255,255,255,0.6)] hidden sm:block" />
          <ArrowRight size={16} className="text-[var(--text-muted)] sm:hidden" />
          <div className="flex items-center gap-1.5">
            <MapPin size={14} className="text-green-500 flex-shrink-0" />
            <span className="font-mono text-sm font-bold text-[var(--text)]">{destination}</span>
          </div>
        </div>
      </div>

      {/* Divider */}
      <div className="h-px bg-[var(--muted)] shadow-[0_1px_0_rgba(255,255,255,0.8)]" />

      {/* ETA + Cost */}
      <div className="grid grid-cols-2 gap-4">
        {/* ETA */}
        <div
          className="
            flex flex-col gap-2 p-4 rounded-[8px]
            bg-[var(--background)] shadow-[var(--shadow-recessed)]
          "
        >
          <div className="flex items-center gap-2">
            <Clock size={14} className="text-[var(--text-muted)]" />
            <span className="font-mono text-xs font-bold uppercase tracking-widest text-[var(--text-muted)]">
              ETA
            </span>
          </div>
          <div className="flex items-end gap-1">
            <span className="font-mono text-3xl font-bold text-[var(--text)] leading-none">
              {eta_days}
            </span>
            <span className="font-mono text-xs text-[var(--text-muted)] mb-1">days</span>
          </div>
          <LED color="green" label="On Schedule" size="sm" />
        </div>

        {/* Cost */}
        <div
          className="
            flex flex-col gap-2 p-4 rounded-[8px]
            bg-[var(--background)] shadow-[var(--shadow-recessed)]
          "
        >
          <div className="flex items-center gap-2">
            <DollarSign size={14} className="text-[var(--text-muted)]" />
            <span className="font-mono text-xs font-bold uppercase tracking-widest text-[var(--text-muted)]">
              Total Cost
            </span>
          </div>
          <span className="font-mono text-3xl font-bold text-[var(--accent)] leading-none">
            ${cost_usd.toLocaleString()}
          </span>
          <span className="font-mono text-xs text-green-600 font-bold uppercase tracking-wide">
            Within budget
          </span>
        </div>
      </div>

      {/* Mode badge */}
      <Badge variant="dark" className="self-start">
        <ModeIcon mode={mode} size={12} />
        {modeLabels[mode]}
      </Badge>
    </Card>
  );
};
