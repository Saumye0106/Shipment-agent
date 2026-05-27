import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronDown, Cpu, Eye, Zap } from 'lucide-react';
import type { TraceStep } from '../../types/shipment';
import { Badge } from '../ui/LED';

// ============================================================
// REACT TRACE — Dark CRT screen accordion viewer
// ============================================================

interface ReActTraceProps {
  steps: TraceStep[];
  reasoning: string;
}

const TraceStepItem: React.FC<{ step: TraceStep; isOpen: boolean; onToggle: () => void }> = ({
  step,
  isOpen,
  onToggle,
}) => {
  return (
    <div className="border-b border-[rgba(255,255,255,0.07)] last:border-0">
      {/* Accordion header */}
      <button
        onClick={onToggle}
        className="
          w-full flex items-center justify-between gap-3 py-3 px-1
          text-left group
          hover:bg-[rgba(255,255,255,0.03)] rounded-[4px]
          transition-colors duration-150
        "
      >
        <div className="flex items-center gap-3 min-w-0">
          <span
            className="
              h-6 w-6 rounded-full flex-shrink-0 flex items-center justify-center
              font-mono text-[10px] font-bold
              bg-[var(--accent)] text-white
              shadow-[0_0_6px_rgba(255,71,87,0.4)]
            "
          >
            {step.step}
          </span>
          <span className="font-mono text-xs font-bold uppercase tracking-widest text-[rgba(255,255,255,0.6)] truncate">
            Step {step.step} — {step.action.replace(/_/g, ' ')}
          </span>
        </div>
        <ChevronDown
          size={14}
          className={`
            text-[rgba(255,255,255,0.3)] flex-shrink-0
            transition-transform duration-300
            ${isOpen ? 'rotate-180' : ''}
          `}
        />
      </button>

      {/* Accordion body */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            key={`step-${step.step}-body`}
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25, ease: [0.4, 0, 0.2, 1] }}
            className="overflow-hidden"
          >
            <div className="flex flex-col gap-3 pb-4 pt-1 px-1">
              {/* Thought */}
              <div className="flex flex-col gap-1.5">
                <div className="flex items-center gap-1.5">
                  <Eye size={11} className="text-[rgba(255,255,255,0.35)]" />
                  <span className="font-mono text-[10px] font-bold uppercase tracking-[0.15em] text-[rgba(255,255,255,0.35)]">
                    Thought
                  </span>
                </div>
                <p className="font-mono text-xs text-[rgba(255,255,255,0.55)] leading-relaxed pl-4 border-l border-[rgba(255,255,255,0.1)]">
                  {step.thought}
                </p>
              </div>

              {/* Action */}
              <div className="flex flex-col gap-1.5">
                <div className="flex items-center gap-1.5">
                  <Zap size={11} className="text-[var(--accent)]" />
                  <span className="font-mono text-[10px] font-bold uppercase tracking-[0.15em] text-[var(--accent)]">
                    Action
                  </span>
                </div>
                <div className="pl-4 border-l border-[rgba(255,71,87,0.3)]">
                  <Badge variant="accent" className="text-[10px]">
                    {step.action.replace(/_/g, ' ')}
                  </Badge>
                </div>
              </div>

              {/* Observation */}
              <div className="flex flex-col gap-1.5">
                <div className="flex items-center gap-1.5">
                  <Cpu size={11} className="text-green-400" />
                  <span className="font-mono text-[10px] font-bold uppercase tracking-[0.15em] text-green-400">
                    Observation
                  </span>
                </div>
                <p className="font-mono text-xs text-green-300 leading-relaxed pl-4 border-l border-green-800">
                  {step.observation}
                </p>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export const ReActTrace: React.FC<ReActTraceProps> = ({ steps, reasoning }) => {
  const [openStep, setOpenStep] = useState<number | null>(null);

  return (
    <div
      className="
        relative rounded-[16px] overflow-hidden
        bg-[var(--dark-panel)]
        shadow-[8px_8px_20px_rgba(0,0,0,0.5),_-2px_-2px_8px_rgba(255,255,255,0.05)]
        scanlines
        flex flex-col
        h-full
      "
    >
      {/* Panel bezel header */}
      <div
        className="
          flex items-center justify-between px-5 py-3
          bg-[rgba(0,0,0,0.25)]
          border-b border-[rgba(255,255,255,0.07)]
          relative z-10
        "
      >
        <div className="flex items-center gap-2.5">
          <div className="h-3 w-3 rounded-full bg-[var(--accent)] shadow-[var(--shadow-glow-red)] animate-pulse" />
          <span className="font-mono text-[10px] font-bold uppercase tracking-[0.2em] text-[rgba(255,255,255,0.5)]">
            Agent Log
          </span>
        </div>
        <Badge variant="dark" className="text-[9px] border border-[rgba(255,255,255,0.1)]">
          {steps.length} steps
        </Badge>
      </div>

      {/* Accordion steps */}
      <div className="flex-1 overflow-y-auto px-5 pt-2 relative z-10">
        {steps.map((step) => (
          <TraceStepItem
            key={step.step}
            step={step}
            isOpen={openStep === step.step}
            onToggle={() => setOpenStep(openStep === step.step ? null : step.step)}
          />
        ))}
      </div>

      {/* Reasoning footer */}
      <div
        className="
          px-5 py-4
          bg-[rgba(0,0,0,0.2)]
          border-t border-[rgba(255,255,255,0.07)]
          relative z-10
        "
      >
        <span className="font-mono text-[10px] font-bold uppercase tracking-[0.15em] text-[rgba(255,255,255,0.3)] block mb-2">
          Final Reasoning
        </span>
        <p className="font-mono text-xs text-[rgba(255,255,255,0.55)] leading-relaxed">
          {reasoning}
        </p>
      </div>
    </div>
  );
};
