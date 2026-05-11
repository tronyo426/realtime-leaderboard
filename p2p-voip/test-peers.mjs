/**
 * P2P VoIP Signaling Server Test
 *
 * Tests the PeerJS signaling server (0.peerjs.com) by:
 * 1. Connecting two peers via WebSocket
 * 2. Verifying both get assigned IDs
 * 3. Sending an OFFER from Peer A to Peer B
 * 4. Verifying Peer B receives the OFFER
 * 5. Sending an ANSWER from Peer B to Peer A
 * 6. Verifying Peer A receives the ANSWER
 *
 * This validates the entire signaling path that WebRTC calls depend on.
 * Audio streaming itself uses browser-native RTCPeerConnection after signaling.
 */

import WebSocket from 'ws';

const PEERJS_HOST = 'wss://0.peerjs.com/peerjs';
const TIMEOUT_MS = 15000;

function generateToken() {
  return Math.random().toString(36).substring(2, 15);
}

function connectPeer(peerId) {
  const token = generateToken();
  const url = `${PEERJS_HOST}?key=peerjs&id=${peerId}&token=${token}`;

  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`Peer ${peerId} connection timed out`)), TIMEOUT_MS);
    const ws = new WebSocket(url);
    const messages = [];

    ws.on('open', () => {
      // PeerJS server sends an OPEN message on successful connection
    });

    ws.on('message', (data) => {
      const msg = JSON.parse(data.toString());
      messages.push(msg);

      if (msg.type === 'OPEN') {
        clearTimeout(timer);
        resolve({ ws, peerId, token, messages });
      }
    });

    ws.on('error', (err) => {
      clearTimeout(timer);
      reject(err);
    });

    ws.on('close', () => {
      clearTimeout(timer);
    });
  });
}

function waitForMessage(peerCtx, expectedType) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(
      () => reject(new Error(`Peer ${peerCtx.peerId} timed out waiting for ${expectedType}`)),
      TIMEOUT_MS
    );

    peerCtx.ws.on('message', function handler(data) {
      const msg = JSON.parse(data.toString());
      peerCtx.messages.push(msg);

      if (msg.type === expectedType) {
        clearTimeout(timer);
        peerCtx.ws.removeListener('message', handler);
        resolve(msg);
      }
    });
  });
}

async function runTest() {
  console.log('=== P2P VoIP Signaling Server Test ===\n');

  const userAId = 'voip-test-a-' + Date.now();
  const userBId = 'voip-test-b-' + Date.now();

  let peerA = null;
  let peerB = null;

  try {
    // Step 1: Connect Peer A
    console.log('[1/6] Connecting Peer A to signaling server...');
    console.log('       ID:', userAId);
    peerA = await connectPeer(userAId);
    console.log('  PASS: Peer A connected and received OPEN message\n');

    // Step 2: Connect Peer B
    console.log('[2/6] Connecting Peer B to signaling server...');
    console.log('       ID:', userBId);
    peerB = await connectPeer(userBId);
    console.log('  PASS: Peer B connected and received OPEN message\n');

    // Step 3: Peer A sends OFFER to Peer B (simulates call initiation)
    console.log('[3/6] Peer A sending OFFER to Peer B (call initiation)...');
    const offerPayload = {
      type: 'OFFER',
      src: userAId,
      dst: userBId,
      payload: {
        sdp: { type: 'offer', sdp: 'v=0\r\no=- 12345 2 IN IP4 127.0.0.1\r\ns=-\r\nt=0 0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n' },
        type: 'media',
        connectionId: 'test-call-' + Date.now(),
        metadata: { callType: 'audio' },
      },
    };
    peerA.ws.send(JSON.stringify(offerPayload));
    console.log('  PASS: OFFER sent from Peer A\n');

    // Step 4: Peer B receives the OFFER
    console.log('[4/6] Waiting for Peer B to receive OFFER...');
    const receivedOffer = await waitForMessage(peerB, 'OFFER');
    console.log('  PASS: Peer B received OFFER from', receivedOffer.src);
    console.log('       Connection ID:', receivedOffer.payload.connectionId);
    console.log('       Call type:', receivedOffer.payload.metadata.callType, '\n');

    // Step 5: Peer B sends ANSWER to Peer A (simulates accepting the call)
    console.log('[5/6] Peer B sending ANSWER to Peer A (call accepted)...');
    const answerPayload = {
      type: 'ANSWER',
      src: userBId,
      dst: userAId,
      payload: {
        sdp: { type: 'answer', sdp: 'v=0\r\no=- 67890 2 IN IP4 127.0.0.1\r\ns=-\r\nt=0 0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n' },
        type: 'media',
        connectionId: receivedOffer.payload.connectionId,
      },
    };
    peerB.ws.send(JSON.stringify(answerPayload));
    console.log('  PASS: ANSWER sent from Peer B\n');

    // Step 6: Peer A receives the ANSWER
    console.log('[6/6] Waiting for Peer A to receive ANSWER...');
    const receivedAnswer = await waitForMessage(peerA, 'ANSWER');
    console.log('  PASS: Peer A received ANSWER from', receivedAnswer.src);
    console.log('       Connection ID:', receivedAnswer.payload.connectionId, '\n');

    // Cleanup
    peerA.ws.close();
    peerB.ws.close();

    console.log('==========================================');
    console.log('  ALL 6 TESTS PASSED');
    console.log('==========================================\n');
    console.log('Verified:');
    console.log('  [x] Peer A connects to signaling server');
    console.log('  [x] Peer B connects to signaling server');
    console.log('  [x] Peer A can send OFFER to Peer B');
    console.log('  [x] Peer B receives the OFFER');
    console.log('  [x] Peer B can send ANSWER to Peer A');
    console.log('  [x] Peer A receives the ANSWER');
    console.log('\nThe full WebRTC signaling handshake works correctly.');
    console.log('In the browser, this handshake triggers RTCPeerConnection');
    console.log('to establish direct peer-to-peer audio streaming.\n');

    process.exit(0);
  } catch (err) {
    console.error('\n  FAIL:', err.message || err);
    if (peerA?.ws) peerA.ws.close();
    if (peerB?.ws) peerB.ws.close();
    process.exit(1);
  }
}

runTest();
