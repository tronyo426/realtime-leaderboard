'use client';

import { CallStatus } from '@/hooks/usePeer';

const statusConfig: Record<
  CallStatus,
  { label: string; color: string; dot: string }
> = {
  idle: {
    label: 'Ready',
    color: 'text-stone-500',
    dot: 'bg-green-500',
  },
  connecting: {
    label: 'Connecting...',
    color: 'text-amber-600',
    dot: 'bg-amber-500',
  },
  ringing: {
    label: 'Ringing...',
    color: 'text-blue-600',
    dot: 'bg-blue-500',
  },
  incoming: {
    label: 'Incoming call',
    color: 'text-green-600',
    dot: 'bg-green-500',
  },
  active: {
    label: 'In call',
    color: 'text-green-600',
    dot: 'bg-green-500',
  },
  ended: {
    label: 'Call ended',
    color: 'text-stone-500',
    dot: 'bg-stone-400',
  },
  error: {
    label: 'Error',
    color: 'text-red-600',
    dot: 'bg-red-500',
  },
};

export default function StatusBadge({ status }: { status: CallStatus }) {
  const cfg = statusConfig[status];

  return (
    <div className={`flex items-center gap-2 ${cfg.color}`}>
      <span className="relative flex h-2 w-2">
        {(status === 'active' || status === 'ringing' || status === 'connecting') && (
          <span
            className={`animate-ping absolute inline-flex h-full w-full rounded-full ${cfg.dot} opacity-75`}
          />
        )}
        <span
          className={`relative inline-flex rounded-full h-2 w-2 ${cfg.dot}`}
        />
      </span>
      <span className="text-xs font-medium uppercase tracking-widest" style={{ letterSpacing: '-0.025em' }}>
        {cfg.label}
      </span>
    </div>
  );
}
