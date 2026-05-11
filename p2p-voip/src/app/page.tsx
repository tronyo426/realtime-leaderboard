'use client';

import { useState, useEffect, useRef } from 'react';
import { usePeer } from '@/hooks/usePeer';
import StatusBadge from '@/components/StatusBadge';
import CallControls from '@/components/CallControls';
import IncomingCall from '@/components/IncomingCall';
import AudioVisualizer from '@/components/AudioVisualizer';

export default function Home() {
  const [targetId, setTargetId] = useState('');
  const [callTimer, setCallTimer] = useState(0);
  const timerRef = useRef<NodeJS.Timeout | null>(null);
  const [isRevealed, setIsRevealed] = useState(false);

  const {
    peerId,
    callStatus,
    remotePeerId,
    isMuted,
    error,
    makeCall,
    answerCall,
    endCall,
    toggleMute,
  } = usePeer();

  // Reveal animation on mount
  useEffect(() => {
    const t = setTimeout(() => setIsRevealed(true), 100);
    return () => clearTimeout(t);
  }, []);

  // Call timer
  useEffect(() => {
    if (callStatus === 'active') {
      setCallTimer(0);
      timerRef.current = setInterval(() => {
        setCallTimer((prev) => prev + 1);
      }, 1000);
    } else {
      if (timerRef.current) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [callStatus]);

  const formatTime = (seconds: number) => {
    const m = Math.floor(seconds / 60)
      .toString()
      .padStart(2, '0');
    const s = (seconds % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
  };

  const handleCall = () => {
    if (targetId.trim()) {
      makeCall(targetId.trim());
    }
  };

  const handleRejectIncoming = () => {
    endCall();
  };

  const copyPeerId = () => {
    if (peerId) {
      navigator.clipboard.writeText(peerId);
    }
  };

  return (
    <main className="min-h-screen bg-[#EAE8E2] text-stone-800 relative overflow-hidden">
      {/* Incoming call overlay */}
      {callStatus === 'incoming' && remotePeerId && (
        <IncomingCall
          callerId={remotePeerId}
          onAnswer={answerCall}
          onReject={handleRejectIncoming}
        />
      )}

      {/* Page content */}
      <div className="max-w-6xl mx-auto px-6 py-12 md:px-12 md:py-20">
        {/* Header */}
        <div
          className={`mb-12 border-b border-stone-300/50 pb-6 md:mb-16 transition-all duration-1000 ${
            isRevealed
              ? 'opacity-100 translate-y-0'
              : 'opacity-0 translate-y-10'
          }`}
        >
          <div className="flex items-center justify-between text-xs font-medium uppercase tracking-widest text-stone-500">
            <span style={{ letterSpacing: '-0.025em' }}>
              // Peer-to-peer voice, redefined.
            </span>
            <StatusBadge status={callStatus} />
          </div>
        </div>

        {/* Main grid */}
        <div className="grid grid-cols-1 gap-y-16 lg:grid-cols-12 lg:gap-x-12">
          {/* Left column - Branding & Info */}
          <div
            className={`flex flex-col gap-8 lg:col-span-5 transition-all duration-1000 delay-100 ${
              isRevealed
                ? 'opacity-100 translate-y-0'
                : 'opacity-0 translate-y-10'
            }`}
          >
            {/* Hero text */}
            <div className="space-y-6">
              <h1
                className="text-4xl md:text-5xl lg:text-[3.5rem] lg:leading-[1.15] font-light text-stone-900"
                style={{
                  fontFamily: "'DM Sans', system-ui, sans-serif",
                  letterSpacing: '-0.05em',
                }}
              >
                <span className="font-light">P2P</span>VoIP
              </h1>
              <p
                className="text-lg text-stone-600 leading-relaxed max-w-md"
                style={{ letterSpacing: '-0.025em' }}
              >
                Crystal-clear voice calls, directly between peers. No
                middlemen, no servers storing your conversations. Just pure,
                encrypted audio.
              </p>
            </div>

            {/* Your Peer ID card */}
            <div className="bg-white/40 backdrop-blur-sm rounded-sm p-6 border border-stone-300/30">
              <p
                className="text-xs font-medium uppercase tracking-widest text-stone-500 mb-3"
                style={{ letterSpacing: '-0.025em' }}
              >
                Your Peer ID
              </p>
              {peerId ? (
                <div className="flex items-center gap-3">
                  <code
                    className="text-lg font-light font-display text-stone-900 flex-1 truncate"
                    style={{ letterSpacing: '-0.05em' }}
                  >
                    {peerId}
                  </code>
                  <button
                    onClick={copyPeerId}
                    className="rounded-full border border-stone-400/30 p-2 hover:bg-stone-200 transition-colors flex-shrink-0"
                    title="Copy to clipboard"
                  >
                    <svg
                      className="w-4 h-4 text-stone-600"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={1.5}
                        d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
                      />
                    </svg>
                  </button>
                </div>
              ) : (
                <div className="flex items-center gap-2 text-stone-400">
                  <div className="w-4 h-4 border-2 border-stone-300 border-t-stone-500 rounded-full animate-spin" />
                  <span className="text-sm">Connecting to signaling server...</span>
                </div>
              )}
            </div>

            {/* Stats */}
            <div
              className={`flex items-end justify-between border-t border-stone-300/50 pt-8 transition-all duration-1000 delay-300 ${
                isRevealed
                  ? 'opacity-100 translate-y-0'
                  : 'opacity-0 translate-y-10'
              }`}
            >
              <div className="flex gap-12">
                <div>
                  <span
                    className="text-4xl text-stone-900 font-light"
                    style={{
                      fontFamily: "'DM Sans', system-ui, sans-serif",
                      letterSpacing: '-0.05em',
                    }}
                  >
                    P2P
                  </span>
                  <p
                    className="mt-2 text-xs uppercase text-stone-500"
                    style={{ letterSpacing: '-0.025em' }}
                  >
                    Direct
                  </p>
                </div>
                <div>
                  <span
                    className="text-4xl text-stone-900 font-light"
                    style={{
                      fontFamily: "'DM Sans', system-ui, sans-serif",
                      letterSpacing: '-0.05em',
                    }}
                  >
                    E2E
                  </span>
                  <p
                    className="mt-2 text-xs uppercase text-stone-500"
                    style={{ letterSpacing: '-0.025em' }}
                  >
                    Encrypted
                  </p>
                </div>
                <div>
                  <span
                    className="text-4xl text-stone-900 font-light"
                    style={{
                      fontFamily: "'DM Sans', system-ui, sans-serif",
                      letterSpacing: '-0.05em',
                    }}
                  >
                    0ms
                  </span>
                  <p
                    className="mt-2 text-xs uppercase text-stone-500"
                    style={{ letterSpacing: '-0.025em' }}
                  >
                    Server lag
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Right column - Call interface */}
          <div className="flex flex-col gap-8 lg:col-span-7">
            {/* Call card */}
            <div
              className={`bg-white/40 backdrop-blur-sm rounded-sm border border-stone-300/30 overflow-hidden transition-all duration-1000 delay-200 ${
                isRevealed
                  ? 'opacity-100 translate-y-0'
                  : 'opacity-0 translate-y-10'
              }`}
            >
              {/* Active call state */}
              {(callStatus === 'active' ||
                callStatus === 'ringing' ||
                callStatus === 'connecting') && (
                <div className="p-8 md:p-12 text-center space-y-8">
                  <div className="space-y-4">
                    <p
                      className="text-xs font-medium uppercase tracking-widest text-stone-500"
                      style={{ letterSpacing: '-0.025em' }}
                    >
                      {callStatus === 'active'
                        ? 'In call with'
                        : callStatus === 'ringing'
                        ? 'Calling'
                        : 'Connecting to'}
                    </p>
                    <p
                      className="text-3xl font-light font-display text-stone-900"
                      style={{ letterSpacing: '-0.05em' }}
                    >
                      {remotePeerId || targetId}
                    </p>
                    {callStatus === 'active' && (
                      <p className="text-sm text-stone-500 font-mono">
                        {formatTime(callTimer)}
                      </p>
                    )}
                  </div>

                  <AudioVisualizer active={callStatus === 'active'} />

                  {callStatus === 'active' && (
                    <CallControls
                      isMuted={isMuted}
                      onToggleMute={toggleMute}
                      onEndCall={endCall}
                    />
                  )}

                  {(callStatus === 'ringing' ||
                    callStatus === 'connecting') && (
                    <div className="space-y-4">
                      <div className="flex justify-center">
                        <div className="w-8 h-8 border-2 border-stone-300 border-t-stone-600 rounded-full animate-spin" />
                      </div>
                      <button
                        onClick={endCall}
                        className="text-sm text-stone-500 hover:text-red-500 transition-colors"
                      >
                        Cancel
                      </button>
                    </div>
                  )}
                </div>
              )}

              {/* Idle / ended / error state - dial pad */}
              {(callStatus === 'idle' ||
                callStatus === 'ended' ||
                callStatus === 'error') && (
                <div className="p-8 md:p-12 space-y-8">
                  <div>
                    <p
                      className="text-xs font-medium uppercase tracking-widest text-stone-500 mb-6"
                      style={{ letterSpacing: '-0.025em' }}
                    >
                      Make a call
                    </p>
                    <div className="space-y-4">
                      <div className="relative">
                        <input
                          type="text"
                          value={targetId}
                          onChange={(e) => setTargetId(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter') handleCall();
                          }}
                          placeholder="Enter peer ID to call..."
                          className="w-full bg-transparent border-b-2 border-stone-300/50 focus:border-stone-600 py-4 text-xl font-light font-display text-stone-900 placeholder:text-stone-400 outline-none transition-colors"
                          style={{ letterSpacing: '-0.05em' }}
                          disabled={!peerId}
                        />
                      </div>

                      <button
                        onClick={handleCall}
                        disabled={!peerId || !targetId.trim()}
                        className={`
                          w-full py-4 rounded-sm text-sm font-medium uppercase tracking-widest transition-all duration-300
                          ${
                            peerId && targetId.trim()
                              ? 'bg-stone-900 text-cream hover:bg-stone-800'
                              : 'bg-stone-200 text-stone-400 cursor-not-allowed'
                          }
                        `}
                        style={{ letterSpacing: '-0.025em' }}
                      >
                        <span className="flex items-center justify-center gap-2">
                          <svg
                            className="w-4 h-4"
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
                          Start Call
                        </span>
                      </button>
                    </div>
                  </div>

                  {/* Error message */}
                  {error && (
                    <div className="bg-red-50 border border-red-200 rounded-sm p-4">
                      <p className="text-sm text-red-600">{error}</p>
                    </div>
                  )}

                  {/* Status message */}
                  {callStatus === 'ended' && (
                    <div className="text-center">
                      <p className="text-sm text-stone-500">Call ended</p>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* How it works */}
            <div
              className={`grid grid-cols-1 md:grid-cols-3 gap-6 transition-all duration-1000 delay-400 ${
                isRevealed
                  ? 'opacity-100 translate-y-0'
                  : 'opacity-0 translate-y-10'
              }`}
            >
              {[
                {
                  step: '01',
                  title: 'Share your ID',
                  desc: 'Send your peer ID to the person you want to call',
                },
                {
                  step: '02',
                  title: 'Enter their ID',
                  desc: 'Paste the peer ID of the person you want to reach',
                },
                {
                  step: '03',
                  title: 'Talk freely',
                  desc: 'Audio flows directly between browsers, peer to peer',
                },
              ].map((item) => (
                <div
                  key={item.step}
                  className="bg-white/20 backdrop-blur-sm rounded-sm p-6 border border-stone-300/20"
                >
                  <span
                    className="text-xs font-medium uppercase tracking-widest text-stone-400 mb-3 block"
                    style={{ letterSpacing: '-0.025em' }}
                  >
                    [{item.step}]
                  </span>
                  <h3
                    className="text-lg font-light font-display text-stone-900 mb-2"
                    style={{ letterSpacing: '-0.05em' }}
                  >
                    {item.title}
                  </h3>
                  <p
                    className="text-sm text-stone-500 leading-relaxed"
                    style={{ letterSpacing: '-0.025em' }}
                  >
                    {item.desc}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Footer */}
        <div
          className={`border-t border-stone-300/50 mt-20 pt-8 transition-all duration-1000 delay-500 ${
            isRevealed
              ? 'opacity-100 translate-y-0'
              : 'opacity-0 translate-y-10'
          }`}
        >
          <div className="flex items-center justify-between text-xs text-stone-400">
            <p style={{ letterSpacing: '-0.025em' }}>
              Built with WebRTC + PeerJS. No data stored. No tracking.
            </p>
            <p style={{ letterSpacing: '-0.025em' }}>P2PVoIP &copy; 2025</p>
          </div>
        </div>
      </div>
    </main>
  );
}
