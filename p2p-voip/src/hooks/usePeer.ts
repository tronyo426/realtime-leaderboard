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

  // Create or reuse a hidden <audio> element for remote playback
  const getRemoteAudio = useCallback(() => {
    if (!remoteAudioRef.current) {
      const audio = document.createElement('audio');
      audio.autoplay = true;
      audio.style.display = 'none';
      document.body.appendChild(audio);
      remoteAudioRef.current = audio;
    }
    return remoteAudioRef.current;
  }, []);

  // Acquire the local microphone stream
  const getLocalStream = useCallback(async (): Promise<MediaStream> => {
    if (localStreamRef.current) return localStreamRef.current;
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    localStreamRef.current = stream;
    return stream;
  }, []);

  // Cleanup helper
  const cleanup = useCallback(() => {
    if (callRef.current) {
      callRef.current.close();
      callRef.current = null;
    }
    if (localStreamRef.current) {
      localStreamRef.current.getTracks().forEach((t) => t.stop());
      localStreamRef.current = null;
    }
    incomingCallRef.current = null;
    setRemotePeerId(null);
    setIsMuted(false);
  }, []);

  // Initialize peer on mount
  useEffect(() => {
    const config = getPeerConfig();

    const peer = userId
      ? new Peer(userId, config)
      : new Peer(config);

    peer.on('open', (id) => {
      setPeerId(id);
      setError(null);
    });

    peer.on('call', (incomingCall) => {
      incomingCallRef.current = incomingCall;
      setRemotePeerId(incomingCall.peer);
      setCallStatus('incoming');
    });

    peer.on('error', (err) => {
      console.error('Peer error:', err);
      setError(err.message || 'Connection error');
      if (callStatus === 'connecting' || callStatus === 'ringing') {
        setCallStatus('error');
      }
    });

    peer.on('disconnected', () => {
      // Attempt to reconnect
      if (!peer.destroyed) {
        peer.reconnect();
      }
    });

    peerRef.current = peer;

    return () => {
      cleanup();
      peer.destroy();
      if (remoteAudioRef.current) {
        remoteAudioRef.current.remove();
        remoteAudioRef.current = null;
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId]);

  const handleRemoteStream = useCallback(
    (remoteStream: MediaStream) => {
      const audio = getRemoteAudio();
      audio.srcObject = remoteStream;
      setCallStatus('active');
    },
    [getRemoteAudio]
  );

  const makeCall = useCallback(
    async (targetId: string) => {
      if (!peerRef.current) return;
      try {
        setCallStatus('connecting');
        setRemotePeerId(targetId);
        const stream = await getLocalStream();
        setCallStatus('ringing');

        const call = peerRef.current.call(targetId, stream);
        callRef.current = call;

        call.on('stream', handleRemoteStream);

        call.on('close', () => {
          cleanup();
          setCallStatus('ended');
          setTimeout(() => setCallStatus('idle'), 2000);
        });

        call.on('error', (err) => {
          console.error('Call error:', err);
          setError('Call failed');
          cleanup();
          setCallStatus('error');
          setTimeout(() => setCallStatus('idle'), 3000);
        });
      } catch (err: unknown) {
        const message =
          err instanceof Error ? err.message : 'Failed to start call';
        setError(message);
        setCallStatus('error');
        setTimeout(() => setCallStatus('idle'), 3000);
      }
    },
    [getLocalStream, handleRemoteStream, cleanup]
  );

  const answerCall = useCallback(async () => {
    const incoming = incomingCallRef.current;
    if (!incoming) return;
    try {
      setCallStatus('connecting');
      const stream = await getLocalStream();
      incoming.answer(stream);
      callRef.current = incoming;

      incoming.on('stream', handleRemoteStream);

      incoming.on('close', () => {
        cleanup();
        setCallStatus('ended');
        setTimeout(() => setCallStatus('idle'), 2000);
      });

      incoming.on('error', (err) => {
        console.error('Call error:', err);
        setError('Call failed');
        cleanup();
        setCallStatus('error');
      });
    } catch (err: unknown) {
      const message =
        err instanceof Error ? err.message : 'Failed to answer call';
      setError(message);
      setCallStatus('error');
    }
  }, [getLocalStream, handleRemoteStream, cleanup]);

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
