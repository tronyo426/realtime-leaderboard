'use client';

interface IncomingCallProps {
  callerId: string;
  onAnswer: () => void;
  onReject: () => void;
}

export default function IncomingCall({
  callerId,
  onAnswer,
  onReject,
}: IncomingCallProps) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-stone-900/60 backdrop-blur-sm">
      <div className="relative bg-cream rounded-sm p-12 max-w-sm w-full mx-4 animate-reveal-flow">
        {/* Decorative top line */}
        <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-stone-400/50 to-transparent" />

        <div className="text-center space-y-8">
          {/* Pulsing icon */}
          <div className="relative mx-auto w-20 h-20">
            <div className="absolute inset-0 rounded-full bg-green-500/20 animate-pulse-ring" />
            <div className="absolute inset-2 rounded-full bg-green-500/10 animate-pulse-ring" style={{ animationDelay: '0.5s' }} />
            <div className="relative w-20 h-20 rounded-full bg-green-500/10 flex items-center justify-center">
              <svg
                className="w-8 h-8 text-green-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"
                />
              </svg>
            </div>
          </div>

          <div>
            <p className="text-xs font-medium uppercase tracking-widest text-stone-500 tracking-etheria-tight mb-2">
              Incoming Call
            </p>
            <p className="text-2xl font-light font-display tracking-etheria text-stone-900">
              {callerId}
            </p>
          </div>

          <div className="flex items-center justify-center gap-6 pt-4">
            {/* Reject */}
            <button
              onClick={onReject}
              className="w-14 h-14 rounded-full bg-red-500 text-white hover:bg-red-600 transition-all duration-300 flex items-center justify-center"
              aria-label="Reject call"
            >
              <svg
                className="w-6 h-6 rotate-[135deg]"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"
                />
              </svg>
            </button>

            {/* Answer */}
            <button
              onClick={onAnswer}
              className="w-14 h-14 rounded-full bg-green-500 text-white hover:bg-green-600 transition-all duration-300 call-pulse flex items-center justify-center"
              aria-label="Answer call"
            >
              <svg
                className="w-6 h-6"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"
                />
              </svg>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
