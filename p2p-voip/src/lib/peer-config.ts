/**
 * PeerJS connection configuration.
 *
 * In production, NEXT_PUBLIC_PEER_HOST should point to your
 * GCP VM running PeerServer (provisioned via Terraform/Ansible).
 *
 * For local development / demo, we fall back to the free public
 * PeerJS cloud server at 0.peerjs.com.
 */

export interface PeerConfig {
  host: string;
  port: number;
  path: string;
  secure: boolean;
  config: {
    iceServers: Array<{ urls: string }>;
  };
}

export function getPeerConfig(): PeerConfig {
  const host = process.env.NEXT_PUBLIC_PEER_HOST || '0.peerjs.com';
  const port = parseInt(process.env.NEXT_PUBLIC_PEER_PORT || '443', 10);
  const path = process.env.NEXT_PUBLIC_PEER_PATH || '/';
  const secure = process.env.NEXT_PUBLIC_PEER_SECURE === 'true';

  return {
    host,
    port,
    path,
    secure,
    config: {
      iceServers: [
        { urls: 'stun:stun.l.google.com:19302' },
        { urls: 'stun:stun1.l.google.com:19302' },
        { urls: 'stun:stun2.l.google.com:19302' },
        { urls: 'stun:stun3.l.google.com:19302' },
      ],
    },
  };
}
