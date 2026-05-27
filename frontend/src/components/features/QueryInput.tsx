import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Send, Zap } from 'lucide-react';
import { Button } from '../ui/Button';
import { Textarea } from '../ui/Input';
import { postShipment } from '../../lib/api';

// ============================================================
// QUERY INPUT — Hero NL query intake component
// ============================================================

const EXAMPLE_QUERIES = [
  'Ship 500kg electronics from Dubai to Rotterdam, budget $4,000, deliver within 14 days',
  'Urgent 50kg medical supplies from Mumbai to London, need it in 2 days, budget $5,000',
  'Move 2 tons of machinery parts from Shanghai to Hamburg, SLA 30 days, budget $8,000',
];

interface QueryInputProps {
  onSubmitStart?: () => void;
}

export const QueryInput: React.FC<QueryInputProps> = ({ onSubmitStart }) => {
  const [query, setQuery] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) {
      setError('Please describe your shipment requirements.');
      return;
    }
    setError('');
    setIsLoading(true);
    onSubmitStart?.();

    try {
      const result = await postShipment(query);
      navigate('/results', { state: { query, result } });
    } catch (err) {
      setError('Agent unavailable. Please try again.');
      setIsLoading(false);
    }
  };

  return (
    <motion.form
      onSubmit={handleSubmit}
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.3 }}
      className="flex flex-col gap-4"
    >
      <Textarea
        id="shipment-query"
        label="Shipment Request"
        placeholder="e.g. Ship 500kg of electronics from Dubai to Rotterdam by Friday, budget $4,000..."
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        rows={4}
        error={error}
        disabled={isLoading}
      />

      {/* Example query chips */}
      <div className="flex flex-col gap-2">
        <span className="font-mono text-xs uppercase tracking-widest text-[var(--text-muted)]">
          Try an example:
        </span>
        <div className="flex flex-wrap gap-2">
          {EXAMPLE_QUERIES.map((example, i) => (
            <button
              key={i}
              type="button"
              onClick={() => setQuery(example)}
              disabled={isLoading}
              className="
                text-left text-xs font-mono text-[var(--text-muted)]
                rounded-[8px] px-3 py-2
                bg-[var(--background)] shadow-[var(--shadow-recessed)]
                hover:text-[var(--accent)] hover:shadow-[var(--shadow-card)]
                active:shadow-[var(--shadow-pressed)]
                transition-all duration-200
                disabled:opacity-40 disabled:cursor-not-allowed
                max-w-xs truncate
              "
            >
              <Zap size={10} className="inline mr-1.5 text-[var(--accent)]" />
              {example.length > 55 ? example.slice(0, 55) + '…' : example}
            </button>
          ))}
        </div>
      </div>

      <Button
        type="submit"
        variant="primary"
        size="lg"
        loading={isLoading}
        className="self-start w-full sm:w-auto"
      >
        <Send size={16} />
        {isLoading ? 'Processing...' : 'Find Optimal Route'}
      </Button>
    </motion.form>
  );
};
