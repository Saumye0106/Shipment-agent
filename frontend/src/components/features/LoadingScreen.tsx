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
          className="fixed inset-0 z-50 bg-white/70 backdrop-blur-sm flex flex-col items-center justify-center gap-8 px-6"
        >
          {/* Mechanical spinner */}
          <div className="relative flex items-center justify-center">
            <div className="h-24 w-24 rounded-full border-4 border-gray-200 shadow-lg" />
            <div className="absolute h-24 w-24 rounded-full border-4 border-transparent border-t-green-500 animate-spin" style={{ animationDuration: '1s', animationTimingFunction: 'linear' }} />
            <div className="absolute h-14 w-14 rounded-full bg-white shadow-inner flex items-center justify-center">
              <div className="h-3 w-3 rounded-full bg-green-500 animate-pulse" />
            </div>
          </div>

          {/* Status text */}
          <div className="flex flex-col items-center gap-3 text-center">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-600">Agent Processing{dots}</span>
            <AnimatePresence mode="wait">
              <motion.p key={stepIndex} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.3 }} className="text-sm text-slate-700 max-w-sm">
                {PROCESSING_STEPS[stepIndex]}
              </motion.p>
            </AnimatePresence>
          </div>

          {/* Step progress track */}
          <div className="flex gap-2">
            {PROCESSING_STEPS.map((_, i) => (
              <div key={i} className={`${i <= stepIndex ? 'w-6 bg-green-500 shadow-md' : 'w-3 bg-gray-200'} h-1.5 rounded-full transition-all duration-500`} />
            ))}
          </div>

          {/* Label */}
          <div className="rounded-lg px-4 py-2 bg-white shadow">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-600">ReAct Loop — Evaluating Routes</span>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
};
