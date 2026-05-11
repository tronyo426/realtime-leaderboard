import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'P2P VoIP - Peer-to-Peer Voice Calls',
  description: 'A minimal, elegant peer-to-peer voice calling application built with WebRTC and PeerJS.',
  keywords: ['voip', 'p2p', 'webrtc', 'peerjs', 'voice call', 'audio call'],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="bg-cream min-h-screen text-stone-800">
        {children}
      </body>
    </html>
  );
}
