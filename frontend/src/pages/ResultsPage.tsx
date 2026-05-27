import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowLeft } from 'lucide-react';
import type { ShipmentResult } from '../types/shipment';
import { Navbar } from '../components/layout/Navbar';
import { LoadingScreen } from '../components/features/LoadingScreen';
import { RouteCard } from '../components/features/RouteCard';
import { CostBreakdown } from '../components/features/CostBreakdown';
import { ReActTrace } from '../components/features/ReActTrace';
import { RiskFlags } from '../components/features/RiskFlags';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/LED';

// ============================================================
// RESULTS PAGE — Route "/results"
// ============================================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.15, delayChildren: 0.1 },
  },
};

const colVariants = {
  hidden: { opacity: 0, y: 32 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.5, ease: [0.175, 0.885, 0.32, 1.275] as [number, number, number, number] },
  },
};

export const ResultsPage: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(true);

  const state = location.state as { query: string; result: ShipmentResult } | null;

  useEffect(() => {
    // Show loading for a moment to display the theatrical loading screen
    const timer = setTimeout(() => setIsLoading(false), 600);
    return () => clearTimeout(timer);
  }, []);

  // Redirect to home if no state
  useEffect(() => {
    if (!state?.result) {
      navigate('/', { replace: true });
    }
  }, [state, navigate]);

  if (!state?.result) return null;

  const { query, result } = state;
  const totalCost =
    result.cost_breakdown.freight +
    result.cost_breakdown.handling +
    result.cost_breakdown.insurance;

  return (
    <div className="min-h-screen flex flex-col">
      <LoadingScreen isVisible={isLoading} />
      <Navbar />

      {!isLoading && (
        <main className="flex-1 max-w-[72rem] mx-auto w-full px-6 md:px-12 py-10">
          {/* Page header */}
          <motion.div
            initial={{ opacity: 0, y: -16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8"
          >
            <div className="flex flex-col gap-2">
              <div className="flex items-center gap-2 flex-wrap">
                <Badge variant="accent">Route Found</Badge>
                <Badge variant="dark">{result.selected_route.mode.toUpperCase()} FREIGHT</Badge>
              </div>
              <p className="font-mono text-xs text-[var(--text-muted)] max-w-[60ch] leading-relaxed">
                <span className="text-[var(--text-muted)] opacity-60">Query: </span>
                &ldquo;{query}&rdquo;
              </p>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate('/')}
              className="self-start sm:self-auto"
            >
              <ArrowLeft size={14} />
              New Query
            </Button>
          </motion.div>

          {/* Main results grid */}
          <motion.div
            variants={containerVariants}
            initial="hidden"
            animate="visible"
            className="grid grid-cols-1 lg:grid-cols-3 gap-6"
          >
            {/* Left column — Route card + Risk flags */}
            <motion.div variants={colVariants} className="flex flex-col gap-6">
              <RouteCard route={result.selected_route} />
              <RiskFlags flags={result.risk_flags} />
            </motion.div>

            {/* Center column — Cost breakdown */}
            <motion.div variants={colVariants} className="lg:min-h-[500px]">
              <CostBreakdown breakdown={result.cost_breakdown} totalCost={totalCost} />
            </motion.div>

            {/* Right column — ReAct trace */}
            <motion.div variants={colVariants} className="lg:min-h-[500px]">
              <ReActTrace steps={result.agent_trace} reasoning={result.reasoning} />
            </motion.div>
          </motion.div>
        </main>
      )}

      {/* Footer */}
      {!isLoading && (
        <footer className="py-6 px-6 md:px-12 border-t border-[var(--muted)] shadow-[0_-1px_0_rgba(255,255,255,0.8)] mt-auto">
          <div className="max-w-[72rem] mx-auto">
            <span className="font-mono text-xs text-[var(--text-muted)]">
              DeepFrog AI Hackathon · Track 1 · Team Alpha
            </span>
          </div>
        </footer>
      )}
    </div>
  );
};
