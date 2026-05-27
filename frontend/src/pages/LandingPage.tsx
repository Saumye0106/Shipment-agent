import React from 'react';
import { motion } from 'framer-motion';
import { Cpu, BarChart2, GitBranch } from 'lucide-react';
import { Navbar } from '../components/layout/Navbar';
import { Card } from '../components/ui/Card';
import { LED, Badge } from '../components/ui/LED';
import { QueryInput } from '../components/features/QueryInput';

// ============================================================
// LANDING PAGE — Route "/"
// ============================================================

const containerVariants = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { staggerChildren: 0.12 } },
};

const itemVariants = {
  hidden: { opacity: 0, y: 24 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.5, ease: [0.175, 0.885, 0.32, 1.275] as [number, number, number, number] } },
};

// CSS device mockup mini-dashboard screen
const DeviceMockup: React.FC = () => (
  <div
    className="
      relative w-full max-w-sm mx-auto
      rounded-[24px]
      border-4 border-[var(--dark-panel)]
      shadow-[16px_16px_40px_rgba(0,0,0,0.3),_-4px_-4px_16px_rgba(255,255,255,0.6)]
      overflow-hidden
    "
    style={{
      backgroundImage: `url("data:image/png;base64,iVBORw0KGgoAAAA")`,
    }}
  >
    {/* Hardware side buttons */}
    <div className="absolute -right-2 top-8 h-12 w-2 rounded-r-[4px] bg-[var(--border)] shadow-[2px_2px_4px_rgba(0,0,0,0.2)]" />
    <div className="absolute -right-2 top-24 h-8 w-2 rounded-r-[4px] bg-[var(--border)] shadow-[2px_2px_4px_rgba(0,0,0,0.2)]" />

    {/* Screen bezel */}
    <div
      className="
        bg-[#0d1117] p-4
        scanlines
        min-h-[280px]
      "
    >
      {/* Power LED */}
      <div className="flex items-center justify-between mb-4">
        <span className="font-mono text-[9px] uppercase tracking-widest text-green-400 opacity-70">
          ShipmentAI v1.0
        </span>
        <div className="h-2 w-2 rounded-full bg-green-400 animate-pulse shadow-[0_0_6px_rgba(74,222,128,0.8)]" />
      </div>

      {/* Mini route card */}
      <div className="rounded-[8px] bg-[rgba(255,255,255,0.04)] border border-[rgba(255,255,255,0.07)] p-3 mb-3">
        <div className="font-mono text-[9px] uppercase tracking-widest text-[rgba(255,255,255,0.35)] mb-1">
          Selected Route
        </div>
        <div className="flex items-center justify-between">
          <span className="font-mono text-xs font-bold text-white">🚢 Sea — Maersk</span>
          <span className="font-mono text-xs font-bold text-[var(--accent)]">$3,650</span>
        </div>
        <div className="font-mono text-[9px] text-[rgba(255,255,255,0.4)] mt-1">
          Dubai → Rotterdam · 14 days
        </div>
      </div>

      {/* Mini bar chart */}
      <div className="rounded-[8px] bg-[rgba(255,255,255,0.04)] border border-[rgba(255,255,255,0.07)] p-3 mb-3">
        <div className="font-mono text-[9px] uppercase tracking-widest text-[rgba(255,255,255,0.35)] mb-2">
          Cost Breakdown
        </div>
        {[
          { label: 'Freight', w: '85%', color: 'bg-[var(--accent)]' },
          { label: 'Handling', w: '30%', color: 'bg-blue-400' },
          { label: 'Insurance', w: '18%', color: 'bg-green-400' },
        ].map((bar) => (
          <div key={bar.label} className="flex items-center gap-2 mb-1.5">
            <span className="font-mono text-[8px] text-[rgba(255,255,255,0.4)] w-12 flex-shrink-0">
              {bar.label}
            </span>
            <div className="flex-1 h-1.5 rounded-full bg-[rgba(255,255,255,0.08)]">
              <div className={`h-full rounded-full ${bar.color}`} style={{ width: bar.w }} />
            </div>
          </div>
        ))}
      </div>

      {/* Trace indicator */}
      <div className="flex items-center gap-2">
        <div className="flex gap-1">
          {[1, 2, 3, 4].map((s) => (
            <div
              key={s}
              className="h-1.5 w-1.5 rounded-full bg-[var(--accent)] opacity-70"
              style={{ animationDelay: `${s * 0.2}s` }}
            />
          ))}
        </div>
        <span className="font-mono text-[8px] text-[rgba(255,255,255,0.3)] uppercase tracking-widest">
          4 reasoning steps
        </span>
      </div>
    </div>
  </div>
);

const STATS = [
  { value: '3', label: 'Route Modes', sublabel: 'Air · Sea · Road' },
  { value: '<5s', label: 'Response Time', sublabel: 'Avg agent latency' },
  { value: '100%', label: 'Constraint Safe', sublabel: 'Budget + SLA enforced' },
  { value: 'ReAct', label: 'Reasoning', sublabel: 'Full trace exposed' },
];

const HOW_IT_WORKS = [
  { icon: Cpu, step: '01', title: 'Parse', desc: 'Natural language query extracted into structured fields' },
  { icon: GitBranch, step: '02', title: 'Reason', desc: 'ReAct agent calls pricing, weather, and congestion tools' },
  { icon: BarChart2, step: '03', title: 'Decide', desc: 'Route scored, constraints enforced, decision justified' },
];

export const LandingPage: React.FC = () => {
  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />

      <main className="flex-1">
        {/* ── Hero Section ── */}
        <section className="max-w-[72rem] mx-auto px-6 md:px-12 pt-16 pb-12">
          <motion.div
            variants={containerVariants}
            initial="hidden"
            animate="visible"
            className="grid grid-cols-1 lg:grid-cols-5 gap-12 items-center"
          >
            {/* Left col — 3/5 */}
            <div className="lg:col-span-3 flex flex-col gap-8">
              <motion.div variants={itemVariants} className="flex flex-col gap-4">
                <div className="flex items-center gap-3">
                  <LED color="green" label="AI Agent Online" animate />
                  <Badge variant="default">Track 1 — DeepFrog Hackathon</Badge>
                </div>
                <h1
                  className="
                    text-4xl md:text-5xl lg:text-6xl font-bold tracking-tight
                    text-[var(--text)]
                    text-embossed
                    leading-[1.1]
                  "
                >
                  Intelligent{' '}
                  <span className="text-[var(--accent)]">Shipment</span>
                  <br />
                  Orchestration
                </h1>
                <p className="text-base md:text-lg text-[var(--text-muted)] leading-relaxed max-w-[55ch]">
                  Describe your shipment in plain English. Our AI agent evaluates air, sea, and road 
                  routes — scoring cost, SLA, weather risk, and port congestion — then delivers a 
                  fully reasoned decision.
                </p>
              </motion.div>

              {/* Query input */}
              <motion.div variants={itemVariants}>
                <Card elevated className="p-8">
                  <QueryInput />
                </Card>
              </motion.div>
            </div>

            {/* Right col — 2/5 */}
            <motion.div
              variants={itemVariants}
              className="lg:col-span-2 flex items-center justify-center"
            >
              <DeviceMockup />
            </motion.div>
          </motion.div>
        </section>

        {/* ── Stats Strip ── */}
        <section
          className="
            bg-[var(--dark-panel)] py-8
            shadow-[0_4px_24px_rgba(0,0,0,0.2),_0_-1px_0_rgba(255,255,255,0.05)]
          "
        >
          <div className="max-w-[72rem] mx-auto px-6 md:px-12">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
              {STATS.map((stat, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 16 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.5 + i * 0.1, duration: 0.4 }}
                  className="flex flex-col gap-1 text-center md:text-left"
                >
                  <span className="font-mono text-2xl font-bold text-white text-shadow-dark">
                    {stat.value}
                  </span>
                  <span className="font-mono text-xs font-bold uppercase tracking-widest text-[rgba(255,255,255,0.6)]">
                    {stat.label}
                  </span>
                  <span className="font-mono text-xs text-[rgba(255,255,255,0.35)]">
                    {stat.sublabel}
                  </span>
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        {/* ── How It Works ── */}
        <section className="max-w-[72rem] mx-auto px-6 md:px-12 py-16">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.6, duration: 0.5 }}
            className="flex flex-col gap-10"
          >
            <div className="flex flex-col gap-2">
              <span className="font-mono text-xs font-bold uppercase tracking-[0.2em] text-[var(--text-muted)]">
                How It Works
              </span>
              <h2 className="text-3xl font-bold text-[var(--text)] text-embossed">
                Three steps to the optimal route
              </h2>
            </div>

            <div className="relative grid grid-cols-1 md:grid-cols-3 gap-6 items-start">
              {/* Connector pipe — desktop only */}
              <div
                className="
                  hidden md:block absolute top-10 left-[calc(16.67%+2rem)] right-[calc(16.67%+2rem)] 
                  h-2.5 rounded-full
                  bg-[var(--muted)]
                  shadow-[inset_0_1px_3px_rgba(0,0,0,0.2),_inset_0_-1px_2px_rgba(255,255,255,0.6)]
                  z-0
                "
              />
              {HOW_IT_WORKS.map(({ icon: Icon, step, title, desc }, i) => (
                <Card key={i} hover className="relative z-10 flex flex-col gap-4">
                  <div className="flex items-center gap-3">
                    <div
                      className="
                        h-10 w-10 rounded-full flex items-center justify-center flex-shrink-0
                        bg-[var(--background)] shadow-[var(--shadow-floating)]
                      "
                    >
                      <Icon size={18} className="text-[var(--accent)]" strokeWidth={1.5} />
                    </div>
                    <span className="font-mono text-xs font-bold uppercase tracking-[0.2em] text-[var(--text-muted)]">
                      Step {step}
                    </span>
                  </div>
                  <div className="flex flex-col gap-1.5">
                    <h3 className="text-lg font-bold text-[var(--text)]">{title}</h3>
                    <p className="text-sm text-[var(--text-muted)] leading-relaxed">{desc}</p>
                  </div>
                </Card>
              ))}
            </div>
          </motion.div>
        </section>
      </main>

      {/* Footer */}
      <footer
        className="
          py-6 px-6 md:px-12
          border-t border-[var(--muted)]
          shadow-[0_-1px_0_rgba(255,255,255,0.8)]
        "
      >
        <div className="max-w-[72rem] mx-auto flex items-center justify-between flex-wrap gap-4">
          <div className="flex items-center gap-2">
            <LED color="green" animate size="sm" />
            <span className="font-mono text-xs text-[var(--text-muted)] uppercase tracking-widest">
              System Operational
            </span>
          </div>
          <span className="font-mono text-xs text-[var(--text-muted)]">
            DeepFrog AI Hackathon · Track 1 · Team Alpha
          </span>
        </div>
      </footer>
    </div>
  );
};
