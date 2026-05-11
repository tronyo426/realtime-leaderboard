'use client';

import { useEffect, useRef, useState, useCallback } from 'react';
import Peer, { MediaConnection } from 'peerjs';
import { getPeerConfig } from '@/lib/peer-config';

export type CallStatus =
  | 'idle'
  | 'connecting'
  | 'ringing'
  | 'incoming'
  | 'active'
  | 'ended'
  | 'error';

export interface UsePeerReturn {
  peerId: string | null;
  callStatus: CallStatus;
  remotePeerId: string | null;
  isMuted: boolean;
  error: string | null;
  makeCall: (targetId: string) => void;
  answerCall: () => void;
  endCall: () => void;
  toggleMute: () => void;
}

export function usePeer(userId?: string): UsePeerReturn {
  const [peerId, setPeerId] = useState<string | null>(null);
  const [callStatus, setCallStatus] = useState<CallStatus>('idle');
  const [remotePeerId, setRemotePeerId] = useState<string | null>(null);
  const [isMuted, setIsMuted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const peerRef = useRef<Peer | null>(null);
  const callRef = useRef<MediaConnection | null>(null);
  const localStreamRef = useRef<MediaStream | null>(null);
  const remoteAudioRef = useRef<HTMLAudioElement | null>(null);
  const incomingCallRef = useRef<MediaConnection | null>(null);
  const callStatusRef = useRef<CallStatus>('idle');

  // Keep ref in sync with state to avoid stale closures
  useEffect(() => {
    callStatusRef.current = callStatus;
  }, [callStatus]);

  // Create or reuse a hidden <audio> element for remote playback
  const getRemoteAudio = useCallback(() => {
    if (!remoteAudioRef.current) {
      const audio = document.createElement('audio');
      audio.autoplay = true;
      (audio as any).playsInline = true;
      audio.setAttribute('playsinline', '');
      audio.style.display = 'none';
      document.body.appendChild(audio);
      remoteAudioRef.current = audio;
    }
    return remoteAudioRef.current;
  }, []);

  // Acquire the local microphone stream
  const getLocalStream = useCallback(async (): Promise<MediaStream> => {
    if (localStreamRef.current) {
      // Verify the existing stream is still active
      const tracks = localStreamRef.current.getAudioTracks();
      if (tracks.length > 0 && tracks[0].readyState === 'live') {
        return localStreamRef.current;
      }
      // Stream is dead, get a new one
      localStreamRef.current = null;
    }
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    });
    localStreamRef.current = stream;
    return stream;
  }, []);

  // Cleanup helper
  const cleanup = useCallback(() => {
    if (callRef.current) {
      try {
        callRef.current.close();
      } catch (e) {
        // ignore
      }
      callRef.current = null;
    }
    if (localStreamRef.current) {
      localStreamRef.current.getTracks().forEach((t) => {
        try { t.stop(); } catch (e) { /* ignore */ }
      });
      localStreamRef.current = null;
    }
    if (remoteAudioRef.current) {
      remoteAudioRef.current.srcObject = null;
    }
    incomingCallRef.current = null;
    setRemotePeerId(null);
    setIsMuted(false);
  }, []);

  // Handle receiving remote audio stream
  const handleRemoteStream = useCallback(
    (remoteStream: MediaStream) => {
      console.log('Received remote stream, tracks:', remoteStream.getAudioTracks().length);
      const audio = getRemoteAudio();
      audio.srcObject = remoteStream;

      // Force play (handles autoplay restrictions)
      const playPromise = audio.play();
      if (playPromise !== undefined) {
        playPromise.catch((err) => {
          console.warn('Audio autoplay blocked, retrying on user gesture:', err);
          // Will auto-play once user interacts with page
        });
      }

      setCallStatus('active');
    },
    [getRemoteAudio]
  );

  // Set up call event listeners
  const setupCallListeners = useCallback(
    (call: MediaConnection) => {
      call.on('stream', (remoteStream: MediaStream) => {
        console.log('Call stream event fired');
        handleRemoteStream(remoteStream);
      });

      call.on('close', () => {
        console.log('Call closed');
        cleanup();
        setCallStatus('ended');
        setTimeout(() => setCallStatus('idle'), 2000);
      });

      call.on('error', (err: Error) => {
        console.error('Call error:', err);
        setError(err.message || 'Call failed');
        cleanup();
        setCallStatus('error');
        setTimeout(() => setCallStatus('idle'), 3000);
      });

      // PeerJS doesn't always fire 'close' reliably, so also listen for
      // the underlying ICE connection state
      call.peerConnection?.addEventListener('iceconnectionstatechange', () => {
        const state = call.peerConnection?.iceConnectionState;
        console.log('ICE connection state:', state);
        if (state === 'disconnected' || state === 'failed' || state === 'closed') {
          if (callStatusRef.current === 'active') {
            cleanup();
            setCallStatus('ended');
            setTimeout(() => setCallStatus('idle'), 2000);
          }
        }
      });
    },
    [handleRemoteStream, cleanup]
  );

  // Initialize peer on mount
  useEffect(() => {
    const config = getPeerConfig();
    console.log('Initializing PeerJS with config:', JSON.stringify(config, null, 2));

    let peer: Peer;
    try {
      peer = userId
        ? new Peer(userId, config)
        : new Peer(config);
    } catch (err) {
      console.error('Failed to create Peer:', err);
      setError('Failed to initialize peer connection');
      return;
    }

    peer.on('open', (id: string) => {
      console.log('Peer opened with ID:', id);
      setPeerId(id);
      setError(null);
    });

    peer.on('call', (incomingCall: MediaConnection) => {
      console.log('Incoming call from:', incomingCall.peer);
      incomingCallRef.current = incomingCall;
      setRemotePeerId(incomingCall.peer);
      setCallStatus('incoming');
    });

    peer.on('error', (err: Error) => {
      console.error('Peer error:', err);
      const errMsg = err.message || 'Connection error';
      setError(errMsg);

      // Only transition to error state if we're in a connecting state
      const currentStatus = callStatusRef.current;
      if (currentStatus === 'connecting' || currentStatus === 'ringing') {
        setCallStatus('error');
        setTimeout(() => setCallStatus('idle'), 3000);
      }
    });

    peer.on('disconnected', () => {
      console.log('Peer disconnected, attempting reconnect...');
      if (!peer.destroyed) {
        setTimeout(() => {
          try {
            peer.reconnect();
          } catch (e) {
            console.error('Reconnect failed:', e);
          }
        }, 1000);
      }
    });

    peer.on('close', () => {
      console.log('Peer connection closed');
    });

    peerRef.current = peer;

    return () => {
      cleanup();
      try {
        peer.destroy();
      } catch (e) {
        // ignore
      }
      if (remoteAudioRef.current) {
        remoteAudioRef.current.remove();
        remoteAudioRef.current = null;
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId]);

  const makeCall = useCallback(
    async (targetId: string) => {
      if (!peerRef.current || peerRef.current.destroyed) {
        setError('Not connected to signaling server');
        return;
      }
      try {
        setError(null);
        setCallStatus('connecting');
        setRemotePeerId(targetId);

        const stream = await getLocalStream();
        console.log('Local stream acquired, calling:', targetId);
        setCallStatus('ringing');

        const call = peerRef.current.call(targetId, stream);
        if (!call) {
          throw new Error('Failed to create call - peer may not exist');
        }

        callRef.current = call;
        setupCallListeners(call);
      } catch (err: unknown) {
        const message =
          err instanceof Error ? err.message : 'Failed to start call';
        console.error('makeCall error:', message);
        setError(message);
        cleanup();
        setCallStatus('error');
        setTimeout(() => setCallStatus('idle'), 3000);
      }
    },
    [getLocalStream, setupCallListeners, cleanup]
  );

  const answerCall = useCallback(async () => {
    const incoming = incomingCallRef.current;
    if (!incoming) {
      setError('No incoming call to answer');
      return;
    }
    try {
      setError(null);
      setCallStatus('connecting');

      const stream = await getLocalStream();
      console.log('Answering call with local stream');
      incoming.answer(stream);
      callRef.current = incoming;

      setupCallListeners(incoming);
    } catch (err: unknown) {
      const message =
        err instanceof Error ? err.message : 'Failed to answer call';
      console.error('answerCall error:', message);
      setError(message);
      cleanup();
      setCallStatus('error');
      setTimeout(() => setCallStatus('idle'), 3000);
    }
  }, [getLocalStream, setupCallListeners, cleanup]);

  const endCall = useCallback(() => {
    cleanup();
    setCallStatus('ended');
    setTimeout(() => setCallStatus('idle'), 2000);
  }, [cleanup]);

  const toggleMute = useCallback(() => {
    if (localStreamRef.current) {
      const audioTrack = localStreamRef.current.getAudioTracks()[0];
      if (audioTrack) {
        audioTrack.enabled = !audioTrack.enabled;
        setIsMuted(!audioTrack.enabled);
      }
    }
  }, []);

  return {
    peerId,
    callStatus,
    remotePeerId,
    isMuted,
    error,
    makeCall,
    answerCall,
    endCall,
    toggleMute,
  };
}
