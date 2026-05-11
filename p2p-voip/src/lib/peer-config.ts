/**
 * PeerJS connection configuration.
 *
 * When NEXT_PUBLIC_PEER_HOST is set (e.g. to your GCP VM IP),
 * we use a custom PeerJS server. Otherwise we use the free
 * PeerJS cloud (no host/port/path needed).
 */

export interface PeerConfig {
  host?: string;
  port?: number;
  path?: string;
  secure?: boolean;
  debug?: number;
  config: {
    iceServers: Array<{ urls: string | string[] }>;
  };
}

export function getPeerConfig(): PeerConfig {
  const customHost = process.env.NEXT_PUBLIC_PEER_HOST;

  const iceConfig = {
    iceServers: [
      { urls: 'stun:stun.l.google.com:19302' },
      { urls: 'stun:stun1.l.google.com:19302' },
      { urls: 'stun:stun2.l.google.com:19302' },
      { urls: 'stun:stun3.l.google.com:19302' },
      { urls: 'stun:stun4.l.google.com:19302' },
    ],
  };

  // If a custom host is specified (e.g. your own PeerJS server on GCP),
  // use full server config. Otherwise use PeerJS cloud (default).
  if (customHost && customHost !== '0.peerjs.com') {
    const port = parseInt(process.env.NEXT_PUBLIC_PEER_PORT || '9000', 10);
    const path = process.env.NEXT_PUBLIC_PEER_PATH || '/';
    const secure = process.env.NEXT_PUBLIC_PEER_SECURE === 'true';

    return {
      host: customHost,
      port,
      path,
      secure,
      debug: 2,
      config: iceConfig,
    };
  }

  // Use PeerJS cloud (default) -- no host/port/path needed
  return {
    debug: 2,
    config: iceConfig,
  };
}

/**
 * Whether we're using a custom PeerJS server or the public cloud.
 */
export function isCustomServer(): boolean {
  const host = process.env.NEXT_PUBLIC_PEER_HOST;
  return !!host && host !== '0.peerjs.com';
}
