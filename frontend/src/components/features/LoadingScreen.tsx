import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { PROCESSING_STEPS } from '../../lib/api';

// ============================================================
// LOADING SCREEN — Theatrical mechanical loading interstitial
// ============================================================

interface LoadingScreenProps {
  isVisible: boolean;
}

export const LoadingScreen: React.FC<LoadingScreenProps> = ({ isVisible }) => {
  const [stepIndex, setStepIndex] = useState(0);
  const [dots, setDots] = useState('');

  useEffect(() => {
    if (!isVisible) {
      setStepIndex(0);
      return;
    }

    // Advance steps
    const stepInterval = setInterval(() => {
      setStepIndex((prev) => Math.min(prev + 1, PROCESSING_STEPS.length - 1));
    }, 500);

    // Animate dots
    const dotsInterval = setInterval(() => {
      setDots((prev) => (prev.length >= 3 ? '' : prev + '.'));
    }, 400);

    return () => {
      clearInterval(stepInterval);
      clearInterval(dotsInterval);
    };
  }, [isVisible]);

  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          key="loading"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.3 }}
          className="
            fixed inset-0 z-50
            bg-[var(--background)]
            flex flex-col items-center justify-center gap-8
            px-6
          "
        >
          {/* Mechanical spinner */}
          <div className="relative flex items-center justify-center">
            {/* Outer ring */}
            <div
              className="
                h-24 w-24 rounded-full
                border-4 border-[var(--muted)]
                shadow-[var(--shadow-card)]
              "
            />
            {/* Spinning accent arc */}
            <div
              className="
                absolute h-24 w-24 rounded-full
                border-4 border-transparent border-t-[var(--accent)]
                animate-spin
              "
              style={{ animationDuration: '1s', animationTimingFunction: 'linear' }}
            />
            {/* Inner circle */}
            <div
              className="
                absolute h-14 w-14 rounded-full
                bg-[var(--background)]
                shadow-[var(--shadow-pressed)]
                flex items-center justify-center
              "
            >
              <div className="h-3 w-3 rounded-full bg-[var(--accent)] animate-pulse shadow-[var(--shadow-glow-red)]" />
            </div>
          </div>

          {/* Status text */}
          <div className="flex flex-col items-center gap-3 text-center">
            <span className="font-mono text-xs font-bold uppercase tracking-[0.2em] text-[var(--text-muted)]">
              Agent Processing{dots}
            </span>
            <AnimatePresence mode="wait">
              <motion.p
                key={stepIndex}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.3 }}
                className="font-mono text-sm text-[var(--text)] max-w-sm"
              >
                {PROCESSING_STEPS[stepIndex]}
              </motion.p>
            </AnimatePresence>
          </div>

          {/* Step progress track */}
          <div className="flex gap-2">
            {PROCESSING_STEPS.map((_, i) => (
              <div
                key={i}
                className={`
                  h-1.5 rounded-full transition-all duration-500
                  ${i <= stepIndex
                    ? 'w-6 bg-[var(--accent)] shadow-[0_0_6px_rgba(255,71,87,0.5)]'
                    : 'w-3 bg-[var(--muted)] shadow-[var(--shadow-recessed)]'
                  }
                `}
              />
            ))}
          </div>

          {/* Label */}
          <div
            className="
              rounded-[8px] px-4 py-2
              bg-[var(--dark-panel)]
              shadow-[4px_4px_12px_rgba(0,0,0,0.3)]
            "
          >
            <span className="font-mono text-[10px] font-bold uppercase tracking-[0.2em] text-[var(--text-muted)]">
              ReAct Loop — Evaluating Routes
            </span>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
};
